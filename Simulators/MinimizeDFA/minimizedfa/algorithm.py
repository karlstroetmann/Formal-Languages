"""The minimization of a complete DFA as in Section 4.7 of the lecture notes and the notebook
08-Minimize-Table.

First, the states that cannot be reached from the start state are removed.  Then the separation table is
computed: it maps every pair (p, q) of separable states to the number of the step in which the pair has been
found.  Step 1 separates every accepting state from every non-accepting state, which gives the set V_0.  For
k >= 1, step k + 1 separates the pairs (p, q) for which there is a character c such that the pair
(δ(p, c), δ(q, c)) has been separated before, which gives the set V_k.  The steps stop as soon as a step finds
no new pairs.  Two states are equivalent iff they have not been separated.
"""

from __future__ import annotations

from .dfa import DFA, State

type Pair = tuple[State, State]
type Table = dict[Pair, int]


def reachable_iterations(dfa: DFA) -> list[list[State]]:
    """The sets R_0 = {q0}, R_1, ..., R_k of the fixpoint iteration R_(i+1) = R_i ∪ {δ(p, c) | p ∈ R_i, c ∈ Σ},
    where R_k is the first set with R_(k+1) = R_k.  Every set is a list in the order of dfa.states.
    """
    current = {dfa.start}
    result = [current]
    while True:
        following = current | {dfa.delta[(p, c)] for p in current for c in dfa.sigma}
        if following == current:
            break
        result.append(following)
        current = following
    return [[q for q in dfa.states if q in r] for r in result]


def separation_table(states: list[State], accepting: frozenset[State], dfa: DFA) -> Table:
    """The separation table of the complete DFA restricted to the given states, as the function
    separation_table of the notebook computes it.
    """
    table: Table = {(p, q): 1 for p in states for q in states if (p in accepting) != (q in accepting)}
    k = 1
    while True:
        k += 1
        new = {(p, q) for p in states for q in states for c in dfa.sigma
               if (p, q) not in table and table.get((dfa.delta[(p, c)], dfa.delta[(q, c)]), k) < k}
        if not new:
            return table
        table |= {pair: k for pair in new}


def reason(p: State, q: State, k: int, table: Table, dfa: DFA) -> str:
    """The smallest character c such that the pair (δ(p, c), δ(q, c)) has been separated before step k."""
    return min(c for c in dfa.sigma if table.get((dfa.delta[(p, c)], dfa.delta[(q, c)]), k) < k)


def equivalence_classes(states: list[State], table: Table) -> list[list[State]]:
    """The equivalence classes [q] = {p ∈ Q | (p, q) ∉ table}, ordered by their first elements, whose elements
    are in the order of states.
    """
    classes: list[list[State]] = []
    for q in states:
        if not any(q in c for c in classes):
            classes.append([p for p in states if (p, q) not in table])
    return classes
