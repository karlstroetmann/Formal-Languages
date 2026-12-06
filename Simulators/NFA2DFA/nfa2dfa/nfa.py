"""NFAs: their representation, random NFAs, the LaTeX form of states and sets of states, and the graphs.

As in the notebooks, an NFA F = ⟨Q, Σ, δ, q0, A⟩ maps a pair (q, c) to a set of states, where c is either a
character of Σ or the empty string ε.  The empty string is written as '𝜀', as in the notebooks.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from html import escape

EPS = '𝜀'
"""The empty string, as the notebooks write it."""
SIGMA = ('a', 'b')
"""The alphabet of random NFAs."""

type State = int | str


def state_key(q: State) -> tuple[int, str, int, str]:
    """The key that sorts states: numbers by their value, and names like q10 by their letters and then by
    their number, so that q2 comes before q10.
    """
    if isinstance(q, int):
        return 0, '', q, ''
    match = re.fullmatch(r'([^\d]*)(\d+)(.*)', q)
    if match:
        return 1, match.group(1), int(match.group(2)), match.group(3)
    return 1, q, -1, ''


def sorted_states(states: frozenset[State] | set[State] | tuple[State, ...]) -> list[State]:
    return sorted(states, key=state_key)


@dataclass(frozen=True)
class NFA:
    """The NFA ⟨states, sigma, delta, start, accepting⟩.  states and sigma are sorted, and delta contains no
    empty sets.
    """
    states:    tuple[State, ...]
    sigma:     tuple[str, ...]
    delta:     dict[tuple[State, str], frozenset[State]]
    start:     State
    accepting: frozenset[State]

    def targets(self, q: State, c: str) -> frozenset[State]:
        """δ(q, c), which is the empty set if delta has no entry for (q, c)."""
        return self.delta.get((q, c), frozenset())

    @property
    def has_epsilon(self) -> bool:
        return any(c == EPS for (_, c) in self.delta)


# ---------------------------------------------------------------------------------------------------------
# LaTeX
# ---------------------------------------------------------------------------------------------------------

def state_latex(q: State) -> str:
    """The LaTeX code of a state: numbers as they are, names like q5 with the number as index."""
    if isinstance(q, int):
        return str(q)
    match = re.fullmatch(r'([A-Za-z]+)_?(\d+)', q)
    if match:
        letters, number = match.groups()
        name = letters if len(letters) == 1 else rf'\textit{{{letters}}}'
        return f'{name}_{{{number}}}'
    if re.fullmatch(r'[A-Za-z]', q):
        return q
    return r'\textit{' + q.replace('_', r'\_') + '}'


def set_latex(states: frozenset[State] | set[State]) -> str:
    """The LaTeX code of a set of states, whose elements are sorted."""
    return r'\{' + ', '.join(state_latex(q) for q in sorted_states(states)) + r'\}'


def char_latex(c: str) -> str:
    return r'\varepsilon' if c == EPS else rf'\mathtt{{{c}}}'


def sigma_latex(sigma: tuple[str, ...]) -> str:
    return r'\{' + ', '.join(char_latex(c) for c in sigma) + r'\}'


def caption_latex(nfa: NFA) -> str:
    """The alphabet, the start state, and the accepting states of the NFA."""
    return (rf'\Sigma = {sigma_latex(nfa.sigma)}, \quad q_0 = {state_latex(nfa.start)}, \quad '
            rf'A = {set_latex(nfa.accepting)}')


# ---------------------------------------------------------------------------------------------------------
# Random NFAs
# ---------------------------------------------------------------------------------------------------------

def random_nfa(n: int, transitions: int, epsilons: int, rng: random.Random) -> NFA:
    """A random NFA with the states 0, ..., n, the start state 0, the alphabet {a, b}, the given number of
    transitions that read a character, and the given number of ε-transitions.  If there are at least n
    transitions, every state can be reached from the start state, since the first transitions form a tree.
    """
    states = list(range(n + 1))
    kinds = [False] * transitions + [True] * epsilons        # True: an ε-transition
    rng.shuffle(kinds)
    triples: set[tuple[int, str, int]] = set()
    for q in range(1, n + 1):
        if not kinds:
            break
        c = EPS if kinds.pop() else rng.choice(SIGMA)
        triples.add((rng.randrange(q), c, q))
    for epsilon in kinds:
        if epsilon:
            free = [(p, EPS, q) for p in states for q in states if p != q and (p, EPS, q) not in triples]
        else:
            free = [(p, c, q) for p in states for c in SIGMA for q in states if (p, c, q) not in triples]
        if free:
            triples.add(rng.choice(free))
    delta: dict[tuple[State, str], set[State]] = {}
    for p, c, q in sorted(triples, key=lambda t: (t[0], t[1] != EPS, t[1], t[2])):
        delta.setdefault((p, c), set()).add(q)
    candidates = states[1:] or states
    accepting = frozenset(rng.sample(candidates, rng.randint(1, max(1, (n + 1) // 2))))
    return NFA(tuple(states), SIGMA, {key: frozenset(value) for key, value in delta.items()}, 0, accepting)


# ---------------------------------------------------------------------------------------------------------
# Graphs
# ---------------------------------------------------------------------------------------------------------

def state_label(q: State) -> str:
    """The HTML label of a state in a graph: names like q5 with the number as index."""
    if isinstance(q, int):
        return str(q)
    match = re.fullmatch(r'([A-Za-z]+)_?(\d+)', q)
    if match:
        letters, number = match.groups()
        return f'<<I>{escape(letters)}</I><SUB><FONT POINT-SIZE="11">{number}</FONT></SUB>>'
    return f'<<I>{escape(q)}</I>>'


def node_id(nfa: NFA, q: State) -> str:
    return f'q{nfa.states.index(q)}'


def edge_ids(nfa: NFA) -> dict[tuple[State, State], str]:
    """The ids of the edges of the graph of the NFA: one edge for all transitions from p to q."""
    pairs = dict.fromkeys((p, q) for (p, _), targets in nfa.delta.items() for q in sorted_states(targets))
    return {pair: f't{i}' for i, pair in enumerate(pairs)}


def nfa_svg(nfa: NFA) -> str:
    """Draw the NFA with Graphviz from left to right.  All transitions from p to q are one edge whose label
    lists their characters.  The node of the state with the index i in nfa.states has the id "q<i>"; the
    edges have the ids of edge_ids.
    """
    import graphviz
    dot = graphviz.Digraph()
    dot.attr(rankdir='LR', fontname='Times', nodesep='0.3', ranksep='0.4')
    dot.attr('node', fontname='Times', fontsize='16', shape='circle', width='0.5', fixedsize='true')
    dot.attr('edge', fontname='Times', fontsize='15', arrowsize='0.7')
    dot.node('start', label='', shape='point', width='0.08', id='qstart')
    for q in nfa.states:
        dot.node(node_id(nfa, q), label=state_label(q), id=node_id(nfa, q),
                 shape='doublecircle' if q in nfa.accepting else 'circle')
    dot.edge('start', node_id(nfa, nfa.start), id='tstart')
    labels: dict[tuple[State, State], list[str]] = {}
    for (p, c), targets in nfa.delta.items():
        for q in targets:
            labels.setdefault((p, q), []).append(c)
    for (p, q), edge in edge_ids(nfa).items():
        chars = sorted(labels[(p, q)], key=lambda c: (c != EPS, c))
        text = ', '.join('ε' if c == EPS else c for c in chars)
        dot.edge(node_id(nfa, p), node_id(nfa, q), label=f' {text} ', id=edge)
    svg = dot.pipe(format='svg', encoding='utf-8')
    return svg[svg.index('<svg'):]


def svg_width(svg: str) -> float:
    """The width of the SVG element svg in points, as Graphviz specifies it."""
    match = re.search(r'<svg[^>]*\swidth="([\d.]+)pt"', svg)
    return float(match.group(1)) if match else 300.0
