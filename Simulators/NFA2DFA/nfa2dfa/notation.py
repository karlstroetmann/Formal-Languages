"""NFAs in the notation of the notebooks: writing an NFA as Python text and reading it back.

As in the notebooks, an NFA F = ⟨Q, Σ, δ, q0, A⟩ is a tuple of five components, and the transition relation
is usually defined first as a dictionary that maps pairs (state, character) to sets of states.  The empty
string is written as '𝜀' or 'ε':

    delta = { (0, '𝜀'): {1, 2},
              (1, 'a'): {3},
              (2, 'b'): {3}
            }
    F = {0, 1, 2, 3}, {'a', 'b'}, delta, 0, {3}

The text is not executed.  It may only consist of assignments whose values are built from integers,
strings, tuples, sets, dictionaries, set(), and the names assigned before.  The NFA is the only value that
is a tuple of five components: a text with two such tuples is an error, since one of them would be ignored
silently.  The states are integers or names like q0, and the characters are letters or digits.
"""

from __future__ import annotations

import ast
import re

from .nfa import EPS, NFA, State, sorted_states

MAX_STATES = 10
"""The maximal number of states."""
MAX_LENGTH = 20_000
"""The maximal length of a text."""
EPSILONS = (EPS, 'ε')
"""The ways to write the empty string."""


class NFAError(ValueError):
    """An error in the text of an NFA: line is the number of the line that contains the error."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f'Line {line}: {message}')
        self.line = line


# ---------------------------------------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------------------------------------

def state_text(q: State) -> str:
    return str(q) if isinstance(q, int) else repr(q)


def set_text(states: frozenset[State]) -> str:
    return '{' + ', '.join(state_text(q) for q in sorted_states(states)) + '}' if states else 'set()'


def to_python(nfa: NFA) -> str:
    """The NFA in the notation of the notebooks."""
    entries = [f'({state_text(p)}, {c!r}): {set_text(targets)}' for (p, c), targets in nfa.delta.items()]
    if entries:
        delta = 'delta = { ' + ',\n          '.join(entries) + '\n        }'
    else:
        delta = 'delta = {}'
    sigma = '{' + ', '.join(repr(c) for c in nfa.sigma) + '}'
    return (f'{delta}\nF = {set_text(frozenset(nfa.states))}, {sigma}, delta, {state_text(nfa.start)}, '
            f'{set_text(nfa.accepting)}\n')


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
                        raise NFAError(node.lineno, '** is not allowed in a dictionary')
                    key = self.evaluate(key_node)
                    try:
                        if key in result:
                            raise NFAError(key_node.lineno, f'the key {key!r} occurs twice')
                    except TypeError:
                        raise NFAError(key_node.lineno, f'{ast.unparse(key_node)} cannot be a key') from None
                    result[key] = self.evaluate(value_node)
                    self.key_lines[key] = key_node.lineno
                return result
            case ast.Call(func=ast.Name(id='set' | 'frozenset'), args=[], keywords=[]):
                return frozenset()
            case ast.Name(id=name):
                if name not in self.names:
                    raise NFAError(node.lineno, f'the name {name} has not been assigned')
                return self.names[name]
            case _:
                raise NFAError(node.lineno, f'{ast.unparse(node)} is not allowed: only integers, strings, tuples, '
                                            'sets, dictionaries, set(), and names are')

    def make_set(self, node: ast.expr, elements: list[Value]) -> frozenset[Value]:
        try:
            return frozenset(elements)
        except TypeError:
            raise NFAError(node.lineno, f'the elements of {ast.unparse(node)} cannot be elements of a set') from None

    def read(self, text: str) -> NFA:
        if len(text) > MAX_LENGTH:
            raise NFAError(1, f'the text is longer than {MAX_LENGTH} characters')
        try:
            module = ast.parse(text)
        except SyntaxError as e:
            raise NFAError(e.lineno or 1, f'syntax error: {e.msg}') from None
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
                    raise NFAError(statement.lineno, 'only assignments like  name = value  are allowed')
            if isinstance(value, tuple) and len(value) == 5:
                if found is not None and value is not found:     # a name like F alone repeats the NFA
                    raise NFAError(statement.lineno, f'the text defines a second NFA here, but the first one in line '
                                   f'{line} would then be ignored: delete one of them')
                if found is None:
                    found, line = value, statement.lineno
        if found is None:
            raise NFAError(1, 'the text does not define an NFA, i.e. a tuple  Q, Σ, delta, q0, A  of five components')
        return self.check(found, line)

    @staticmethod
    def is_state(q: Value) -> bool:
        return (isinstance(q, int) or (isinstance(q, str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,9}', q) is not None))

    def check(self, value: tuple[Value, ...], line: int) -> NFA:
        """Check the components of the NFA defined in the given line."""
        states_value, sigma_value, delta_value, start, accepting_value = value
        states_set = self.as_set(states_value, line, 'Q, the set of states,')
        if not states_set:
            raise NFAError(line, 'Q, the set of states, must not be empty')
        for q in states_set:
            if not self.is_state(q):
                raise NFAError(line, f'the state {q!r} is neither an integer nor a name like q0')
        if len(states_set) > MAX_STATES:
            raise NFAError(line, f'the NFA has {len(states_set)} states, but at most {MAX_STATES} are allowed')
        states = frozenset(q for q in states_set if isinstance(q, (int, str)))
        sigma_set = self.as_set(sigma_value, line, 'Σ, the alphabet,')
        for c in sigma_set:
            if not (isinstance(c, str) and len(c) == 1 and c.isascii() and c.isalnum()):
                raise NFAError(line, f'the alphabet contains {c!r}, but its characters must be letters or digits')
        sigma = tuple(sorted(c for c in sigma_set if isinstance(c, str)))
        if not isinstance(delta_value, dict):
            raise NFAError(line, 'delta, the transition relation, must be a dictionary')
        if not isinstance(start, (int, str)) or start not in states:
            raise NFAError(line, f'the start state {start!r} is not an element of Q')
        accepting = self.as_set(accepting_value, line, 'A, the set of accepting states,')
        for q in accepting:
            if q not in states:
                raise NFAError(line, f'the accepting state {q!r} is not an element of Q')
        delta: dict[tuple[State, str], frozenset[State]] = {}
        for key, target in delta_value.items():
            key_line = self.key_lines.get(key, line)
            if not (isinstance(key, tuple) and len(key) == 2):
                raise NFAError(key_line, f'the key {key!r} of delta is not a pair (state, character)')
            p, c = key
            if not isinstance(p, (int, str)) or p not in states:
                raise NFAError(key_line, f'the state {p!r} of the key {key!r} is not an element of Q')
            if not isinstance(c, str) or (c not in sigma and c not in EPSILONS):
                raise NFAError(key_line, f'the character {c!r} of the key {key!r} is neither an element of Σ '
                                         f'nor {EPS!r}')
            c = EPS if c in EPSILONS else c
            if (p, c) in delta:
                raise NFAError(key_line, f'the key ({p!r}, {c!r}) occurs twice')
            targets = frozenset({target}) if isinstance(target, (int, str)) else target
            if not isinstance(targets, frozenset) and not (isinstance(targets, dict) and not targets):
                raise NFAError(key_line, f'delta{key!r} must be a set of states')
            for q in targets:
                if q not in states:
                    raise NFAError(key_line, f'delta{key!r} contains {q!r}, which is not an element of Q')
            if targets:
                delta[(p, c)] = frozenset(q for q in targets if isinstance(q, (int, str)))
        order = sorted_states(states)
        index = {q: i for i, q in enumerate(order)}
        transitions = dict(sorted(delta.items(), key=lambda item: (index[item[0][0]], item[0][1] != EPS, item[0][1])))
        return NFA(tuple(order), sigma, transitions, start, frozenset(q for q in accepting if isinstance(q, (int, str))))

    @staticmethod
    def as_set(value: Value, line: int, what: str) -> frozenset[Value]:
        """value as a set, where {} counts as the empty set."""
        if isinstance(value, frozenset):
            return value
        if isinstance(value, dict) and not value:
            return frozenset()
        raise NFAError(line, f'{what} must be a set')


def parse_nfa(text: str) -> NFA:
    """Read an NFA in the notation of the notebooks."""
    return Reader().read(text)
