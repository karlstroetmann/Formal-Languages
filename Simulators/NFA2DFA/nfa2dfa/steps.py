"""The construction of the DFA det(F) from an NFA F and the steps that show it.

The construction follows Section 4.3 of the lecture notes:  The start state is S_0 := ec(q_0).  Then, for the
states S_0, S_1, ... in the order in which they are found and for every character c, the step computes
Δ(S_i, c), which is either a new state S_k or a state found before.  An ε-closure ec(p) is computed when it
is needed for the first time; its fixpoint iteration M_0, M_1, ... is shown as micro steps.  The last steps
show the table of Δ, the accepting states, and det(F).

Every step is a dictionary that the browser carries out and undoes.  It has the key "kind":
- A step of kind "block" adds a new block with the name "block" to the right pane.  If "heading" is not
  None, a heading precedes the block.
- A step of kind "rows" adds rows to the block "block".
Both kinds of steps have the keys "rows", the rows they add, "reveal", the elements of the graph of det(F)
that become visible, "flag", the states of det(F) that are shown as accepting from now on, "focus" and
"target", the elements of the graphs that are highlighted while the step is the current one, "desc", which
describes the step for the status line, and "stop".  The steps described here are the micro steps.  Without
micro steps, the browser carries out all micro steps up to the next one whose key "stop" is True: the
computation of S_0, of every Δ(S_i, c), and every one of the last steps each form one step.

A row is a dictionary with the keys "lhs", "rel", "expr", "marked", "rule", and "only".  "expr" is a list of
pieces; the browser may break the line between two pieces.  While the step is the current one, the row shows
"marked" instead of "expr", if "marked" is not None, where the new parts are blue.  "rule" is a list of
justifications.  "only" is "micro" for a row that is shown only with micro steps, "coarse" for a row that is
shown only without micro steps, and None for a row that is always shown.  All texts may contain formulas
enclosed in \\( and \\).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .nfa import EPS, NFA, State, char_latex, edge_ids, node_id, set_latex, sorted_states, state_latex

type Step = dict[str, object]
type Row  = dict[str, object]

BLUE = '#1565c0'


def m(tex: str) -> str:
    return rf'\({tex}\)'


def color(tex: str, c: str) -> str:
    return rf'\textcolor{{{c}}}{{{tex}}}'


def s_name(i: int) -> str:
    return f'S_{{{i}}}'


def ec(q: State) -> str:
    return rf'\textsl{{ec}}({state_latex(q)})'


def delta_hat(q: State, c: str) -> str:
    return rf'\widehat{{\delta}}({state_latex(q)}, {char_latex(c)})'


def delta(q: State, c: str) -> str:
    return rf'\delta({state_latex(q)}, {char_latex(c)})'


def m_name(k: int) -> str:
    return f'M_{{{k}}}'


def set_pieces(states: frozenset[State], prefix: str = '', suffix: str = '',
               new: frozenset[State] = frozenset()) -> list[str]:
    """The pieces of the formula prefix {states} suffix, where the elements of new are blue: the prefix and
    every element are pieces of their own, so that the line can be broken between them.
    """
    items = [color(state_latex(q), BLUE) if q in new else state_latex(q) for q in sorted_states(states)]
    if not items:
        return [m(prefix + r'\{\}' + suffix)]
    pieces: list[str] = [m(prefix + '{}')] if prefix else []    # {} keeps the spacing of a final = or ∪
    for i, item in enumerate(items):
        tex = item
        if i == 0:
            tex = r'\{' + tex
        tex += ',' if i < len(items) - 1 else r'\}' + suffix
        pieces.append(m(tex))
    return pieces


def row(lhs: str = '', rel: str = '', expr: list[str] | None = None, marked: list[str] | None = None,
        rule: list[str] | None = None, only: str | None = None) -> Row:
    return {'lhs': lhs, 'rel': rel, 'expr': expr or [], 'marked': marked, 'rule': rule or [], 'only': only}


@dataclass
class Det:
    """The DFA det(F): its states S_0, S_1, ... as sets of states of F, and its transition function Δ."""
    nfa:   NFA
    sets:  list[frozenset[State]]       = field(default_factory=list)
    delta: dict[tuple[int, str], int]   = field(default_factory=dict)

    def accepting(self) -> list[int]:
        return [i for i, s in enumerate(self.sets) if s & self.nfa.accepting]


class TooManyStates(ValueError):
    pass


class Builder:
    """Computes det(F) and records the steps that show the computation."""

    def __init__(self, nfa: NFA, max_states: int) -> None:
        self.nfa = nfa
        self.det = Det(nfa)
        self.max_states = max_states
        self.closures: dict[State, frozenset[State]] = {}
        self.steps: list[Step] = []
        self.edges = edge_ids(nfa)

    # ---- graph elements ---------------------------------------------------------------------------------

    def nodes(self, states: frozenset[State] | set[State]) -> list[str]:
        return [node_id(self.nfa, q) for q in sorted_states(states)]

    def edges_from(self, sources: frozenset[State] | set[State], c: str) -> list[str]:
        return [self.edges[(p, q)] for p in sorted_states(sources) for q in sorted_states(self.nfa.targets(p, c))]

    # ---- steps ------------------------------------------------------------------------------------------

    def add(self, kind: str, block: str, rows: list[Row], desc: str, *, heading: str | None = None,
            reveal: list[str] | None = None, flag: list[str] | None = None, focus: list[str] | None = None,
            target: list[str] | None = None, stop: bool = False) -> None:
        self.steps.append({'kind': kind, 'block': block, 'heading': heading, 'rows': rows,
                           'reveal': reveal or [], 'flag': flag or [], 'focus': focus or [],
                           'target': target or [], 'desc': desc, 'stop': stop})

    def closure(self, p: State, block: str) -> frozenset[State]:
        """ec(p).  If it is needed for the first time and ε-transitions leave p, the steps of its fixpoint
        iteration are added to the block.
        """
        if p in self.closures:
            return self.closures[p]
        if not self.nfa.targets(p, EPS):
            self.closures[p] = frozenset({p})
            return self.closures[p]
        nfa = self.nfa
        current: frozenset[State] = frozenset({p})
        added = current
        k = 0
        self.add('rows', block, [row(m(m_name(0)), m('='), set_pieces(current),
                                     rule=[f'the fixpoint iteration that computes {m(ec(p))}'], only='micro')],
                 f'start the computation of ec({p})', focus=self.nodes(current))
        while True:
            sources = [q for q in sorted_states(added) if nfa.targets(q, EPS)]
            reached = frozenset(r for q in sources for r in nfa.targets(q, EPS))
            new = reached - current
            if not new:
                if sources:
                    reason = (f'fixpoint: the ε-transitions of the states added to {m(m_name(k))} lead to '
                              f'elements of {m(m_name(k))}')
                else:
                    reason = f'fixpoint: no ε-transition leaves the states added to {m(m_name(k))}'
                if k == 0:
                    reason = f'fixpoint: the ε-transitions of {m(state_latex(p))} lead to {m(state_latex(p))}'
                self.add('rows', block, [row(m(ec(p)), m('='), set_pieces(current, m_name(k) + ' = '),
                                             rule=[reason], only='micro')],
                         f'finish the computation of ec({p})', focus=self.nodes(current))
                self.closures[p] = current
                return current
            terms = ' \\cup '.join(delta(q, EPS) for q in sources)
            rule = [m(f'{delta(q, EPS)} = {set_latex(nfa.targets(q, EPS))}') for q in sources]
            following = current | new
            self.add('rows', block,
                     [row(m(m_name(k + 1)), m('='), set_pieces(following, f'{m_name(k)} \\cup {terms} = '),
                          set_pieces(following, f'{m_name(k)} \\cup {terms} = ', new=new), rule, only='micro')],
                     f'compute M{k + 1} for ec({p})', focus=self.nodes(current),
                     target=self.nodes(new) + [self.edges[(q, r)] for q in sources for r in sorted_states(nfa.targets(q, EPS))])
            current, added, k = following, new, k + 1

    def start_state(self) -> None:
        nfa = self.nfa
        q0 = nfa.start
        block = 'S0'
        heading = 'The States of det(F)'
        if not nfa.has_epsilon:
            s0 = frozenset({q0})
            reason = (f'{m("F")} has no ε-transitions: {m(r"\textsl{ec}(q) = \{q\}")} and '
                      f'{m(r"\widehat{\delta}(q, c) = \delta(q, c)")}')
            self.found(s0)
            self.add('block', block, [row(m(s_name(0)), m(':='), set_pieces(s0, ec(q0) + ' = '), rule=[reason])],
                     'compute the start state S0', heading=heading, reveal=['Sstart', 'estart', 'S0'],
                     target=['S0'] + self.nodes(s0), stop=True)
            return
        if not nfa.targets(q0, EPS):
            s0 = self.closure(q0, block)
            self.found(s0)
            self.add('block', block, [row(m(s_name(0)), m(':='), set_pieces(s0, ec(q0) + ' = '),
                                          rule=[f'no ε-transition leaves {m(state_latex(q0))}'])],
                     'compute the start state S0', heading=heading, reveal=['Sstart', 'estart', 'S0'],
                     target=['S0'] + self.nodes(s0), stop=True)
            return
        self.add('block', block, [row(m(s_name(0)), m(':='), [m(ec(q0))], rule=['the start state of det(F)'],
                                      only='micro')],
                 'compute the start state S0', heading=heading, focus=self.nodes({q0}))
        s0 = self.closure(q0, block)
        self.found(s0)
        # The last step of the fixpoint iteration, which shows ec(q_0), completes the start state.
        last = self.steps[-1]
        rows = last['rows']
        assert isinstance(rows, list)
        rows.append(row(m(s_name(0)), m(':='), set_pieces(s0, ec(q0) + ' = '), rule=['the start state of det(F)'],
                        only='coarse'))
        last.update(reveal=['Sstart', 'estart', 'S0'], target=['S0'] + self.nodes(s0), stop=True,
                    desc='compute the start state S0')

    def found(self, s: frozenset[State]) -> int:
        if len(self.det.sets) >= self.max_states:
            raise TooManyStates(f'det(F) has more than {self.max_states} states.')
        self.det.sets.append(s)
        return len(self.det.sets) - 1

    def transition(self, i: int, c: str) -> None:
        """The steps that compute Δ(S_i, c)."""
        nfa = self.nfa
        s = self.det.sets[i]
        block = f'D{i}-{c}'
        name = rf'\Delta({s_name(i)}, {char_latex(c)})'
        argument = rf'\Delta({set_latex(s)}, {char_latex(c)})'
        epsilon = nfa.has_epsilon
        if s:
            parts = ' \\cup '.join((delta_hat(q, c) if epsilon else delta(q, c)) for q in sorted_states(s))
            header = row(m(name), m('='), [m(f'{argument} = {parts}')], only='micro')
        else:
            header = row(m(name), m('='), [m(argument)], rule=['the empty set has no elements'], only='micro')
        self.add('block', block, [header], f'compute Δ(S{i}, {c})', focus=[f'S{i}'] + self.nodes(s))
        result: set[State] = set()
        for q in sorted_states(s):
            targets = nfa.targets(q, c)
            if epsilon:
                closures = [(p, self.closure(p, block)) for p in sorted_states(targets)]
                value = frozenset(r for _, p_closure in closures for r in p_closure)
                if closures:
                    terms = ' \\cup '.join(ec(p) for p, _ in closures)
                    expr = set_pieces(value, terms + ' = ')
                else:
                    expr = [m(r'\{\}')]
                rule = [m(f'{delta(q, c)} = {set_latex(targets)}')]
                rule += [m(f'{ec(p)} = {set_latex(p_closure)}') for p, p_closure in closures]
                lhs = delta_hat(q, c)
            else:
                value = targets
                expr = set_pieces(value)
                rule = []
                lhs = delta(q, c)
            result |= value
            self.add('rows', block, [row(m(lhs), m('='), expr, rule=rule, only='micro')],
                     f'compute Δ(S{i}, {c})', focus=self.nodes({q}),
                     target=self.edges_from({q}, c) + self.nodes(value))
        r = frozenset(result)
        edge = f'd{i}-{nfa.sigma.index(c)}'
        if r in self.det.sets:
            j = self.det.sets.index(r)
            rows = [row(m(name), m('='), set_pieces(r, suffix=f' = {s_name(j)}'),
                        rule=[f'{m(s_name(j))} has been found before'], only='micro'),
                    row('', '', set_pieces(r, f'{name} = {argument} = ', f' = {s_name(j)}'), only='coarse')]
            reveal = [edge]
        else:
            j = self.found(r)
            rows = [row(m(s_name(j)), m(':='), set_pieces(r, name + ' = '), rule=['a new state'], only='micro'),
                    row(m(s_name(j)), m(':='), set_pieces(r, f'{name} = {argument} = '), rule=['a new state'],
                        only='coarse')]
            reveal = [f'S{j}', edge]
        self.det.delta[(i, c)] = j
        self.add('rows', block, rows, f'compute Δ(S{i}, {c})', reveal=reveal,
                 focus=[f'S{i}'], target=[edge, f'S{j}'] + self.nodes(r), stop=True)

    def result(self) -> None:
        det = self.det
        nfa = self.nfa
        n = len(det.sets)
        names = ', '.join(s_name(i) for i in range(n))
        definitions = [m(f'{s_name(i)} = {set_latex(s)}' + (',' if i < n - 1 else '')) for i, s in enumerate(det.sets)]
        self.add('block', 'states', [row(m(r'\widehat{Q}'), m('='), [m(rf'\{{{names}\}}')],
                                         rule=[r'every \(\Delta(S_i, c)\) has been computed: no new state is found']),
                                     row(expr=definitions)],
                 'collect the states of det(F)', heading='The DFA det(F)', stop=True)
        columns = 'c' * n
        head = ' & '.join(s_name(i) for i in range(n))
        lines = [rf'{char_latex(c)} & ' + ' & '.join(s_name(det.delta[(i, c)]) for i in range(n)) for c in nfa.sigma]
        table = (rf'\begin{{array}}{{|c||{"|".join(columns)}|}} \hline \Delta & {head} \\ \hline\hline '
                 + r' \\ \hline '.join(lines) + r' \\ \hline \end{array}')
        self.add('block', 'table', [row(expr=[m(table)])], 'show the transition function Δ as a table', stop=True)
        accepting = det.accepting()
        result = r'\{' + ', '.join(s_name(i) for i in accepting) + r'\}'
        self.add('block', 'accepting',
                 [row(m(r'\widehat{A}'), m('='), [m(r'\bigl\{ M \in \widehat{Q} \bigm| M \cap A \not= \{\} \bigr\} = '
                                                    + result)],
                      rule=[m(f'A = {set_latex(nfa.accepting)}')]),
                  row(m(r'\textsl{det}(F)'), m('='), [m(rf'\bigl\langle \widehat{{Q}}, \Sigma, \Delta, {s_name(0)}, '
                                                       r'\widehat{A} \bigr\rangle')],
                      rule=[m(r'L\bigl(\textsl{det}(F)\bigr) = L(F)')])],
                 'compute the accepting states of det(F)', flag=[f'S{i}' for i in accepting],
                 focus=[f'S{i}' for i in accepting], target=self.nodes(nfa.accepting), stop=True)


def compute(nfa: NFA, max_states: int) -> tuple[Det, list[Step]]:
    """Compute det(F) and the steps that show the computation.  Raise TooManyStates if det(F) has more
    than max_states states.
    """
    builder = Builder(nfa, max_states)
    builder.start_state()
    i = 0
    while i < len(builder.det.sets):
        for c in nfa.sigma:
            builder.transition(i, c)
        i += 1
    builder.result()
    return builder.det, builder.steps
