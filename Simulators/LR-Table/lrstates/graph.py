"""The graph of the LR states: the states are the nodes and the computations of goto are the edges.

The graph of all states is laid out once.  The browser hides its nodes and edges at first and reveals them
step by step, so that the layout does not change while the states are found.  The node of the state s_i has
the id "n<i>" and the edge of the goto with the number k has the id "e<k>".
"""

from __future__ import annotations

import re
from html import escape

import graphviz

from .grammar import is_literal, is_token_name
from .lr import Automaton


def edge_label(symbol: str) -> str:
    """The HTML label of an edge: literals in single quotes and typewriter type, names of tokens in small
    capitals, and variables in italics.
    """
    if is_literal(symbol):
        return f"<<FONT FACE=\"Courier\">'{escape(symbol[1:-1])}'</FONT>>"
    if is_token_name(symbol):
        first = len(symbol) - len(symbol.lstrip('_')) + 1
        rest = f'<FONT POINT-SIZE="11">{escape(symbol[first:])}</FONT>' if symbol[first:] else ''
        return f'<{escape(symbol[:first])}{rest}>'
    return f'<<I>{escape(symbol)}</I>>'


def to_svg(automaton: Automaton) -> str:
    """Draw the graph of all states with Graphviz and return it as an SVG element.  The graph is drawn from
    top to bottom, since it is then narrower than when it is drawn from left to right.
    """
    dot = graphviz.Digraph()
    dot.attr(rankdir='TB', fontname='Times', nodesep='0.3', ranksep='0.4')
    dot.attr('node', fontname='Times', fontsize='16', shape='circle', width='0.5', fixedsize='true')
    dot.attr('edge', fontname='Times', fontsize='15', arrowsize='0.7')
    dot.node('start', label='', shape='point', width='0.08', id='nstart')
    for state in automaton.states:
        dot.node(f's{state.number}', label=f'<<I>s</I><SUB><FONT POINT-SIZE="11">{state.number}</FONT></SUB>>', id=f'n{state.number}')
    dot.edge('start', 's0', id='estart')
    for goto in automaton.gotos:
        dot.edge(f's{goto.source}', f's{goto.target}', label=edge_label(goto.symbol), id=f'e{goto.number}')
    svg = dot.pipe(format='svg', encoding='utf-8')
    return svg[svg.index('<svg'):]


def svg_width(svg: str) -> float:
    """The width of the SVG element svg in points, as Graphviz specifies it."""
    match = re.search(r'<svg[^>]*\swidth="([\d.]+)pt"', svg)
    return float(match.group(1)) if match else 300.0
