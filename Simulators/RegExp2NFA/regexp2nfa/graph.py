"""The graph of the NFA A(r).

The graph of A(r) is laid out once.  The browser hides its nodes and edges at first and reveals them step by
step, so that the layout does not change while the NFAs of the subexpressions are constructed.  The node of
the state q has the id "n<q>" and the edge of the transition from p to q has the id "e<p>-<q>".  All states
are drawn as double circles whose inner circle is visible only while the state is the accepting state of the
NFA constructed last that contains it.
"""

from __future__ import annotations

import re

import graphviz

from .regexp import EPS
from .steps import Construction, edge, node


def nfa_svg(nfa: Construction) -> str:
    dot = graphviz.Digraph()
    dot.attr(rankdir='LR', fontname='Times', nodesep='0.25', ranksep='0.35')
    dot.attr('node', fontname='Times', fontsize='15', shape='doublecircle', width='0.42', fixedsize='true')
    dot.attr('edge', fontname='Times', fontsize='15', arrowsize='0.7')
    dot.node('start', label='', shape='point', width='0.08', id='nstart')
    for q in range(1, nfa.count + 1):
        dot.node(node(q), label=str(q), id=node(q))
    dot.edge('start', node(nfa.start), id='estart')
    for t in nfa.transitions:
        p, c, q = t
        dot.edge(node(p), node(q), label=' ε ' if c == EPS else f' {c} ', id=edge(t))
    svg = dot.pipe(format='svg', encoding='utf-8')
    return svg[svg.index('<svg'):]


def svg_width(svg: str) -> float:
    """The width of the SVG element svg in points, as Graphviz specifies it."""
    match = re.search(r'<svg[^>]*\swidth="([\d.]+)pt"', svg)
    return float(match.group(1)) if match else 300.0
