"""The step-by-step computation of a regular expression r(F) for a DFA F.

The states of F are q_0, ..., q_n, where q_0 is the start state, and r^(k)(p, q) describes the strings
that take F from p to q while only visiting the states q_0, ..., q_(k-1) in-between.  Then

    r(F) = r^(n+1)(q_0, t_1) + ... + r^(n+1)(q_0, t_m),

where t_1, ..., t_m are the accepting states, and

    r^(k+1)(p, q) = r^(k)(p, q) + r^(k)(p, q_k) ⋅ (r^(k)(q_k, q_k))* ⋅ r^(k)(q_k, q).

For random DFAs, the states are 0, ..., n, so that q_k = k.

The computation consists of a list of steps:
1. Starting with r(F), every step adds the definition of one of the regular expressions r^(k)(p, q) that
   are needed, until the needed regular expressions r^(0)(p, q) have been added.
2. Then the regular expressions are computed bottom-up, starting with k = 0.  For every regular expression
   r^(k)(p, q), the first step fills in its definition, and every further step applies one law to simplify
   it.  The last regular expression to be computed is r(F).

Every step is a dictionary that the browser can replay and undo.  It has the key "kind":
- A step of kind "line" adds the line with the number "line" that defines the regular expression "lhs".
  Until the regular expression is computed, the right-hand side of this line is "pending".
- A step of kind "row" adds a row to the computation of line "line".  The row consists of the relation
  "rel" (= or ≐), the expression "plain", and the justification "rule", which is a list of formulas.
  While the step is the current one, the row shows "marked", where the parts that the step created are
  blue, and the previous row shows "prev_marked", where the parts that the step replaced are red.  If the
  row finishes the computation, the right-hand side of the line becomes "done".
"""

from __future__ import annotations

from collections import deque

from .dfa import DFA
from .regexp import (BLUE, EPS, RED, Char, Path, Prod, Ref, RegExp, Star, Sum, mk_prod, mk_sum, ref_latex,
                     to_latex)
from .simplify import Rewrite, step

type Step = dict[str, object]

EQ      = '='
DOTEQ   = r'\doteq'
UNKNOWN = r'\mathord{?}'
PENDING = ' = ' + UNKNOWN


def needed(ref: Ref, states: tuple[int, ...]) -> list[Ref]:
    """The regular expressions that occur in the definition of ref, where ref.k > 0 and states are the
    states q_0, ..., q_n.
    """
    k = ref.k - 1
    qk = states[k]
    return [Ref(k, ref.p, ref.q), Ref(k, ref.p, qk), Ref(k, qk, qk), Ref(k, qk, ref.q)]


def definition(ref: Ref, states: tuple[int, ...]) -> RegExp:
    """The right-hand side of the definition
    r^(k+1)(p, q) = r^(k)(p, q) + r^(k)(p, q_k) ⋅ (r^(k)(q_k, q_k))* ⋅ r^(k)(q_k, q).
    """
    rpq, rpk, rkk, rkq = needed(ref, states)
    return Sum((rpq, Prod((rpk, Star(rkk), rkq))))


def substitute(r: RegExp, values: dict[Ref, RegExp]) -> RegExp:
    """Replace every symbol r^(k)(p, q) in r by its value."""
    match r:
        case Ref():
            return values[r]
        case Star(arg):
            return Star(substitute(arg, values))
        case Sum(args):
            return mk_sum([substitute(a, values) for a in args])
        case Prod(args):
            return mk_prod([substitute(a, values) for a in args])
        case _:
            return r


def base_definition(ref: Ref) -> str:
    """The LaTeX code of the definition of r^(0)(p, q): the sum of the characters that take F from p to q,
    followed by the summand ε if p = q.  The sum sign has display size, so that it is not mistaken for the
    alphabet Σ.
    """
    chars = rf'{{\displaystyle\sum}} \bigl\{{ c \in \Sigma \mid \delta({ref.p}, c) = {ref.q} \bigr\}}'
    return chars + r' + \varepsilon' if ref.p == ref.q else chars


def base_case(dfa: DFA, ref: Ref) -> RegExp:
    """The regular expression r^(0)(p, q)."""
    summands: list[RegExp] = [Char(c) for c in dfa.sigma if dfa.delta.get((ref.p, c)) == ref.q]
    if ref.p == ref.q:
        summands.append(EPS)
    return mk_sum(summands)


def marked(r: RegExp, paths: tuple[Path, ...], color: str) -> str:
    """The LaTeX code of r, where the subexpressions at the given paths are set in the given color."""
    return to_latex(r, {p: color for p in paths})


def computation(line: int, start: RegExp, rel: str, rule: list[str], head: str
                ) -> tuple[list[Step], RegExp, bool]:
    """The steps that fill in the regular expression start in line and then simplify it law by law.

    rel is the relation between the line and start, rule justifies it, and head is the part of the line
    that precedes the result once it is computed.  Return the steps, the result, and whether the result
    is equal to the regular expression of the line by definition, i.e. without using a law.
    """
    rewrites: list[Rewrite] = []
    r = start
    while (rw := step(r)) is not None:
        rewrites.append(rw)
        r = rw.result
    exact = rel == EQ and len(rewrites) == 0
    final = DOTEQ if not exact else EQ
    steps: list[Step] = [{'kind': 'row', 'line': line, 'rel': rel, 'plain': to_latex(start),
                          'marked': None, 'prev_marked': None, 'rule': rule}]
    previous = start
    for rw in rewrites:
        steps.append({'kind': 'row', 'line': line, 'rel': DOTEQ, 'plain': to_latex(rw.result),
                      'marked': marked(rw.result, rw.new_marks, BLUE) if rw.new_marks else None,
                      'prev_marked': marked(previous, rw.old_marks, RED), 'rule': [rw.rule]})
        previous = rw.result
    steps[-1]['done'] = f'{head} {final} {to_latex(r)}'
    return steps, r, exact


def derive(dfa: DFA) -> tuple[Step, list[Step]]:
    """The line that defines r(F) and the steps that compute it."""
    states = dfa.states
    tops = [Ref(dfa.n + 1, dfa.start, t) for t in sorted(dfa.accepting)]
    goal = mk_sum(tops)
    first: Step = {'kind': 'line', 'line': 0, 'lhs': 'r(F)', 'pending': to_latex(goal) + PENDING, 'level': None}
    # Phase 1: collect the needed regular expressions breadth-first, so that k decreases.
    order: list[Ref] = []
    seen = set(tops)
    queue = deque(tops)
    while queue:
        ref = queue.popleft()
        order.append(ref)
        if ref.k > 0:
            for r in needed(ref, states):
                if r not in seen:
                    seen.add(r)
                    queue.append(r)
    number = {ref: i + 1 for i, ref in enumerate(order)}
    steps: list[Step] = []
    for ref in order:
        pending = (to_latex(definition(ref, states)) if ref.k > 0 else base_definition(ref)) + PENDING
        steps.append({'kind': 'line', 'line': number[ref], 'lhs': ref_latex(ref), 'pending': pending,
                      'level': ref.k})
    # Phase 2: compute the regular expressions bottom-up, line by line within a level.
    values: dict[Ref, RegExp] = {}
    exact:  dict[Ref, bool]   = {}
    for ref in sorted(order, key=lambda r: r.k):
        if ref.k == 0:
            start = base_case(dfa, ref)
            rel, rules, head = EQ, [], base_definition(ref)
        else:
            start = substitute(definition(ref, states), values)
            rel, rules = substitution(needed(ref, states), values, exact)
            head = to_latex(definition(ref, states))
        more, values[ref], exact[ref] = computation(number[ref], start, rel, rules, head)
        steps += more
    rel, rules = substitution(tops, values, exact)
    more, _, _ = computation(0, substitute(goal, values), rel, rules, to_latex(goal))
    steps += more
    return first, steps


def substitution(refs: list[Ref], values: dict[Ref, RegExp], exact: dict[Ref, bool]) -> tuple[str, list[str]]:
    """The relation of a formula to the result of substituting the values of refs, and the list of these
    values as justification.  The relation is = only if all the values are equal to their regular
    expressions by definition.
    """
    distinct = list(dict.fromkeys(refs))
    rules = [f'{ref_latex(r)} {EQ if exact[r] else DOTEQ} {to_latex(values[r])}' for r in distinct]
    return (EQ if all(exact[r] for r in distinct) else DOTEQ), rules
