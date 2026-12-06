"""DFAs in the notation of the notebooks: writing a DFA as Python text and reading it back.

As in the notebook 08-Minimize-Table, a DFA F = ⟨Q, Σ, δ, q0, A⟩ is a tuple of five components, and the
transition function is usually defined first as a dictionary that maps pairs (state, character) to states:

    delta = { ('q0', 'a'): 'q1', ('q0', 'b'): 'q2',
              ('q1', 'a'): 'q0', ('q1', 'b'): 'q2',
              ('q2', 'a'): 'q2', ('q2', 'b'): 'q2'
            }
    F = {'q0', 'q1', 'q2'}, {'a', 'b'}, delta, 'q0', {'q2'}

The text is not executed.  It may only consist of assignments whose values are built from integers,
strings, tuples, sets, dictionaries, set(), and the names assigned before.  The DFA is the only value that
is a tuple of five components: a text with two such tuples is an error, since one of them would be ignored
silently.  The states are integers or names like q0, and the characters are letters or digits.  The
transition function may be incomplete: the simulator then adds a trap state.
"""

from __future__ import annotations

import ast
import re

from .dfa import DFA, State, sorted_states

MAX_STATES = 12
"""The maximal number of states."""
MAX_SIGMA = 6
"""The maximal number of characters of the alphabet."""
MAX_LENGTH = 20_000
"""The maximal length of a text."""


class DFAError(ValueError):
    """An error in the text of a DFA: line is the number of the line that contains the error."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f'Line {line}: {message}')
        self.line = line


# ---------------------------------------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------------------------------------

def state_text(q: State) -> str:
    return str(q) if isinstance(q, int) else repr(q)


def set_text(states: list[State]) -> str:
    return '{' + ', '.join(state_text(q) for q in states) + '}' if states else 'set()'


def to_python(dfa: DFA) -> str:
    """The DFA in the notation of the notebooks: the transitions of every state form a line."""
    lines = []
    for q in dfa.states:
        entries = [f'({state_text(q)}, {c!r}): {state_text(dfa.delta[(q, c)])}'
                   for c in dfa.sigma if (q, c) in dfa.delta]
        if entries:
            lines.append(', '.join(entries))
    if lines:
        delta = 'delta = { ' + ',\n          '.join(lines) + '\n        }'
    else:
        delta = 'delta = {}'
    sigma = '{' + ', '.join(repr(c) for c in dfa.sigma) + '}'
    accepting = [q for q in dfa.states if q in dfa.accepting]
    return (f'{delta}\nF = {set_text(list(dfa.states))}, {sigma}, delta, {state_text(dfa.start)}, '
            f'{set_text(accepting)}\n')


# ---------------------------------------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------------------------------------

type Value = int | str | tuple[Value, ...] | frozenset[Value] | dict[Value, Value]


class Reader:
    """Evaluates the values of the assignments of a text without executing it."""

    def __init__(self) -> None:
        self.names: dict[str, Value] = {}
        self.key_lines: dict[Value, int] = {}    # the line of every key of a dictionary

    def evaluate(self, node: ast.expr) -> Value:
        match node:
            case ast.Constant(value=int() as number) if not isinstance(number, bool):
                return number
            case ast.Constant(value=str() as string):
                return string
            case ast.Tuple(elts=elements):
                return tuple(self.evaluate(e) for e in elements)
            case ast.Set(elts=elements):
                return self.make_set(node, [self.evaluate(e) for e in elements])
            case ast.Dict(keys=keys, values=values):
                result: dict[Value, Value] = {}
                for key_node, value_node in zip(keys, values):
                    if key_node is None:
                        raise DFAError(node.lineno, '** is not allowed in a dictionary')
                    key = self.evaluate(key_node)
                    try:
                        if key in result:
                            raise DFAError(key_node.lineno, f'the key {key!r} occurs twice')
                    except TypeError:
                        raise DFAError(key_node.lineno, f'{ast.unparse(key_node)} cannot be a key') from None
                    result[key] = self.evaluate(value_node)
                    self.key_lines[key] = key_node.lineno
                return result
            case ast.Call(func=ast.Name(id='set' | 'frozenset'), args=[], keywords=[]):
                return frozenset()
            case ast.Name(id=name):
                if name not in self.names:
                    raise DFAError(node.lineno, f'the name {name} has not been assigned')
                return self.names[name]
            case _:
                raise DFAError(node.lineno, f'{ast.unparse(node)} is not allowed: only integers, strings, tuples, '
                                            'sets, dictionaries, set(), and names are')

    def make_set(self, node: ast.expr, elements: list[Value]) -> frozenset[Value]:
        try:
            return frozenset(elements)
        except TypeError:
            raise DFAError(node.lineno, f'the elements of {ast.unparse(node)} cannot be elements of a set') from None

    def read(self, text: str) -> DFA:
        if len(text) > MAX_LENGTH:
            raise DFAError(1, f'the text is longer than {MAX_LENGTH} characters')
        try:
            module = ast.parse(text)
        except SyntaxError as e:
            raise DFAError(e.lineno or 1, f'syntax error: {e.msg}') from None
        found: tuple[Value, ...] | None = None
        line = 1
        for statement in module.body:
            match statement:
                case ast.Assign(targets=[ast.Name(id=name)], value=value_node):
                    value = self.evaluate(value_node)
                    self.names[name] = value
                case ast.AnnAssign(target=ast.Name(id=name), value=ast.expr() as value_node):
                    value = self.evaluate(value_node)
                    self.names[name] = value
                case ast.Expr(value=value_node):
                    value = self.evaluate(value_node)
                case _:
                    raise DFAError(statement.lineno, 'only assignments like  name = value  are allowed')
            if isinstance(value, tuple) and len(value) == 5:
                if found is not None and value is not found:     # a name like F alone repeats the DFA
                    raise DFAError(statement.lineno, f'the text defines a second DFA here, but the first one in line '
                                   f'{line} would then be ignored: delete one of them')
                if found is None:
                    found, line = value, statement.lineno
        if found is None:
            raise DFAError(1, 'the text does not define a DFA, i.e. a tuple  Q, Σ, delta, q0, A  of five components')
        return self.check(found, line)

    @staticmethod
    def is_state(q: Value) -> bool:
        return (isinstance(q, int) or (isinstance(q, str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,9}', q) is not None))

    def check(self, value: tuple[Value, ...], line: int) -> DFA:
        """Check the components of the DFA defined in the given line."""
        states_value, sigma_value, delta_value, start, accepting_value = value
        states_set = self.as_set(states_value, line, 'Q, the set of states,')
        if not states_set:
            raise DFAError(line, 'Q, the set of states, must not be empty')
        for q in states_set:
            if not self.is_state(q):
                raise DFAError(line, f'the state {q!r} is neither an integer nor a name like q0')
        if len(states_set) > MAX_STATES:
            raise DFAError(line, f'the DFA has {len(states_set)} states, but at most {MAX_STATES} are allowed')
        states = frozenset(q for q in states_set if isinstance(q, (int, str)))
        sigma_set = self.as_set(sigma_value, line, 'Σ, the alphabet,')
        for c in sigma_set:
            if not (isinstance(c, str) and len(c) == 1 and c.isascii() and c.isalnum()):
                raise DFAError(line, f'the alphabet contains {c!r}, but its characters must be letters or digits')
        if len(sigma_set) > MAX_SIGMA:
            raise DFAError(line, f'the alphabet has {len(sigma_set)} characters, but at most {MAX_SIGMA} are allowed')
        sigma = tuple(sorted(c for c in sigma_set if isinstance(c, str)))
        if not isinstance(delta_value, dict):
            raise DFAError(line, 'delta, the transition function, must be a dictionary')
        if not isinstance(start, (int, str)) or start not in states:
            raise DFAError(line, f'the start state {start!r} is not an element of Q')
        accepting = self.as_set(accepting_value, line, 'A, the set of accepting states,')
        for q in accepting:
            if q not in states:
                raise DFAError(line, f'the accepting state {q!r} is not an element of Q')
        delta: dict[tuple[State, str], State] = {}
        for key, target in delta_value.items():
            key_line = self.key_lines.get(key, line)
            if not (isinstance(key, tuple) and len(key) == 2):
                raise DFAError(key_line, f'the key {key!r} of delta is not a pair (state, character)')
            p, c = key
            if not isinstance(p, (int, str)) or p not in states:
                raise DFAError(key_line, f'the state {p!r} of the key {key!r} is not an element of Q')
            if not isinstance(c, str) or c not in sigma:
                raise DFAError(key_line, f'the character {c!r} of the key {key!r} is not an element of Σ')
            if isinstance(target, (frozenset, dict)):
                raise DFAError(key_line, f'delta{key!r} must be a state, not a set: in a DFA, every transition '
                                         'leads to exactly one state')
            if not isinstance(target, (int, str)) or target not in states:
                raise DFAError(key_line, f'delta{key!r} is {target!r}, which is not an element of Q')
            delta[(p, c)] = target
        order = sorted_states(states)
        index = {q: i for i, q in enumerate(order)}
        transitions = dict(sorted(delta.items(), key=lambda item: (index[item[0][0]], item[0][1])))
        return DFA(tuple(order), sigma, transitions, start, frozenset(q for q in accepting if isinstance(q, (int, str))))

    @staticmethod
    def as_set(value: Value, line: int, what: str) -> frozenset[Value]:
        """value as a set, where {} counts as the empty set."""
        if isinstance(value, frozenset):
            return value
        if isinstance(value, dict) and not value:
            return frozenset()
        raise DFAError(line, f'{what} must be a set')


def parse_dfa(text: str) -> DFA:
    """Read a DFA in the notation of the notebooks."""
    return Reader().read(text)
