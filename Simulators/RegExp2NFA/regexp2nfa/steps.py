"""The construction of the NFA A(r) for a regular expression r and the steps that show it.

The construction follows Section 4.4 of the lecture notes and the method toNFA of the notebook
03-Regexp-2-NFA:  A(r) is constructed by recursion on r, so the NFAs of the subexpressions are constructed
from the inside out, the left operand before the right one.  The states are the numbers 1, 2, ... in the
order in which the method getNewState creates them: an atom, a union, and a Kleene closure create two new
states, while a concatenation adds an ε-transition from the accepting state of A(r1) to the start state of
A(r2).  Every subexpression is one step; the last step shows A(r).

Every step is a dictionary that the browser carries out and undoes.  It adds a new block with the name
"block" and the rows "rows" to the right pane; if "heading" is not None, a heading precedes the block.
"reveal" are the elements of the graph that become visible, "flag" the states that are shown as accepting
from now on, and "unflag" the states that are no longer accepting.  "focus" and "target" are the elements
of the graph that are highlighted while the step is the current one: the states of the NFAs that the step
combines and the states and transitions that it adds.  "regexp" is the regular expression r as a formula
where the current subexpression is blue and its operands have a yellow background.  "desc" describes the
step for the status line.

A row is a dictionary with the keys "lhs", "rel", "expr", and "rule".  "expr" is a list of pieces; the
browser may break the line between two pieces.  "rule" is a list of justifications.  All texts may contain
formulas enclosed in \\( and \\).
"""

from __future__ import annotations

from dataclasses import dataclass

from .regexp import EPS, BinaryOp, Path, RegExp, UnaryOp, char_latex, characters, sigma_latex, to_latex, to_text

type Step = dict[str, object]
type Row  = dict[str, object]
type Transition = tuple[int, str, int]


def m(tex: str) -> str:
    return rf'\({tex}\)'


def row(lhs: str, rel: str, expr: list[str], rule: list[str]) -> Row:
    return {'lhs': lhs, 'rel': rel, 'expr': expr, 'rule': rule}


def set_latex(states: list[int]) -> str:
    return r'\{' + ', '.join(str(q) for q in states) + r'\}'


def mapsto(p: int, c: str, states: list[int]) -> str:
    return rf'\langle {p}, {char_latex(c)} \rangle \mapsto {set_latex(states)}'


def tuple_latex(q: str, delta: str, start: int, accept: int) -> str:
    return rf'\langle {q}, \Sigma, {delta}, {start}, \{{{accept}\}} \rangle'


def node(q: int) -> str:
    return f'n{q}'


def edge(t: Transition) -> str:
    p, _, q = t
    return f'e{p}-{q}'


@dataclass(frozen=True)
class Fragment:
    """The NFA A(s) of a subexpression s: its states are low, ..., high."""
    low: int
    high: int
    start: int
    accept: int

    def nodes(self) -> list[str]:
        return [node(q) for q in range(self.low, self.high + 1)]

    def describe(self, s: RegExp, index: str) -> str:
        """A(s) = ⟨Q_i, Σ, δ_i, start, {accept}⟩, where index is i."""
        return m(f'A({to_latex(s)}) = ' + tuple_latex(f'Q{index}', rf'\delta{index}', self.start, self.accept))


class Builder:
    """Constructs A(r) as the method toNFA of the notebook does and records the steps."""

    def __init__(self, r: RegExp) -> None:
        self.r = r
        self.count = 0
        self.transitions: list[Transition] = []
        self.steps: list[Step] = []

    def new_state(self) -> int:
        self.count += 1
        return self.count

    def add(self, s: RegExp, path: Path, expr: list[str], rule: list[str], new: list[int],
            transitions: list[Transition], operands: list[tuple[Path, Fragment]], accept: int) -> None:
        self.transitions += transitions
        elements = [node(q) for q in new] + [edge(t) for t in transitions]
        marks = {path: 'blue'} | {p: 'yellow' for p, _ in operands}
        self.steps.append({
            'kind': 'block', 'block': f'b{len(self.steps)}',
            'heading': 'The NFAs of the subexpressions' if not self.steps else None,
            'rows': [row(m(f'A({to_latex(s)})'), m('='), expr, rule)],
            'reveal': elements, 'flag': [node(accept)], 'unflag': [node(f.accept) for _, f in operands],
            'focus': [n for _, f in operands for n in f.nodes()], 'target': elements,
            'regexp': to_latex(self.r, marks), 'desc': f'construct A({to_text(s)})',
        })

    def build(self, s: RegExp, path: Path = ()) -> Fragment:
        match s:
            case int() | str():
                return self.atom(s, path)
            case (s1, '*'):
                f = self.build(s1, path + (0,))
                return self.kleene(s, path, f)
            case (s1, op, s2):
                f1 = self.build(s1, path + (0,))
                f2 = self.build(s2, path + (2,))
                if op == '⋅':
                    return self.catenate(s, path, f1, f2)
                return self.disjunction(s, path, f1, f2)

    def atom(self, s: int | str, path: Path) -> Fragment:
        """A(∅), A(ε), and A(c) have two new states q0 and q1."""
        q0 = self.new_state()
        q1 = self.new_state()
        transitions: list[Transition] = []
        delta = r'\{\}'
        rule = [f'two new states {m(str(q0))} and {m(str(q1))}']
        if isinstance(s, str):
            transitions = [(q0, s, q1)]
            delta = r'\{' + mapsto(q0, s, [q1]) + r'\}'
        else:
            rule.append('no transitions')
        expr = [rf'\(\langle {set_latex([q0, q1])},\)', r'\(\Sigma,\)', m(delta + ','), m(f'{q0},'),
                m(rf'\{{{q1}\}} \rangle')]
        self.add(s, path, expr, rule, [q0, q1], transitions, [], q1)
        return Fragment(q0, q1, q0, q1)

    def catenate(self, s: tuple[RegExp, BinaryOp, RegExp], path: Path, f1: Fragment, f2: Fragment) -> Fragment:
        """A(s1 ⋅ s2) adds an ε-transition from the accepting state of A(s1) to the start state of A(s2)."""
        s1, _, s2 = s
        t = (f1.accept, EPS, f2.start)
        expr = [m(r'\langle Q_1 \cup Q_2,'), m(r'\Sigma,'),
                m(r'\{' + mapsto(f1.accept, EPS, [f2.start]) + r'\} \cup \delta_1 \cup \delta_2,'),
                m(f'{f1.start},'), m(rf'\{{{f2.accept}\}} \rangle')]
        rule = [f1.describe(s1, '_1'), f2.describe(s2, '_2')]
        self.add(s, path, expr, rule, [], [t], [(path + (0,), f1), (path + (2,), f2)], f2.accept)
        return Fragment(f1.low, f2.high, f1.start, f2.accept)

    def disjunction(self, s: tuple[RegExp, BinaryOp, RegExp], path: Path, f1: Fragment, f2: Fragment) -> Fragment:
        """A(s1 + s2) has a new start state q0 and a new accepting state q5."""
        s1, _, s2 = s
        q0 = self.new_state()
        q5 = self.new_state()
        transitions = [(q0, EPS, f1.start), (q0, EPS, f2.start), (f1.accept, EPS, q5), (f2.accept, EPS, q5)]
        expr = [m(rf'\langle {set_latex([q0, q5])} \cup Q_1 \cup Q_2,'), m(r'\Sigma,'),
                m(r'\{' + mapsto(q0, EPS, [f1.start, f2.start]) + ','), m(mapsto(f1.accept, EPS, [q5]) + ','),
                m(mapsto(f2.accept, EPS, [q5]) + r'\} \cup \delta_1 \cup \delta_2,'), m(f'{q0},'),
                m(rf'\{{{q5}\}} \rangle')]
        rule = [f1.describe(s1, '_1'), f2.describe(s2, '_2'), f'two new states {m(str(q0))} and {m(str(q5))}']
        self.add(s, path, expr, rule, [q0, q5], transitions, [(path + (0,), f1), (path + (2,), f2)], q5)
        return Fragment(f1.low, q5, q0, q5)

    def kleene(self, s: tuple[RegExp, UnaryOp], path: Path, f: Fragment) -> Fragment:
        """A(s1*) has a new start state q0 and a new accepting state q3."""
        s1, _ = s
        q0 = self.new_state()
        q3 = self.new_state()
        transitions = [(q0, EPS, f.start), (q0, EPS, q3), (f.accept, EPS, f.start), (f.accept, EPS, q3)]
        expr = [m(rf'\langle {set_latex([q0, q3])} \cup Q,'), m(r'\Sigma,'),
                m(r'\{' + mapsto(q0, EPS, [f.start, q3]) + ','),
                m(mapsto(f.accept, EPS, [f.start, q3]) + r'\} \cup \delta,'), m(f'{q0},'),
                m(rf'\{{{q3}\}} \rangle')]
        rule = [f.describe(s1, ''), f'two new states {m(str(q0))} and {m(str(q3))}']
        self.add(s, path, expr, rule, [q0, q3], transitions, [(path + (0,), f)], q3)
        return Fragment(f.low, q3, q0, q3)

    def result(self, f: Fragment) -> None:
        """The last step shows A(r) and marks its start state."""
        n = self.count
        states = r'\{1, 2\}' if n == 2 else rf'\{{1, \ldots, {n}\}}'
        chars = characters(self.r)
        rows = [
            row(m('A(r)'), m('='), [m(tuple_latex('Q', r'\delta', f.start, f.accept))],
                [m(r'L\bigl(A(r)\bigr) = L(r)'),
                 f'no transition leads to the start state {m(str(f.start))}',
                 f'no transition leaves the accepting state {m(str(f.accept))}']),
            row(m('Q'), m('='), [m(states)],
                ['two states for every character, ε, ∅, +, and * of r']),
            row(m(r'\Sigma'), m('='), [m(sigma_latex(self.r).removeprefix(r'\Sigma = '))],
                ['the characters that occur in r' if chars else 'no character occurs in r']),
        ]
        elements = ['nstart', 'estart']
        self.steps.append({
            'kind': 'block', 'block': 'result', 'heading': 'The NFA A(r)', 'rows': rows,
            'reveal': elements, 'flag': [], 'unflag': [], 'focus': [],
            'target': elements + [node(f.start), node(f.accept)],
            'regexp': to_latex(self.r), 'desc': 'show the NFA A(r)',
        })


@dataclass(frozen=True)
class Construction:
    """The NFA A(r): its states are 1, ..., count."""
    count: int
    transitions: list[Transition]
    start: int
    accept: int


def compute(r: RegExp) -> tuple[Construction, list[Step]]:
    builder = Builder(r)
    f = builder.build(r)
    builder.result(f)
    return Construction(builder.count, builder.transitions, f.start, f.accept), builder.steps
