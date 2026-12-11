"""The steps that show how a DFA F is minimized.

The steps follow Section 4.8 of the lecture notes and the notebook 08-Minimize-Table:
1. If F is incomplete, a trap state makes it complete.
2. The fixpoint iteration R_0 = {q0}, R_1, ... computes the states that can be reached; the others are
   removed.
3. Step 1 separates every accepting state from every other state, which gives the set V_0 of separable
   pairs.  Step k + 1 separates the pairs ⟨p, q⟩ for which there is a character c such that the pair
   ⟨δ(p, c), δ(q, c)⟩ has been separated in one of the steps 1, ..., k, which gives V_k.  As in the lecture
   notes, every step ends with a table that contains the number of the step in which a pair has been
   separated.  The first step that separates no pair marks the remaining pairs as equivalent.
4. The last steps compute the equivalence classes, the transition function Δ, the start state, and the
   accepting states of Min(F).

Every step is a dictionary that the browser carries out and undoes.  It has the key "kind":
- A step of kind "block" adds a new block with the name "block" to the right pane.  If "heading" is not
  None, a heading precedes the block; if "title" is not None, a smaller title does.  If "table" is not None,
  the block ends with this table, a dictionary with the keys "prefix", "caption", "labels", and "entries":
  the cell in the row i and the column j has the id "<prefix>-<i>-<j>" and contains entries[i][j].
- A step of kind "rows" adds rows to the block "block".
Both kinds of steps have the keys "rows", the rows they add, "cells", a list of pairs [id, text] of cells of a
table that get a new text, "reveal", the elements of the graphs that become visible, "flag", the states of
Min(F) that are shown as accepting from now on, "remove", the elements of the graph of F that are shown as
removed from now on, "focus" and "target", the elements of the graphs and the cells of the tables that are
highlighted while the step is the current one, "desc", which describes the step for the status line, and
"stop".  The steps described here are the micro steps.  Without micro steps, the browser carries out all
micro steps up to the next one whose key "stop" is True: the completion of F, the computation of the
reachable states, the removal of the other states, every step of the separation, the equivalence classes,
the transition function Δ, and the last step each form one step.

A row is a dictionary with the keys "lhs", "rel", "expr", "marked", and "rule".  "expr" is a list of pieces;
the browser may break the line between two pieces.  While the step is the current one, the row shows
"marked" instead of "expr", if "marked" is not None, where the new parts are blue.  "rule" is a list of
justifications.  All texts may contain formulas enclosed in \\( and \\).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .algorithm import Table, equivalence_classes, reachable_iterations, reason, separation_table
from .dfa import DFA, State, char_latex, complete, state_latex
from .graph import edge_ids, min_delta, node_id

type Step = dict[str, object]
type Row  = dict[str, object]

BLUE = '#1565c0'
EQUIV = '∼'
"""The entry of the tables for equivalent states."""


def m(tex: str) -> str:
    return rf'\({tex}\)'


def blue(tex: str) -> str:
    return rf'\textcolor{{{BLUE}}}{{{tex}}}'


def pair(p: State, q: State) -> str:
    return rf'\langle {state_latex(p)}, {state_latex(q)} \rangle'


def delta(q: State, c: str) -> str:
    return rf'\delta({state_latex(q)}, {char_latex(c)})'


def eq_class(q: State) -> str:
    return rf'[{state_latex(q)}]_\sim'


def r_name(i: int) -> str:
    return f'R_{{{i}}}'


def v_name(i: int) -> str:
    return f'V_{{{i}}}'


def words(items: list[str]) -> str:
    """The items, separated by commas and "and"."""
    if len(items) <= 1:
        return ''.join(items)
    return ', '.join(items[:-1]) + ' and ' + items[-1]


def row(lhs: str = '', rel: str = '', expr: list[str] | None = None, marked: list[str] | None = None,
        rule: list[str] | None = None) -> Row:
    return {'lhs': lhs, 'rel': rel, 'expr': expr or [], 'marked': marked, 'rule': rule or []}


@dataclass
class Minimization:
    """The result of the minimization: the complete DFA F, its trap state, if one has been added, its
    states that can be reached, the separation table, and the equivalence classes, which are the states of
    Min(F).
    """
    dfa:     DFA
    trap:    str | None
    states:  list[State]
    table:   Table
    classes: list[list[State]]


class Builder:
    """Minimizes a DFA and records the steps that show the minimization."""

    def __init__(self, original: DFA) -> None:
        self.dfa, self.trap = complete(original)
        self.order = {q: i for i, q in enumerate(self.dfa.states)}
        self.edges = edge_ids(self.dfa)
        self.steps: list[Step] = []
        self.final = 1      # the number of the last step of the separation, which finds no new pair

    # ---- formulas and elements of the graph -------------------------------------------------------------

    def ordered(self, states: Iterable[State]) -> list[State]:
        return sorted(states, key=lambda q: self.order[q])

    def set_tex(self, states: Iterable[State]) -> str:
        return r'\{' + ', '.join(state_latex(q) for q in self.ordered(states)) + r'\}'

    def set_pieces(self, states: Iterable[State], prefix: str = '', suffix: str = '',
                   new: Iterable[State] = ()) -> list[str]:
        """The pieces of the formula prefix {states} suffix, where the elements of new are blue: the prefix and
        every element are pieces of their own, so that the line can be broken between them.
        """
        fresh = set(new)
        items = [blue(state_latex(q)) if q in fresh else state_latex(q) for q in self.ordered(states)]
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

    def nodes(self, states: Iterable[State]) -> list[str]:
        return [node_id(self.dfa, q) for q in self.ordered(set(states))]

    def edges_from(self, states: Iterable[State], chars: Iterable[str] | None = None) -> list[str]:
        """The edges of the transitions that read one of the characters from one of the states."""
        sigma = self.dfa.sigma if chars is None else tuple(chars)
        result = [self.edges[(p, self.dfa.delta[(p, c)])] for p in self.ordered(states) for c in sigma]
        return list(dict.fromkeys(result))

    # ---- steps ------------------------------------------------------------------------------------------

    def add(self, kind: str, block: str, rows: list[Row], desc: str, *, heading: str | None = None,
            title: str | None = None, table: dict[str, object] | None = None, cells: list[list[str]] | None = None,
            reveal: list[str] | None = None, flag: list[str] | None = None, remove: list[str] | None = None,
            focus: list[str] | None = None, target: list[str] | None = None, stop: bool = False) -> None:
        self.steps.append({'kind': kind, 'block': block, 'heading': heading, 'title': title, 'table': table,
                           'rows': rows, 'cells': cells or [], 'reveal': reveal or [], 'flag': flag or [],
                           'remove': remove or [], 'focus': focus or [], 'target': target or [], 'desc': desc,
                           'stop': stop})

    def completion(self) -> None:
        """The step that adds the trap state, if F is incomplete."""
        trap = self.trap
        if trap is None:
            return
        dfa = self.dfa
        # F is incomplete, hence its alphabet is not empty.
        added = [(q, c) for q in dfa.states if q != trap for c in dfa.sigma if dfa.delta[(q, c)] == trap]
        intro = (f'{m("F")} is incomplete: a new state {m(state_latex(trap))}, which is not accepting, makes it '
                 f'complete without changing {m("L(F)")}')
        rows = [row(m(delta(q, c)), m(':='), [m(state_latex(trap))],
                    rule=([intro] if i == 0 else []) + [f'{m(delta(q, c))} is undefined in {m("F")}'])
                for i, (q, c) in enumerate(added)]
        rows += [row(m(delta(trap, c)), m(':='), [m(state_latex(trap))], rule=['the trap state is never left'])
                 for c in dfa.sigma]
        sources = dict.fromkeys(q for q, _ in added)
        elements = [node_id(dfa, trap)] + [self.edges[(q, trap)] for q in sources] + [self.edges[(trap, trap)]]
        self.add('block', 'completion', rows, 'complete F with a trap state', heading='Completing F',
                 reveal=elements, target=elements, stop=True)

    def reachable(self) -> list[State]:
        """The steps of the fixpoint iteration that computes the reachable states, and the step that removes
        the other states.
        """
        dfa = self.dfa
        iterations = reachable_iterations(dfa)
        block = 'reachable'
        union = r' \cup \bigl\{ \delta(p, c) \bigm| p \in R_{%d} \wedge c \in \Sigma \bigr\} = '
        self.add('block', block, [row(m(r_name(0)), m('='), self.set_pieces(iterations[0]), rule=['the start state'])],
                 'compute the reachable states', heading='The Reachable States', target=self.nodes([dfa.start]))
        n = len(iterations) - 1
        for i in range(1, n + 2):
            previous = iterations[i - 1]
            last = set(previous) - set(iterations[i - 2]) if i >= 2 else set(previous)
            current = iterations[i] if i <= n else previous
            new = set(current) - set(previous)
            prefix = r_name(i - 1) + union % (i - 1)
            rule = [m(f'{delta(p, c)} = {state_latex(dfa.delta[(p, c)])}') for p in self.ordered(last) for c in dfa.sigma]
            added = f'only the states added to {m(r_name(i - 1))} can lead to new states'
            if i <= n:
                if i >= 2:
                    rule.insert(0, added + ':')
                self.add('rows', block, [row(m(r_name(i)), m('='), self.set_pieces(current, prefix),
                                             self.set_pieces(current, prefix, new=new), rule)],
                         f'compute R{i}', focus=self.nodes(last), target=self.edges_from(last) + self.nodes(new))
            else:
                if i >= 2:
                    rule.insert(0, f'fixpoint: {added}, but their transitions lead to elements of {m(r_name(n))}:')
                else:
                    rule.insert(0, f'fixpoint: the transitions of {m(state_latex(dfa.start))} lead to '
                                   f'{m(state_latex(dfa.start))}' + (':' if rule else ''))
                rows = [row(m(r_name(i)), m('='), [m(prefix + r_name(n))], rule=rule)]
                unreachable = [q for q in dfa.states if q not in current]
                if not unreachable:
                    rows.append(row(m('Q'), m('='), self.set_pieces(current, r_name(n) + ' = '),
                                    rule=['every state can be reached']))
                self.add('rows', block, rows, f'compute R{i}', focus=self.nodes(last),
                         target=self.edges_from(last) + self.nodes(current), stop=True)
        reachable = iterations[n]
        unreachable = [q for q in dfa.states if q not in reachable]
        if unreachable:
            removed = self.nodes(unreachable) + [edge for (p, q), edge in self.edges.items()
                                                 if p in unreachable or q in unreachable]
            states = words([m(state_latex(q)) for q in unreachable])
            verb = 'cannot be reached: it is removed' if len(unreachable) == 1 else 'cannot be reached: they are removed'
            self.add('rows', block, [row(m('Q'), m(':='), self.set_pieces(reachable, r_name(n) + ' = '),
                                         rule=[f'{states} {verb}'])],
                     'remove the states that cannot be reached', remove=removed, focus=self.nodes(unreachable),
                     stop=True)
        return reachable

    def separation(self, states: list[State]) -> Table:
        """The steps that compute the separation table, which they return."""
        dfa = self.dfa
        accepting = [q for q in states if q in dfa.accepting]
        others = [q for q in states if q not in dfa.accepting]
        table = separation_table(states, frozenset(accepting), dfa)
        index = {q: i for i, q in enumerate(states)}
        last = max(table.values(), default=1)
        labels = [m(state_latex(q)) for q in states]

        def cell(k: int, p: State, q: State) -> str:
            return f'c{k}-{index[p]}-{index[q]}'

        def snapshot(k: int, caption: str) -> dict[str, object]:
            """The table at the beginning of step k."""
            entries = [[EQUIV if p == q else str(table[(p, q)]) if table.get((p, q), k) < k else '' for q in states]
                       for p in states]
            return {'prefix': f'c{k}', 'caption': caption, 'labels': labels, 'entries': entries}

        def both(k: int, p: State, q: State) -> list[str]:
            return [cell(k, p, q), cell(k, q, p)] if p != q else [cell(k, p, q)]

        # Step 1
        separated = [(p, q) for p in states for q in states if table.get((p, q)) == 1]
        expr = [m(r'\bigl(A \times (Q \backslash A)\bigr) \cup \bigl((Q \backslash A) \times A\bigr)' +
                  ('' if separated else r' = \{\}'))]
        rule = ['every accepting state is separable from every state that is not accepting',
                m(f'A = {self.set_tex(accepting)}'), m(rf'Q \backslash A = {self.set_tex(others)}')]
        self.add('block', 'step1', [row(m(v_name(0)), m(':='), expr, rule=rule)],
                 'carry out step 1: separate the accepting states from the other states',
                 heading='The Separable States', title='Step 1', table=snapshot(1, 'The table after step 1:'),
                 cells=[[cell(1, p, q), '1'] for p, q in separated], focus=self.nodes(accepting),
                 target=[cell(1, p, q) for p, q in separated], stop=True)
        # Steps 2, ..., last
        for k in range(2, last + 1):
            block = f'step{k}'
            formula = (rf'\bigl\{{ \langle p, q \rangle \bigm| \exists c \in \Sigma: '
                       rf'\langle \delta(p, c), \delta(q, c) \rangle \in {v_name(k - 2)} \bigr\}}')
            self.add('block', block, [row(m(v_name(k - 1)), m(':='), [m(rf'{v_name(k - 2)} \cup {{}}'), m(formula)],
                                          rule=[f'the pairs found in step {k} get the number {k}'])],
                     f'carry out step {k}', title=f'Step {k}', table=snapshot(k, f'The table after step {k}:'))
            found = [(p, q) for i, p in enumerate(states) for q in states[i + 1:] if table.get((p, q)) == k]
            for n, (p, q) in enumerate(found):
                c = reason(p, q, k, table, dfa)
                p1, q1 = dfa.delta[(p, c)], dfa.delta[(q, c)]
                expr = [m(f'{delta(p, c)} = {state_latex(p1)},'), m(f'{delta(q, c)} = {state_latex(q1)},'), 'and',
                        m(rf'{state_latex(p1)} \not\sim {state_latex(q1)}')]
                rule = [f'{m(pair(p1, q1))} has been separated in step {table[(p1, q1)]}']
                self.add('rows', block, [row(m(rf'{state_latex(p)} \not\sim {state_latex(q)}'), 'because', expr,
                                             rule=rule)],
                         f'separate {p} and {q} in step {k}', cells=[[name, str(k)] for name in both(k, p, q)],
                         focus=self.nodes([p, q]) + both(k, p1, q1),
                         target=self.edges_from([p, q], [c]) + self.nodes([p1, q1]) + both(k, p, q),
                         stop=n == len(found) - 1)
        # The step that finds no new pair
        k = last + 1
        block = f'step{k}'
        remaining = [(p, q) for i, p in enumerate(states) for q in states[i + 1:] if (p, q) not in table]
        rule = [f'no pair is separated in step {k}: the pairs that have not been separated are equivalent']
        self.add('block', block, [row(m(v_name(k - 1)), m('='), [m(v_name(k - 2))], rule=rule)],
                 f'carry out step {k}', title=f'Step {k}',
                 table=snapshot(k, 'The final table: the pairs that have not been separated are equivalent.'),
                 stop=not remaining)
        for n, (p, q) in enumerate(remaining):
            expr = []
            focus = self.nodes([p, q])
            for i, c in enumerate(dfa.sigma):
                p1, q1 = dfa.delta[(p, c)], dfa.delta[(q, c)]
                comma = ',' if i < len(dfa.sigma) - 1 else ''
                expr.append(m(rf'\langle {delta(p, c)}, {delta(q, c)} \rangle = {pair(p1, q1)}{comma}'))
                focus += both(k, p1, q1)
            if dfa.sigma:
                rule = [f'none of these pairs has been separated: {m(rf"{state_latex(p)} \sim {state_latex(q)}")}']
            else:
                rule = [f'the alphabet is empty: {m(rf"{state_latex(p)} \sim {state_latex(q)}")}']
            targets = [dfa.delta[(r, c)] for r in (p, q) for c in dfa.sigma]
            self.add('rows', block, [row(m(pair(p, q)), ':', expr, rule=rule)],
                     f'show that {p} and {q} are equivalent', cells=[[name, EQUIV] for name in both(k, p, q)],
                     focus=list(dict.fromkeys(focus)),
                     target=self.edges_from([p, q]) + self.nodes(targets) + both(k, p, q),
                     stop=n == len(remaining) - 1)
        self.final = k
        return table

    def minimal(self, states: list[State], table: Table) -> list[list[State]]:
        """The steps that compute the equivalence classes, Δ, the start state, and the accepting states of
        Min(F).
        """
        dfa = self.dfa
        classes = equivalence_classes(states, table)
        index = {q: i for i, q in enumerate(states)}
        class_of = {q: i for i, cls in enumerate(classes) for q in cls}
        k = self.final

        all_classes = [m(r'\{' * (i == 0) + self.set_tex(cls) + (',' if i < len(classes) - 1 else r'\}'))
                       for i, cls in enumerate(classes)]
        for i, cls in enumerate(classes):
            rep = cls[0]
            columns = words([m(state_latex(q)) for q in cls])
            where = f'only in the column {columns}' if len(cls) == 1 else f'in the columns {columns}'
            rows = [row(m(eq_class(rep)), m('='), self.set_pieces(cls),
                        rule=[f'the row {m(state_latex(rep))} of the final table contains {m(r"\sim")} {where}'])]
            if i == len(classes) - 1:
                rows.append(row(m(r'\mathcal{Q}_\sim'), m('='), all_classes, rule=['the states of Min(F)']))
            cells = [f'c{k}-{index[rep]}-{index[q]}' for q in cls]
            self.add('block' if i == 0 else 'rows', 'classes', rows, f'compute the equivalence class of {rep}',
                     heading='The Minimal DFA Min(F)' if i == 0 else None, title='The Equivalence Classes' if i == 0 else None,
                     reveal=[f'm{i}'], focus=self.nodes(cls) + cells, target=[f'm{i}'], stop=i == len(classes) - 1)
        big_delta = min_delta(dfa, classes)
        for i, cls in enumerate(classes):
            rep = cls[0]
            rows = []
            for c in dfa.sigma:
                target = dfa.delta[(rep, c)]
                rows.append(row(m(rf'\Delta({self.set_tex(cls)}, {char_latex(c)})'), m('='),
                                [m(rf'[{delta(rep, c)}]_\sim ='), m(f'{eq_class(target)} =')]
                                + self.set_pieces(classes[class_of[target]])))
            edges = list(dict.fromkeys(f'u{i}-{big_delta[(i, c)]}' for c in dfa.sigma))
            targets = list(dict.fromkeys(f'm{big_delta[(i, c)]}' for c in dfa.sigma))
            if rows:
                self.add('block' if i == 0 else 'rows', 'delta', rows, f'compute the transitions of {class_tex_plain(cls)}',
                         title='The Transition Function Δ' if i == 0 else None, reveal=edges,
                         focus=[f'm{i}', node_id(dfa, rep)], target=edges + targets + self.edges_from([rep]),
                         stop=i == len(classes) - 1)
        start = class_of[dfa.start]
        accepting = [i for i, cls in enumerate(classes) if cls[0] in dfa.accepting]
        accepting_states = [q for q in states if q in dfa.accepting]
        result = [m(r'\{' * (n == 0) + self.set_tex(classes[i]) + (',' if n < len(accepting) - 1 else r'\}'))
                  for n, i in enumerate(accepting)] or [m(r'\{\}')]
        rows = [row(m(eq_class(dfa.start)), m('='), self.set_pieces(classes[start]), rule=['the start state of Min(F)']),
                row(m(r'\widehat{A}'), m('='), [m(r'\bigl\{ [q]_\sim \bigm| q \in A \bigr\} = {}')] + result,
                    rule=[m(f'A = {self.set_tex(accepting_states)}')]),
                row(m(r'\texttt{Min}(F)'), m('='),
                    [m(rf'\bigl\langle \mathcal{{Q}}_\sim, \Sigma, \Delta, {eq_class(dfa.start)}, \widehat{{A}} \bigr\rangle')],
                    rule=[m(r'L\bigl(\texttt{Min}(F)\bigr) = L(F)'),
                          f'{len(classes)} {"state" if len(classes) == 1 else "states"} instead of {len(states)}'])]
        flags = [f'm{i}' for i in accepting]
        self.add('block', 'result', rows, 'compute the start state and the accepting states of Min(F)',
                 title='The Start State and the Accepting States', reveal=['mstart', 'mestart'], flag=flags,
                 focus=self.nodes(accepting_states + [dfa.start]), target=flags + ['mestart'], stop=True)
        return classes


def class_tex_plain(states: list[State]) -> str:
    return '{' + ', '.join(str(q) for q in states) + '}'


def compute(original: DFA) -> tuple[Minimization, list[Step]]:
    """Minimize the DFA and compute the steps that show the minimization."""
    builder = Builder(original)
    builder.completion()
    states = builder.reachable()
    table = builder.separation(states)
    classes = builder.minimal(states, table)
    return Minimization(builder.dfa, builder.trap, states, table, classes), builder.steps
