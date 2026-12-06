"""The graphs of the DFA F and of the minimal DFA Min(F).

Both graphs are laid out once.  The node of the state with the index i in dfa.states has the id "q<i>", and
all transitions from p to q form one edge, whose label lists their characters and whose id edge_ids gives.
If a trap state has been added to F, it and the edges leading to it have the class "later": the browser hides
them until the step that adds the trap state.

The graph of Min(F) is hidden at first: the browser reveals its states, its edges, and its start state step
by step.  The state that is the i-th equivalence class has the id "m<i>", and the edge from the i-th class to
the j-th class has the id "u<i>-<j>".  Every state is drawn with two ellipses, and the inner one stays hidden
unless the state is accepting, so that the edges end at the outer ellipse.
"""

from __future__ import annotations

import re

import graphviz

from .dfa import DFA, State, state_label


def node_id(dfa: DFA, q: State) -> str:
    return f'q{dfa.states.index(q)}'


def edge_ids(dfa: DFA) -> dict[tuple[State, State], str]:
    """The ids of the edges of the graph of the DFA: one edge for all transitions from p to q."""
    pairs = dict.fromkeys((p, q) for (p, _), q in dfa.delta.items())
    return {pair: f't{i}' for i, pair in enumerate(pairs)}


def edge_labels[S](delta: dict[tuple[S, str], S], sigma: tuple[str, ...]) -> dict[tuple[S, S], str]:
    """The labels of the edges: the characters of all transitions from p to q form the label of one edge."""
    labels: dict[tuple[S, S], list[str]] = {}
    for (p, c), q in delta.items():
        labels.setdefault((p, q), []).append(c)
    return {pair: ', '.join(sorted(chars, key=sigma.index)) for pair, chars in labels.items()}


def finish(dot: graphviz.Digraph) -> str:
    svg = dot.pipe(format='svg', encoding='utf-8')
    return svg[svg.index('<svg'):]


def new_graph() -> graphviz.Digraph:
    dot = graphviz.Digraph()
    dot.attr(rankdir='LR', fontname='Times', nodesep='0.3', ranksep='0.4')
    dot.attr('node', fontname='Times', fontsize='16', width='0.5', height='0.5', margin='0.04')
    dot.attr('edge', fontname='Times', fontsize='15', arrowsize='0.7')
    return dot


def dfa_svg(dfa: DFA, trap: str | None) -> str:
    """The graph of the DFA F, which has been completed with the trap state trap, if it is not None."""
    dot = new_graph()
    dot.node('start', label='', shape='point', width='0.08', id='qstart')
    for q in dfa.states:
        extra = {'class': 'later'} if q == trap else {}
        dot.node(node_id(dfa, q), label=f'<{state_label(q)}>', id=node_id(dfa, q),
                 shape='doublecircle' if q in dfa.accepting else 'circle', **extra)
    dot.edge('start', node_id(dfa, dfa.start), id='tstart')
    labels = edge_labels(dfa.delta, dfa.sigma)
    for (p, q), edge in edge_ids(dfa).items():
        extra = {'class': 'later'} if q == trap else {}
        dot.edge(node_id(dfa, p), node_id(dfa, q), label=f' {labels[(p, q)]} ', id=edge, **extra)
    return finish(dot)


def class_label(states: list[State]) -> str:
    """The HTML label of an equivalence class: the set of its states."""
    return '<{' + ', '.join(state_label(q) for q in states) + '}>'


def min_delta(dfa: DFA, classes: list[list[State]]) -> dict[tuple[int, str], int]:
    """The transition function Δ of Min(F) for the classes with the given indices: Δ([q], c) = [δ(q, c)]."""
    index = {q: i for i, states in enumerate(classes) for q in states}
    return {(i, c): index[dfa.delta[(states[0], c)]] for i, states in enumerate(classes) for c in dfa.sigma}


def min_svg(dfa: DFA, classes: list[list[State]]) -> str:
    """The graph of Min(F), whose states are the equivalence classes of the complete DFA F."""
    dot = new_graph()
    dot.node('start', label='', shape='point', width='0.08', id='mstart')
    index = {q: i for i, states in enumerate(classes) for q in states}
    for i, states in enumerate(classes):
        dot.node(f'm{i}', label=class_label(states), id=f'm{i}', shape='ellipse', peripheries='2')
    dot.edge('start', f'm{index[dfa.start]}', id='mestart')
    labels = edge_labels(min_delta(dfa, classes), dfa.sigma)
    for (i, j), label in labels.items():
        dot.edge(f'm{i}', f'm{j}', label=f' {label} ', id=f'u{i}-{j}')
    return finish(dot)


def svg_width(svg: str) -> float:
    """The width of the SVG element svg in points, as Graphviz specifies it."""
    match = re.search(r'<svg[^>]*\swidth="([\d.]+)pt"', svg)
    return float(match.group(1)) if match else 300.0

