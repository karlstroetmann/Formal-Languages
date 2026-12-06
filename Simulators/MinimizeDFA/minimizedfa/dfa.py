"""DFAs: their representation, their completion with a trap state, and the LaTeX and HTML forms of states.

As in the notebooks, a DFA F = ⟨Q, Σ, δ, q0, A⟩ maps a pair (q, c) to a state.  A DFA that has been edited may
be incomplete: complete() adds a trap state, to which all missing transitions lead, since the minimization
in Section 4.7 of the lecture notes assumes a complete DFA.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape

type State = int | str

SIGMA = ('a', 'b')
"""The alphabet of random DFAs."""
TRAP = 'trap'
"""The name of the trap state that complete() adds."""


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


def sorted_states(states: frozenset[State] | set[State] | tuple[State, ...] | list[State]) -> list[State]:
    return sorted(states, key=state_key)


@dataclass(frozen=True)
class DFA:
    """The DFA ⟨states, sigma, delta, start, accepting⟩.  states is sorted, except that a trap state comes
    last, and sigma is sorted.  delta may be incomplete.
    """
    states:    tuple[State, ...]
    sigma:     tuple[str, ...]
    delta:     dict[tuple[State, str], State]
    start:     State
    accepting: frozenset[State]

    def missing(self) -> list[tuple[State, str]]:
        """The pairs (q, c) for which δ(q, c) is undefined."""
        return [(q, c) for q in self.states for c in self.sigma if (q, c) not in self.delta]


def trap_name(states: tuple[State, ...]) -> str:
    """A name for the trap state that differs from all states."""
    name, n = TRAP, 1
    while name in states:
        n += 1
        name = f'{TRAP}{n}'
    return name


def complete(dfa: DFA) -> tuple[DFA, str | None]:
    """The DFA together with its trap state, if it is incomplete: every missing transition leads to the trap
    state, which is never left.  The second component is the name of the trap state, or None if the DFA is
    complete already.
    """
    missing = dfa.missing()
    if not missing:
        return dfa, None
    trap = trap_name(dfa.states)
    delta = dict(dfa.delta)
    for q, c in missing:
        delta[(q, c)] = trap
    for c in dfa.sigma:
        delta[(trap, c)] = trap
    return DFA(dfa.states + (trap,), dfa.sigma, delta, dfa.start, dfa.accepting), trap


# ---------------------------------------------------------------------------------------------------------
# LaTeX and HTML
# ---------------------------------------------------------------------------------------------------------

def name_parts(q: State) -> tuple[str, str] | None:
    """The letters and the number of a name like q5, or None if q is not such a name."""
    if isinstance(q, int):
        return None
    match = re.fullmatch(r'([A-Za-z]+)_?(\d+)', q)
    return (match.group(1), match.group(2)) if match else None


def state_latex(q: State) -> str:
    """The LaTeX code of a state: numbers as they are, names like q5 with the number as index."""
    if isinstance(q, int):
        return str(q)
    parts = name_parts(q)
    if parts:
        letters, number = parts
        name = letters if len(letters) == 1 else rf'\textit{{{letters}}}'
        return f'{name}_{{{number}}}'
    if re.fullmatch(r'[A-Za-z]', q):
        return q
    return r'\textit{' + q.replace('_', r'\_') + '}'


def set_latex(states: list[State]) -> str:
    """The LaTeX code of a set of states, whose elements are given in the order in which they are shown."""
    return r'\{' + ', '.join(state_latex(q) for q in states) + r'\}'


def char_latex(c: str) -> str:
    return rf'\mathtt{{{c}}}'


def sigma_latex(sigma: tuple[str, ...]) -> str:
    return r'\{' + ', '.join(char_latex(c) for c in sigma) + r'\}'


def caption_latex(dfa: DFA) -> str:
    """The alphabet, the start state, and the accepting states of the DFA."""
    return (rf'\Sigma = {sigma_latex(dfa.sigma)}, \quad q_0 = {state_latex(dfa.start)}, \quad '
            rf'A = {set_latex([q for q in dfa.states if q in dfa.accepting])}')


def state_label(q: State) -> str:
    """The text of a state in an HTML label of Graphviz: names like q5 with the number as index."""
    if isinstance(q, int):
        return str(q)
    parts = name_parts(q)
    if parts:
        letters, number = parts
        return f'<I>{escape(letters)}</I><SUB><FONT POINT-SIZE="11">{number}</FONT></SUB>'
    return f'<I>{escape(q)}</I>'
