"""Random DFAs whose minimization is worth showing.

A random DFA is built from a random minimal DFA M with the given number of states: every state of M is
split into one or more copies, and every transition of a copy leads to a random copy of the state to which
the transition of M leads.  All copies of a state of M are equivalent, and since M is minimal, the copies of
different states are not.  Hence the minimization of the DFA yields a DFA with as many states as M.  Finally,
states that cannot be reached are added, if they are asked for.
"""

from __future__ import annotations

import random

from .algorithm import equivalence_classes, reachable_iterations, separation_table
from .dfa import DFA, SIGMA, State

TRIES = 1000


def random_minimal(m: int, rng: random.Random) -> DFA:
    """A random minimal complete DFA with the states 0, ..., m - 1 and the start state 0 over the alphabet
    SIGMA.
    """
    states = tuple(range(m))
    for _ in range(TRIES):
        delta: dict[tuple[State, str], State] = {(q, c): rng.randrange(m) for q in states for c in SIGMA}
        if m == 1:
            accepting = frozenset(rng.sample(states, rng.randint(0, 1)))
        else:
            accepting = frozenset(rng.sample(states, rng.randint(1, m - 1)))
        dfa = DFA(states, SIGMA, delta, 0, accepting)
        if len(reachable_iterations(dfa)[-1]) < m:
            continue
        table = separation_table(list(states), accepting, dfa)
        if len(equivalence_classes(list(states), table)) == m:
            return dfa
    raise ValueError(f'no minimal DFA with {m} states was found')


def is_reachable(dfa: DFA, count: int) -> bool:
    """Whether the states 0, ..., count - 1 of the DFA can be reached from its start state."""
    return set(range(count)) <= set(reachable_iterations(dfa)[-1])


def split(minimal: DFA, count: int, rng: random.Random) -> DFA | None:
    """A DFA with the states 0, ..., count - 1 and the start state 0, all of which can be reached, that
    consists of copies of the states of the minimal DFA, or None if no such DFA has been found.  The state 0
    is a copy of the start state.  Every transition of a copy of the state s leads to a random copy of the
    state to which the transition of s leads.
    """
    m = len(minimal.states)
    # Only the states to which a transition leads can have copies that can be reached.
    targets = sorted(set(minimal.delta.values()), key=minimal.states.index)
    others = list(range(1, m)) + [rng.choice(targets) for _ in range(count - m)]
    rng.shuffle(others)
    origin = [0] + others      # origin[i] is the state of which i is a copy
    copies: dict[State, list[State]] = {s: [i for i in range(count) if origin[i] == s] for s in minimal.states}
    accepting = frozenset(i for i in range(count) if origin[i] in minimal.accepting)
    for _ in range(TRIES // 10):
        delta: dict[tuple[State, str], State] = {}
        for i in range(count):
            for c in minimal.sigma:
                delta[(i, c)] = rng.choice(copies[minimal.delta[(origin[i], c)]])
        dfa = DFA(tuple(range(count)), minimal.sigma, delta, 0, accepting)
        if is_reachable(dfa, count):
            return dfa
    return None


def random_dfa(n: int, m: int, unreachable: int, rng: random.Random) -> DFA:
    """A random complete DFA with the states q0, ..., q(n-1) and the start state q0 over the alphabet SIGMA,
    whose minimization has m states, where the given number of states cannot be reached.
    """
    reachable = n - unreachable
    if not 1 <= m <= reachable:
        raise ValueError(f'the minimal DFA must have between 1 and {reachable} states')
    for _ in range(TRIES):
        dfa = split(random_minimal(m, rng), reachable, rng)
        if dfa is not None:
            break
    else:
        raise ValueError('no DFA whose states can all be reached was found')
    delta = dict(dfa.delta)
    accepting = dfa.accepting
    for i in range(reachable, n):
        for c in SIGMA:
            delta[(i, c)] = rng.randrange(n)
        if rng.random() < 0.5:
            accepting |= {i}
    # The start state is q0, and the other states get their names in a random order.
    order = list(range(1, n))
    rng.shuffle(order)
    name: dict[State, State] = {i: f'q{k}' for k, i in enumerate([0] + order)}
    states: tuple[State, ...] = tuple(f'q{k}' for k in range(n))
    renamed: dict[tuple[State, str], State] = {(name[q], c): name[p] for (q, c), p in delta.items()}
    transitions: dict[tuple[State, str], State] = {(q, c): renamed[(q, c)] for q in states for c in SIGMA}
    return DFA(states, SIGMA, transitions, 'q0', frozenset(name[q] for q in accepting))
