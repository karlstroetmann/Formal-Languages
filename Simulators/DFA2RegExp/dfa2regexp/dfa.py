"""Random deterministic finite automata and their graphs."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass

import graphviz

SIGMA = ('a', 'b')
"""The alphabet of the generated automata."""


@dataclass(frozen=True)
class DFA:
    """A DFA whose states are numbers.  As in the lecture notes, the states are q_0, ..., q_n, where q_0 is
    the start state: states lists the start state first and then the other states in increasing order.
    Random DFAs have the states 0, ..., n.

    The transition function delta need not be total: a missing entry means that there is no transition.
    """
    states:    tuple[int, ...]
    sigma:     tuple[str, ...]
    delta:     dict[tuple[int, str], int]
    accepting: frozenset[int]

    @property
    def n(self) -> int:
        return len(self.states) - 1

    @property
    def start(self) -> int:
        return self.states[0]


def max_transitions(n: int) -> int:
    """The number of transitions of a complete DFA with the states 0, ..., n."""
    return (n + 1) * len(SIGMA)


def random_dfa(n: int, transitions: int, rng: random.Random) -> DFA:
    """Create a random DFA with the states 0, ..., n and the given number of transitions.

    If there are at least n transitions, every state is reachable from the start state 0.  The DFA has
    at least one accepting state.
    """
    if n < 0:
        raise ValueError('n must not be negative')
    if not 0 <= transitions <= max_transitions(n):
        raise ValueError(f'a DFA with {n + 1} states and the alphabet {{a, b}} has between 0 and '
                         f'{max_transitions(n)} transitions')
    states = list(range(n + 1))
    slots  = [(q, c) for q in states for c in SIGMA]
    delta: dict[tuple[int, str], int] = {}
    # First, a spanning tree makes the states reachable from 0, as far as the transitions suffice.
    others = states[1:]
    rng.shuffle(others)
    reached = [0]
    for q in others:
        if len(delta) == transitions:
            break
        source = rng.choice([s for s in slots if s not in delta and s[0] in reached])
        delta[source] = q
        reached.append(q)
    # The remaining transitions are chosen at random.
    free = [s for s in slots if s not in delta]
    for source in rng.sample(free, transitions - len(delta)):
        delta[source] = rng.choice(states)
    count = rng.randint(1, max(1, (n + 1) // 2))
    accepting = frozenset(rng.sample(states, count))
    return DFA(tuple(states), SIGMA, dict(sorted(delta.items())), accepting)


def to_svg(dfa: DFA) -> str:
    """Draw dfa with Graphviz and return the drawing as an SVG element.

    Transitions between the same two states are drawn as one edge with all their characters as label.
    """
    dot = graphviz.Digraph()
    dot.attr(rankdir='LR', fontname='Helvetica')
    dot.attr('node', fontname='Helvetica', fontsize='16', shape='circle', width='0.5', fixedsize='true')
    dot.attr('edge', fontname='Helvetica', fontsize='16')
    dot.node('start', label='', shape='point', width='0.08', color='#1565c0')
    for q in dfa.states:
        dot.node(str(q), shape='doublecircle' if q in dfa.accepting else 'circle')
    dot.edge('start', str(dfa.start))
    labels: dict[tuple[int, int], list[str]] = {}
    for (p, c), q in dfa.delta.items():
        labels.setdefault((p, q), []).append(c)
    for (p, q), chars in labels.items():
        dot.edge(str(p), str(q), label=' ' + ', '.join(chars) + ' ')
    svg = dot.pipe(format='svg', encoding='utf-8')
    return svg[svg.index('<svg'):]


def caption_latex(dfa: DFA) -> str:
    """The LaTeX code of the alphabet, the start state, and the accepting states of dfa."""
    sigma = ', '.join(rf'\mathtt{{{c}}}' for c in dfa.sigma)
    accepting = ', '.join(str(q) for q in sorted(dfa.accepting))
    return rf'\Sigma = \{{{sigma}\}}, \quad q_0 = {dfa.start}, \quad A = \{{{accepting}\}}'


def svg_width(svg: str) -> float:
    """The width of the SVG element svg in points, as Graphviz specifies it."""
    m = re.search(r'<svg[^>]*\swidth="([\d.]+)pt"', svg)
    return float(m.group(1)) if m else 300.0
