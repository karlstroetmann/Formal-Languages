"""The step-by-step computation of a regular expression r(F) for a DFA F with Arden's lemma.

For every state p of F, the unknown X_p stands for the language of the strings that take F from p into an
accepting state, so that r(F) describes the language of X_(q_0), where q_0 is the start state.  A string
belongs to this language iff it is empty and p is accepting, or it has the form c t, where δ(p, c) is defined
and t belongs to the language of X_δ(p, c).  This yields one equation for every state:

    X_p = c_1 ⋅ X_δ(p, c_1) + ... + c_k ⋅ X_δ(p, c_k) + E_p,

where c_1, ..., c_k are the characters for which δ(p, c) is defined, E_p = ε if p is accepting, and the
summand E_p is missing otherwise.  The computation consists of a list of steps:
1. For every state p, a line shows the definition of the equation of X_p, and the next steps fill it in and
   collect the terms of every unknown.
2. The unknowns other than X_(q_0) are eliminated one at a time.  The next unknown X_p is one with the least
   cost n_in ⋅ n_out, where X_p occurs in n_in other equations and the equation of X_p contains n_out
   unknowns other than X_p.  If X_p occurs on the right-hand side of its own equation X_p = r ⋅ X_p + s,
   Arden's lemma turns it into X_p = r* ⋅ s, which is multiplied out.  Then X_p is substituted in every
   other equation that contains it, the result is multiplied out, and the terms are collected.
3. Arden's lemma solves the equation of X_(q_0), which then contains no unknowns, and its solution is r(F).
After every step that changes the structure of an equation, the coefficients and the constant are simplified
one law at a time, with the laws of the module simplify.

Every step is a dictionary that the browser can replay and undo.  It has the format of the steps of
DFA2RegExp, i.e. a step of kind "line" adds a line with the number "line", the left-hand side "lhs", and the
right-hand side "pending", while a step of kind "row" adds a row with the relation "rel", the expression
"plain", and the justification "rule" to this line.  While the step is the current one, the row shows
"marked", where the parts that the step created are blue, and the previous row shows "prev_marked", where the
parts that the step replaced are red.  If the row finishes the computation of r(F), the right-hand side of
line 0 becomes "done".  In addition:
- Every step has the key "what", which tells what the step does, and the key "system", the LaTeX code of the
  system of equations after the step.
- A step of kind "line" has a justification "rule" for its first row, which may be empty.
- The last step of a line, which is a row or, if the line has no rows, the step that adds the line, has the
  key "last", so that the buttons Next and Previous stop there.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .dfa import DFA
from .regexp import (BLUE, EMPTY, EPS, RED, Char, Path, Prod, RegExp, Star, Sum, Var, factors, mk_prod, mk_sum,
                     to_latex)
from .simplify import LAW_F, LAW_G, step

type Step = dict[str, object]

EQ      = '='
DOTEQ   = r'\doteq'
UNKNOWN = r'\mathord{?}'
PENDING = ' = ' + UNKNOWN

ARDEN = r"\text{Arden's lemma:}\;\; X = r \cdot X + s \;\Rightarrow\; X = r^* \cdot s"
LAW_H = r'\text{(h)}\;\; r_1 \cdot (r_2 + r_3) \doteq r_1 \cdot r_2 + r_1 \cdot r_3'
"""Law (h) of the lecture notes, which multiplies out a product.  It is used to multiply out the solution of
Arden's lemma and the result of a substitution."""


@dataclass(frozen=True)
class Linear:
    """The right-hand side c_1 ⋅ X_(t_1) + ... + c_k ⋅ X_(t_k) + e of an equation.

    terms are the pairs (c_i, t_i) of the coefficients and the states of the unknowns, and const is the
    constant e, or None if there is none.  No coefficient describes a language that contains the empty
    string, so no coefficient is ε.  This invariant of the method guarantees that Arden's lemma can be
    applied.
    """
    terms: tuple[tuple[RegExp, int], ...]
    const: RegExp | None

    def unknowns(self) -> list[int]:
        return [t for _, t in self.terms]


def tree(f: Linear) -> RegExp:
    """The regular expression that shows f.  An equation without terms and constant has the solution ∅."""
    summands = [mk_prod([c, Var(t)]) for c, t in f.terms]
    if f.const is not None:
        summands.append(f.const)
    return mk_sum(summands)


# The functions below compute the paths of the parts of f in tree(f): the terms of f come first, then the
# constant, whose summands are summands of the whole sum if the constant is a sum.  A coefficient that is a
# product shares the product of its term, i.e. its factors are followed by the unknown.

def _count(f: Linear) -> int:
    """The number of summands of tree(f)."""
    n = len(f.terms)
    if f.const is not None:
        n += len(f.const.args) if isinstance(f.const, Sum) else 1
    return n


def _top(f: Linear, i: int) -> Path:
    """The path of the summand i of tree(f)."""
    return () if _count(f) == 1 else (i,)


def term_path(f: Linear, i: int) -> Path:
    """The path of the term i of f in tree(f)."""
    return _top(f, i)


def coef_paths(f: Linear, i: int, path: Path) -> list[Path]:
    """The paths in tree(f) of the part at the given path of the coefficient of term i."""
    c = f.terms[i][0]
    base = _top(f, i)
    if isinstance(c, Prod):
        return [base + (j,) for j in range(len(c.args))] if path == () else [base + path]
    return [base + (0,) + path]


def var_path(f: Linear, i: int) -> Path:
    """The path in tree(f) of the unknown of term i."""
    return _top(f, i) + (len(factors(f.terms[i][0])),)


def const_paths(f: Linear, path: Path) -> list[Path]:
    """The paths in tree(f) of the part at the given path of the constant of f."""
    n = len(f.terms)
    if isinstance(f.const, Sum):
        if path == ():
            return [_top(f, n + j) for j in range(len(f.const.args))]
        return [_top(f, n + path[0]) + path[1:]]
    return [_top(f, n) + path]


def unknown(p: int) -> str:
    """The LaTeX code of the unknown X_p."""
    return f'X_{{{p}}}'


SUBSCRIPTS = str.maketrans('-0123456789', '₋₀₁₂₃₄₅₆₇₈₉')


def name(p: int) -> str:
    """The unknown X_p as plain text, for the status line."""
    return 'X' + str(p).translate(SUBSCRIPTS)


def definition(dfa: DFA, p: int) -> str:
    """The LaTeX code of the definition of the right-hand side of the equation of X_p.  The sum sign has
    display size, so that it is not mistaken for the alphabet Σ.
    """
    terms = (rf'{{\displaystyle\sum}} \bigl\{{ c \cdot X_{{\delta({p}, c)}} \bigm| c \in \Sigma,\; '
             rf'\delta({p}, c) \neq \Omega \bigr\}}')
    return terms + r' + \varepsilon' if p in dfa.accepting else terms


def transitions(dfa: DFA, p: int) -> list[str]:
    """The justification of the equation of X_p: the transitions of p and whether p is accepting."""
    rules = []
    items = [rf'\delta({p}, \mathtt{{{c}}}) = {dfa.delta[(p, c)]}' for c in dfa.sigma if (p, c) in dfa.delta]
    if items:
        rules.append(r',\; '.join(items))
    else:
        rules.append(rf'\delta({p}, c) = \Omega \;\text{{ for all }}\; c \in \Sigma')
    if p in dfa.accepting:
        rules.append(rf'{p} \in A')
    return rules


class Derivation:
    """Collects the steps of the computation of r(F) for the DFA dfa."""

    def __init__(self, dfa: DFA) -> None:
        self.dfa = dfa
        self.steps: list[Step] = []
        self.lines = 0
        self.shown: dict[int, RegExp] = {}
        """The expression of the last row of every line, whose parts the next row marks in red."""
        self.system: dict[int, str] = {}
        """The LaTeX code of the right-hand side of every equation of the current system."""
        self.law_used = False
        """Whether a law has been used, so that r(F) is not equal to the result by definition alone."""
        self.result: RegExp = EMPTY
        """The regular expression r(F), once derive has computed it."""

    def system_latex(self) -> str:
        rows = [rf'{unknown(p)} & = & {self.system[p]}' for p in self.dfa.states if p in self.system]
        return r'\begin{array}{lcl}' + r' \\[0.15em] '.join(rows) + r'\end{array}' if rows else ''

    def add_line(self, p: int, rhs: str, what: str, rule: list[str], shown: RegExp | None) -> int:
        """Add a line with the left-hand side X_p and the right-hand side rhs.  Return its number."""
        self.lines += 1
        self.steps.append({'kind': 'line', 'line': self.lines, 'lhs': unknown(p), 'pending': rhs, 'rule': rule,
                           'what': what, 'system': self.system_latex()})
        if shown is not None:
            self.shown[self.lines] = shown
        return self.lines

    def add_row(self, line: int, rel: str, r: RegExp, rule: list[str], what: str, p: int | None,
                new_marks: Sequence[Path] = (), old_marks: Sequence[Path] = ()) -> None:
        """Add a row with the relation rel and the expression r to the line.  It is the new right-hand side of
        the equation of X_p, unless p is None.  The parts of r at new_marks are created by the step, while the
        parts of the previous row at old_marks are replaced or removed.
        """
        previous = self.shown.get(line)
        if p is not None:
            self.system[p] = to_latex(r)
        self.steps.append({
            'kind': 'row', 'line': line, 'rel': rel, 'plain': to_latex(r),
            'marked': to_latex(r, {q: BLUE for q in new_marks}) if new_marks else None,
            'prev_marked': (to_latex(previous, {q: RED for q in old_marks})
                            if old_marks and previous is not None else None),
            'rule': rule, 'what': what, 'system': self.system_latex()})
        self.shown[line] = r
        if rel == DOTEQ:
            self.law_used = True

    def finish(self, line: int) -> None:
        """Mark the last step of the line: its last row or, if it has no rows, the step that adds it."""
        assert self.steps[-1]['line'] == line
        self.steps[-1]['last'] = True

    # -----------------------------------------------------------------------------------------------------
    # Normalizing an equation
    # -----------------------------------------------------------------------------------------------------

    def normalize(self, line: int, p: int, f: Linear) -> Linear:
        """Collect the terms of every unknown in the equation of X_p and simplify the coefficients and the
        constant, one law per step.
        """
        while True:
            ts = f.unknowns()
            twin = next((t for t in ts if ts.count(t) > 1), None)
            if twin is None:
                break
            indices = [i for i, t in enumerate(ts) if t == twin]
            coef = mk_sum([f.terms[i][0] for i in indices])
            terms = tuple((coef, twin) if i == indices[0] else term
                          for i, term in enumerate(f.terms) if i not in indices[1:])
            g = Linear(terms, f.const)
            self.add_row(line, DOTEQ, tree(g), [LAW_G], f'collect the terms of {name(twin)}', p,
                         [term_path(g, indices[0])], [term_path(f, i) for i in indices])
            f = g
        while True:
            for i, (c, t) in enumerate(f.terms):
                rw = step(c)
                if rw is not None:
                    g = Linear(f.terms[:i] + ((rw.result, t),) + f.terms[i + 1:], f.const)
                    self.add_row(line, DOTEQ, tree(g), [rw.rule], f'simplify the coefficient of {name(t)}', p,
                                 [q for path in rw.new_marks for q in coef_paths(g, i, path)],
                                 [q for path in rw.old_marks for q in coef_paths(f, i, path)])
                    f = g
                    break
            else:
                if f.const is None:
                    return f
                rw = step(f.const)
                if rw is not None:
                    g = Linear(f.terms, rw.result)
                    self.add_row(line, DOTEQ, tree(g), [rw.rule], 'simplify the constant', p,
                                 [q for path in rw.new_marks for q in const_paths(g, path)],
                                 [q for path in rw.old_marks for q in const_paths(f, path)])
                    f = g
                elif f.const == EMPTY and f.terms:
                    g = Linear(f.terms, None)
                    self.add_row(line, DOTEQ, tree(g), [LAW_F], 'remove the summand ∅', p, [], const_paths(f, ()))
                    f = g
                else:
                    return f

    # -----------------------------------------------------------------------------------------------------
    # Arden's lemma and substitution
    # -----------------------------------------------------------------------------------------------------

    def arden(self, line: int, p: int, f: Linear) -> Linear:
        """Apply Arden's lemma to the equation X_p = f, where X_p occurs in f, multiply the result out, and
        simplify it.
        """
        i = f.unknowns().index(p)
        r = f.terms[i][0]
        s = Linear(f.terms[:i] + f.terms[i + 1:], f.const)
        star = Star(r)
        solved = mk_prod([star, tree(s)])
        self.add_row(line, EQ, solved, [ARDEN, f'r = {to_latex(r)}'],
                     f"apply Arden's lemma to the equation of {name(p)}", p, [(0,)], [term_path(f, i)])
        if not s.terms:
            g = Linear((), solved)
        elif len(s.terms) == 1 and s.const is None:
            c, t = s.terms[0]
            g = Linear(((mk_prod([star, c]), t),), None)
            assert tree(g) == solved
        else:
            g = Linear(tuple((mk_prod([star, c]), t) for c, t in s.terms),
                       mk_prod([star, s.const]) if s.const is not None else None)
            new = [coef_paths(g, j, (0,))[0] for j in range(len(g.terms))]
            if g.const is not None:
                new += const_paths(g, (0,))
            self.add_row(line, DOTEQ, tree(g), [LAW_H], 'multiply out', p, new, [(0,)])
        return self.normalize(line, p, g)

    def substitute(self, line: int, q: int, f: Linear, p: int, v: Linear) -> Linear:
        """Substitute the right-hand side v of the equation of X_p for X_p in the equation X_q = f, multiply
        the result out, collect the terms, and simplify it.
        """
        i = f.unknowns().index(p)
        d = f.terms[i][0]
        kd = len(factors(d))
        rule = [f'{unknown(p)} = {to_latex(tree(v))}']
        what = f'substitute {name(p)} in the equation of {name(q)}'
        rest = f.terms[:i] + f.terms[i + 1:]
        if not v.terms:
            # d ⋅ X_p becomes the constant d ⋅ e, which is added to the constant of f.
            extra = mk_prod([d, v.const if v.const is not None else EMPTY])
            g = Linear(rest, extra if f.const is None else mk_sum([f.const, extra]))
            self.add_row(line, EQ, tree(g), rule, what, q, [_top(g, _count(g) - 1)], [var_path(f, i)])
        elif len(v.terms) == 1 and v.const is None:
            c, t = v.terms[0]
            g = Linear(f.terms[:i] + ((mk_prod([d, c]), t),) + f.terms[i + 1:], f.const)
            new = [coef_paths(g, i, (j,))[0] for j in range(kd, kd + len(factors(c)))] + [var_path(g, i)]
            self.add_row(line, EQ, tree(g), rule, what, q, new, [var_path(f, i)])
        else:
            # d ⋅ X_p becomes d ⋅ (v), which is multiplied out in the next step.
            summands = [mk_prod([d, tree(v)]) if j == i else mk_prod([c, Var(t)]) for j, (c, t) in enumerate(f.terms)]
            if f.const is not None:
                summands.append(f.const)
            top = _top(f, i)
            self.add_row(line, EQ, mk_sum(summands), rule, what, q, [top + (kd,)], [var_path(f, i)])
            const = f.const
            if v.const is not None:
                extra = mk_prod([d, v.const])
                const = extra if const is None else mk_sum([const, extra])
            g = Linear(f.terms[:i] + tuple((mk_prod([d, c]), t) for c, t in v.terms) + f.terms[i + 1:], const)
            new = [coef_paths(g, j, (m,))[0] for j in range(i, i + len(v.terms)) for m in range(kd)]
            if v.const is not None:
                new += [_top(g, _count(g) - 1) + (m,) for m in range(kd)]
            self.add_row(line, DOTEQ, tree(g), [LAW_H], 'multiply out', q, new, [top + (m,) for m in range(kd)])
        return self.normalize(line, q, g)

    # -----------------------------------------------------------------------------------------------------
    # The whole computation
    # -----------------------------------------------------------------------------------------------------

    def derive(self) -> tuple[Step, list[Step]]:
        dfa = self.dfa
        q0 = dfa.start
        first: Step = {'kind': 'line', 'line': 0, 'lhs': 'r(F)', 'pending': unknown(q0) + PENDING, 'rule': [],
                       'level': None}
        # Phase 1: the equations.
        equations: dict[int, Linear] = {}
        for p in dfa.states:
            line = self.add_line(p, definition(dfa, p), f'set up the equation of {name(p)}', [], None)
            f = Linear(tuple((Char(c), dfa.delta[(p, c)]) for c in dfa.sigma if (p, c) in dfa.delta),
                       EPS if p in dfa.accepting else None)
            self.add_row(line, EQ, tree(f), transitions(dfa, p), f'fill in the equation of {name(p)}', p)
            equations[p] = self.normalize(line, p, f)
            self.finish(line)
        # Phase 2: eliminate the unknowns other than X_(q_0).
        remaining = [p for p in dfa.states if p != q0]
        while remaining:
            sizes = {x: (sum(1 for y in equations if y != x and x in equations[y].unknowns()),
                         sum(1 for t in equations[x].unknowns() if t != x)) for x in remaining}
            p = min(remaining, key=lambda x: sizes[x][0] * sizes[x][1])
            rule = ([rf'\mathrm{{cost}}({unknown(x)}) = {a} \cdot {b} = {a * b}' for x, (a, b) in sizes.items()]
                    if len(remaining) > 1 else [])
            f = equations[p]
            users = [q for q in dfa.states if q != p and q in equations and p in equations[q].unknowns()]
            if not users:
                line = self.add_line(p, to_latex(tree(f)), f'drop the equation of {name(p)}',
                                     rule + [rf'{unknown(p)} \text{{ occurs in no other equation}}'], tree(f))
                del self.system[p]
                self.steps[-1]['system'] = self.system_latex()
                self.finish(line)
            else:
                solve = p in f.unknowns()
                extra = [] if solve else [rf'{unknown(p)} \text{{ does not occur on the right-hand side}}']
                line = self.add_line(p, to_latex(tree(f)), f'eliminate {name(p)}', rule + extra, tree(f))
                if solve:
                    f = equations[p] = self.arden(line, p, f)
                self.finish(line)
                for q in users:
                    g = equations[q]
                    line = self.add_line(q, to_latex(tree(g)), f'substitute {name(p)} in the equation of {name(q)}',
                                         [], tree(g))
                    equations[q] = self.substitute(line, q, g, p, f)
                    self.finish(line)
                del self.system[p]
                self.steps[-1]['system'] = self.system_latex()
            del equations[p]
            remaining.remove(p)
        # Phase 3: solve the equation of X_(q_0).
        f = equations[q0]
        solve = q0 in f.unknowns()
        extra = [] if solve else [rf'{unknown(q0)} \text{{ does not occur on the right-hand side}}']
        line = self.add_line(q0, to_latex(tree(f)), f'solve the equation of {name(q0)}', extra, tree(f))
        if solve:
            f = self.arden(line, q0, f)
        self.finish(line)
        assert not f.terms, f
        result = self.result = f.const if f.const is not None else EMPTY
        rel = DOTEQ if self.law_used else EQ
        self.steps.append({'kind': 'row', 'line': 0, 'rel': rel, 'plain': to_latex(result), 'marked': None,
                           'prev_marked': None,
                           'rule': [rf'\text{{the solution of the equation of }} {unknown(q0)}'],
                           'what': 'enter the solution into the line of r(F)', 'system': self.system_latex(),
                           'done': f'{unknown(q0)} {rel} {to_latex(result)}', 'last': True})
        return first, self.steps


def derive(dfa: DFA) -> tuple[Step, list[Step]]:
    """The line that defines r(F) and the steps that compute it."""
    return Derivation(dfa).derive()
