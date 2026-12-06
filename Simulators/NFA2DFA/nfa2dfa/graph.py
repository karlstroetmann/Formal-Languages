"""The graph of the DFA det(F).

The graph of all states of det(F) is laid out once.  The browser hides its nodes and edges at first and
reveals them step by step, so that the layout does not change while the states are found.  The node of the
state S_i has the id "S<i>" and the edge of Δ(S_i, c) has the id "d<i>-<k>", where c is the k-th character
of the alphabet.  The accepting states are drawn as double circles whose inner circle stays hidden until
the step that computes the accepting states; the other states are circles as large as their outer circle.
"""

from __future__ import annotations

import graphviz

from .steps import Det


def dfa_svg(det: Det) -> str:
    dot = graphviz.Digraph()
    dot.attr(rankdir='LR', fontname='Times', nodesep='0.3', ranksep='0.45')
    dot.attr('node', fontname='Times', fontsize='16', shape='circle', width='0.5', fixedsize='true')
    dot.attr('edge', fontname='Times', fontsize='15', arrowsize='0.7')
    dot.node('start', label='', shape='point', width='0.08', id='Sstart')
    accepting = set(det.accepting())
    for i in range(len(det.sets)):
        label = f'<<I>S</I><SUB><FONT POINT-SIZE="11">{i}</FONT></SUB>>'
        if i in accepting:
            dot.node(f's{i}', label=label, id=f'S{i}', shape='doublecircle')
        else:
            # The outer circle of a double circle is 4 points larger than the circle given by width.
            dot.node(f's{i}', label=label, id=f'S{i}', width=f'{0.5 + 8 / 72:.4f}')
    dot.edge('start', 's0', id='estart')
    for (i, c), j in det.delta.items():
        k = det.nfa.sigma.index(c)
        if i == j:
            # Several loops of a state would be drawn on top of each other: they go to different sides.
            port = ('n', 's', 'e', 'w')[k % 4]
            dot.edge(f's{i}:{port}', f's{j}:{port}', label=f' {c} ', id=f'd{i}-{k}')
        else:
            dot.edge(f's{i}', f's{j}', label=f' {c} ', id=f'd{i}-{k}')
    svg = dot.pipe(format='svg', encoding='utf-8')
    return svg[svg.index('<svg'):]
