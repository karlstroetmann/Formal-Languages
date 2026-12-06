"""The LR(1) states of a grammar and their conflicts, computed in the order of a computation by hand.

The computation follows Chapter 10 of the lecture notes:
- The start state is s_0 = closure({ŝ → • s: $}).
- The closure of a set of extended marked rules (e.m.r.s) is computed by a fixpoint iteration
  K_0, K_1, ...: K_(n+1) adds the successors of the e.m.r.s that K_n has added.  The successors of an e.m.r.
  a → β • c δ: L, where c is a variable, are the e.m.r.s c → • γ: ⋃{First(δ t) | t ∈ L} for every rule
  c → γ.  Afterwards, the e.m.r.s with the same core are combined.
- The states are processed in the order in which they are found and, for every state, the symbols after
  the dot in the order in which they occur.  goto(s, x) yields a new state if no state found so far has
  its kernel, i.e. the e.m.r.s of s with x after the dot, where the dot has been moved over x.

The functions record every step of this computation, so that it can be shown step by step.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .grammar import END, START, FirstSets, Grammar, Rule

type Core = tuple[str, tuple[str, ...], tuple[str, ...]]


@dataclass(frozen=True)
class EMR:
    """The extended marked rule head → alpha • beta: follow."""
    head:   str
    alpha:  tuple[str, ...]
    beta:   tuple[str, ...]
    follow: frozenset[str]

    @property
    def core(self) -> Core:
        return self.head, self.alpha, self.beta

    @property
    def complete(self) -> bool:
        return len(self.beta) == 0

    @property
    def next_symbol(self) -> str | None:
        return self.beta[0] if self.beta else None

    def moved(self) -> EMR:
        """The e.m.r. with the dot moved over the next symbol."""
        return EMR(self.head, self.alpha + self.beta[:1], self.beta[1:], self.follow)

    def rule(self) -> Rule:
        return Rule(self.head, self.alpha + self.beta)


@dataclass
class Successors:
    """The successors of an e.m.r. a → β • c δ: L in the closure: c → • γ: follow for every rule c → γ.

    new[i] tells whether result[i] is new, i.e. neither an element of the set K_n nor found before in the
    same iteration.
    """
    emr:    EMR
    follow: frozenset[str]
    result: list[EMR]
    new:    list[bool]


@dataclass
class Iteration:
    """One iteration K_(n+1) = K_n ∪ added of the closure.  rows lists the successors of those e.m.r.s that
    K_n has added and that have a variable after the dot.
    """
    rows:  list[Successors]
    added: list[EMR]


@dataclass
class State:
    """A state of the LR parser together with the computation of its closure.

    The iterations end with the first iteration that adds nothing.  closure is the last set K_n, in the
    order in which its e.m.r.s have been found, and emrs are its e.m.r.s after combining those with the
    same core.  source is the pair (j, x) such that the state was found as goto(s_j, x), or None for s_0.
    """
    number:     int
    source:     tuple[int, str] | None
    kernel:     tuple[EMR, ...]
    iterations: list[Iteration]
    closure:    list[EMR]
    emrs:       tuple[EMR, ...]

    @property
    def combined(self) -> bool:
        """Whether combining e.m.r.s with the same core has changed anything."""
        return len(self.emrs) < len(self.closure)

    def symbols(self) -> list[str]:
        """The symbols after the dot, in the order in which they occur."""
        return list(dict.fromkeys(e.beta[0] for e in self.emrs if not e.complete))


@dataclass
class Goto:
    """The computation of goto(s_source, symbol) = s_target.  new tells whether s_target was found by it."""
    number: int
    source: int
    symbol: str
    target: int
    new:    bool
    kernel: tuple[EMR, ...]


@dataclass
class Check:
    """One test for a conflict in a state.

    kind is 'shift-reduce', 'reduce-reduce', 'accept-reduce', or 'accept-shift'.  For 'shift-reduce', left
    is the set of tokens after the dot and right the follow tokens of the complete e.m.r. second; for
    'reduce-reduce', left and right are the follow tokens of the complete e.m.r.s first and second; for
    'accept-reduce', the end marker $ is compared with the follow tokens of second; for 'accept-shift', $
    is compared with the tokens after the dot.  tokens are the tokens of the conflict, if any.
    """
    kind:   str
    first:  EMR | None
    second: EMR | None
    left:   frozenset[str]
    right:  frozenset[str]
    tokens: frozenset[str]


@dataclass
class Examination:
    """The examination of a state for conflicts: its relevant e.m.r.s and the checks."""
    state:    int
    relevant: tuple[EMR, ...]
    checks:   list[Check]

    @property
    def conflicts(self) -> list[Check]:
        return [c for c in self.checks if c.tokens]


@dataclass
class Event:
    """A step of the computation of the states: a goto, or the computation of the closure of a new state."""
    goto:  Goto | None
    state: State | None


@dataclass
class Automaton:
    """All states of the LR parser, the computation that found them, and the examination for conflicts."""
    grammar:      Grammar
    sets:         FirstSets
    states:       list[State]           = field(default_factory=list)
    gotos:        list[Goto]            = field(default_factory=list)
    events:       list[Event]           = field(default_factory=list)
    examinations: list[Examination]     = field(default_factory=list)


def successors(sets: FirstSets, emr: EMR) -> Successors | None:
    """The successors of emr in the closure, or None if no variable follows the dot."""
    c = emr.next_symbol
    if c is None or not sets.grammar.is_variable(c):
        return None
    follow = sets.follow_tokens(emr.beta[1:], emr.follow)
    result = [EMR(c, (), rule.body, follow) for rule in sets.grammar.rules_of(c)]
    return Successors(emr, follow, result, [])


def closure(sets: FirstSets, kernel: tuple[EMR, ...]) -> tuple[list[Iteration], list[EMR]]:
    """The iterations of the fixpoint iteration that computes the closure of kernel, and the closure."""
    closure_set = list(kernel)
    seen = set(closure_set)
    last = list(kernel)
    iterations: list[Iteration] = []
    while True:
        rows: list[Successors] = []
        added: list[EMR] = []
        for emr in last:
            row = successors(sets, emr)
            if row is None:
                continue
            for e in row.result:
                row.new.append(e not in seen)
                if e not in seen:
                    seen.add(e)
                    added.append(e)
            rows.append(row)
        iterations.append(Iteration(rows, added))
        if not added:
            return iterations, closure_set
        closure_set += added
        last = added


def combine(emrs: list[EMR]) -> tuple[EMR, ...]:
    """Combine the e.m.r.s with the same core.  The combined e.m.r. takes the place of the first one."""
    follow: dict[Core, frozenset[str]] = {}
    for e in emrs:
        follow[e.core] = follow.get(e.core, frozenset()) | e.follow
    return tuple(EMR(head, alpha, beta, L) for (head, alpha, beta), L in follow.items())


def new_state(sets: FirstSets, number: int, source: tuple[int, str] | None, kernel: tuple[EMR, ...]) -> State:
    iterations, closure_set = closure(sets, kernel)
    return State(number, source, kernel, iterations, closure_set, combine(closure_set))


def compute(grammar: Grammar, sets: FirstSets, max_states: int | None = None) -> Automaton | None:
    """Compute the states of the LR parser and examine them for conflicts.

    If max_states is given and the parser has more states, None is returned.
    """
    automaton = Automaton(grammar, sets)
    start = new_state(sets, 0, None, (EMR(START, (), (grammar.variables[0],), frozenset({END})),))
    automaton.states.append(start)
    automaton.events.append(Event(None, start))
    kernels = {frozenset(start.kernel): 0}
    for state in automaton.states:          # the list grows while the loop runs over it
        for x in state.symbols():
            kernel = tuple(e.moved() for e in state.emrs if e.next_symbol == x)
            target = kernels.get(frozenset(kernel))
            goto = Goto(len(automaton.gotos), state.number, x, len(automaton.states) if target is None else target,
                        target is None, kernel)
            automaton.gotos.append(goto)
            if target is None:
                if max_states is not None and len(automaton.states) >= max_states:
                    return None
                found = new_state(sets, goto.target, (state.number, x), kernel)
                kernels[frozenset(kernel)] = found.number
                automaton.states.append(found)
                automaton.events.append(Event(goto, found))
            else:
                automaton.events.append(Event(goto, None))
    automaton.examinations = [e for s in automaton.states if (e := examine(grammar, s)) is not None]
    return automaton


def examine(grammar: Grammar, state: State) -> Examination | None:
    """Examine state for conflicts.  Only states with at least two e.m.r.s are examined that contain a
    complete e.m.r. and another e.m.r. that is complete or has a token after the dot.  Otherwise, None is
    returned.
    """
    complete = [e for e in state.emrs if e.complete]
    shifting = [e for e in state.emrs if e.next_symbol is not None and not grammar.is_variable(e.next_symbol)]
    if len(state.emrs) < 2 or not complete or (len(complete) < 2 and not shifting):
        return None
    shift_tokens = frozenset(e.beta[0] for e in shifting)
    relevant = tuple(e for e in state.emrs if e.complete or e in shifting)
    end = frozenset({END})
    checks: list[Check] = []
    for i, e in enumerate(complete):
        if e.head == START:
            if shift_tokens:
                checks.append(Check('accept-shift', e, None, end, shift_tokens, frozenset()))
            for other in complete[i + 1:]:
                checks.append(Check('accept-reduce', e, other, end, other.follow, end & other.follow))
            continue
        if shift_tokens:
            checks.append(Check('shift-reduce', None, e, shift_tokens, e.follow, shift_tokens & e.follow))
        for other in complete[i + 1:]:
            if other.head == START:
                checks.append(Check('accept-reduce', other, e, end, e.follow, end & e.follow))
            else:
                checks.append(Check('reduce-reduce', e, other, e.follow, other.follow, e.follow & other.follow))
    return Examination(state.number, relevant, checks)
