"""Simplifying regular expressions one law at a time.

The function step applies a single law to a regular expression r.  It searches r bottom-up and from left
to right for the first subexpression to which a law applies.  The laws are those of Section 2.3 of the
lecture notes, numbered as there, together with the law of absorption:
- In a sum, a summand r can be dropped if there is another summand s with L(r) ⊆ L(s).
- In a product, a factor s next to a factor r* can be dropped if ε ∈ L(s) ⊆ L(r*).
Law (m) is used in both directions, i.e. also as ε + r ⋅ r* ≐ r*.  The laws of distributivity (g) and (h)
are read from right to left: they factor out a common suffix or prefix of two summands.  The laws of
associativity (b) and (c) are built into the representation and the law of commutativity (a) is used
implicitly, since two summands need not be neighbours for a law to apply.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from .regexp import (EMPTY, EPS, Empty, Epsilon, Path, Prod, RegExp, Star, Sum, factors, included,
                     mk_prod, mk_sum, nullable, size)

LAW_D = r'\text{(d)}\;\; \emptyset \cdot r \doteq r \cdot \emptyset \doteq \emptyset'
LAW_E = r'\text{(e)}\;\; \varepsilon \cdot r \doteq r \cdot \varepsilon \doteq r'
LAW_F = r'\text{(f)}\;\; \emptyset + r \doteq r + \emptyset \doteq r'
LAW_G = r'\text{(g)}\;\; r_1 \cdot r_3 + r_2 \cdot r_3 \doteq (r_1 + r_2) \cdot r_3'
LAW_H = r'\text{(h)}\;\; r_1 \cdot r_2 + r_1 \cdot r_3 \doteq r_1 \cdot (r_2 + r_3)'
LAW_I = r'\text{(i)}\;\; r + r \doteq r'
LAW_J = r'\text{(j)}\;\; (r^*)^* \doteq r^*'
LAW_K = r'\text{(k)}\;\; \emptyset^* \doteq \varepsilon'
LAW_L = r'\text{(l)}\;\; \varepsilon^* \doteq \varepsilon'
LAW_M = r'\text{(m)}\;\; \varepsilon + r^* \cdot r \doteq r^*'
LAW_M_MIRRORED = r'\text{(m), mirrored:}\;\; \varepsilon + r \cdot r^* \doteq r^*'
LAW_N = r'\text{(n)}\;\; (\varepsilon + r)^* \doteq r^*'
ABSORB_SUM   = (r'\text{absorption:}\;\; r + s \doteq s'
                r'\;\text{ if }\; L(r) \subseteq L(s)')
ABSORB_LEFT  = (r'\text{absorption:}\;\; r^* \cdot s \doteq r^*'
                r'\;\text{ if }\; \varepsilon \in L(s) \subseteq L(r^*)')
ABSORB_RIGHT = (r'\text{absorption:}\;\; s \cdot r^* \doteq r^*'
                r'\;\text{ if }\; \varepsilon \in L(s) \subseteq L(r^*)')


@dataclass(frozen=True)
class Rewrite:
    """The result of applying one law to a regular expression.

    old_marks are the positions of the parts of the old expression that are replaced or removed, while
    new_marks are the positions of the parts of the new expression that replace them.  If parts are only
    removed, new_marks is empty.
    """
    result:    RegExp
    rule:      str
    old_marks: tuple[Path, ...]
    new_marks: tuple[Path, ...]


@cache
def step(r: RegExp) -> Rewrite | None:
    """Apply one law to the first subexpression of r, bottom-up and from left to right, to which a law
    applies.  Return None if no law applies anywhere in r.
    """
    match r:
        case Star(arg):
            rw = step(arg)
            if rw is not None:
                return _lift(r, 0, rw)
        case Sum(args) | Prod(args):
            for i, a in enumerate(args):
                rw = step(a)
                if rw is not None:
                    return _lift(r, i, rw)
        case _:
            pass
    match r:
        case Star(arg):
            return _rewrite_star(arg)
        case Prod(args):
            return _rewrite_prod(args)
        case Sum(args):
            return _rewrite_sum(args)
        case _:
            return None


@cache
def simplify(r: RegExp) -> RegExp:
    """Apply laws to r until no law applies any more."""
    while (rw := step(r)) is not None:
        r = rw.result
    return r


def _lift(parent: Star | Sum | Prod, i: int, rw: Rewrite) -> Rewrite:
    """Turn the rewrite rw of the argument i of parent into a rewrite of parent itself.

    If the new argument is a sum inside a sum or a product inside a product, its arguments are spliced
    into parent and the positions of the new parts are shifted accordingly.
    """
    old = tuple((i,) + p for p in rw.old_marks)
    child = rw.result
    if isinstance(parent, Star):
        return Rewrite(Star(child), rw.rule, old, tuple((0,) + p for p in rw.new_marks))
    args = parent.args
    new: list[Path] = []
    if type(child) is type(parent):
        assert isinstance(child, Sum | Prod)
        inner = child.args
        new_args = args[:i] + inner + args[i + 1:]
        for p in rw.new_marks:
            if p == ():
                new.extend((i + j,) for j in range(len(inner)))
            else:
                new.append((i + p[0],) + p[1:])
    else:
        new_args = args[:i] + (child,) + args[i + 1:]
        new = [(i,) + p for p in rw.new_marks]
    result = Sum(new_args) if isinstance(parent, Sum) else Prod(new_args)
    return Rewrite(result, rw.rule, old, tuple(new))


def _rewrite_star(arg: RegExp) -> Rewrite | None:
    """Apply a law to the root of arg*, whose argument arg can no longer be simplified."""
    match arg:
        case Empty():
            return Rewrite(EPS, LAW_K, ((),), ((),))
        case Epsilon():
            return Rewrite(EPS, LAW_L, ((),), ((),))
        case Star():
            return Rewrite(arg, LAW_J, ((),), ((),))
        case Sum(args) if EPS in args:
            rest = [a for a in args if a != EPS]
            eps  = tuple((0, i) for i, a in enumerate(args) if a == EPS)
            return Rewrite(Star(mk_sum(rest)), LAW_N, eps, ())
        case _:
            return None


def _rewrite_prod(fs: tuple[RegExp, ...]) -> Rewrite | None:
    """Apply a law to the root of the product of fs, whose factors can no longer be simplified."""
    if EMPTY in fs:
        return Rewrite(EMPTY, LAW_D, ((),), ((),))
    if EPS in fs:
        eps = tuple((i,) for i, f in enumerate(fs) if f == EPS)
        return Rewrite(mk_prod([f for f in fs if f != EPS]), LAW_E, eps, ())
    for i in range(len(fs) - 1):
        x, y = fs[i], fs[i + 1]
        if isinstance(x, Star) and nullable(y) and included(y, x):
            return Rewrite(mk_prod(fs[:i + 1] + fs[i + 2:]), ABSORB_LEFT, ((i + 1,),), ())
        if isinstance(y, Star) and nullable(x) and included(x, y):
            return Rewrite(mk_prod(fs[:i] + fs[i + 1:]), ABSORB_RIGHT, ((i,),), ())
    return None


def _rewrite_sum(ss: tuple[RegExp, ...]) -> Rewrite | None:
    """Apply a law to the root of the sum of ss, whose summands can no longer be simplified."""
    if EMPTY in ss:
        empties = tuple((i,) for i, s in enumerate(ss) if s == EMPTY)
        return Rewrite(mk_sum([s for s in ss if s != EMPTY]), LAW_F, empties, ())
    for i, s in enumerate(ss):
        if s in ss[:i]:
            twins = tuple((j,) for j in range(i, len(ss)) if ss[j] == s)
            rest  = [t for j, t in enumerate(ss) if (j,) not in twins]
            return Rewrite(mk_sum(rest), LAW_I, twins, ())
    if EPS in ss:
        rw = _plus_star(ss)
        if rw is not None:
            return rw
    rw = _absorb(ss)
    if rw is not None:
        return rw
    return _factor_out(ss)


def _plus_star(ss: tuple[RegExp, ...]) -> Rewrite | None:
    """Apply law (m) to a sum that contains ε: replace the summands ε and r* ⋅ r (or r ⋅ r*) by r*."""
    for i, s in enumerate(ss):
        fs = factors(s)
        if len(fs) < 2:
            continue
        first, last = fs[0], fs[-1]
        if isinstance(first, Star) and factors(first.arg) == fs[1:]:
            star, law = first, LAW_M
        elif isinstance(last, Star) and factors(last.arg) == fs[:-1]:
            star, law = last, LAW_M_MIRRORED
        else:
            continue
        old  = tuple((j,) for j, t in enumerate(ss) if t == EPS) + ((i,),)
        rest = [star if j == i else t for j, t in enumerate(ss) if t != EPS]
        index = rest.index(star)
        return Rewrite(mk_sum(rest), law, old, ((index,),) if len(rest) > 1 else ((),))
    return None


def _absorb(ss: tuple[RegExp, ...]) -> Rewrite | None:
    """Drop a summand x if there is another summand y with L(x) ⊆ L(y).

    If the two summands describe the same language, the bigger one is dropped.
    """
    for i, x in enumerate(ss):
        for j, y in enumerate(ss):
            if i == j or not included(x, y):
                continue
            if included(y, x) and (size(x), i) < (size(y), j):
                continue
            return Rewrite(mk_sum(ss[:i] + ss[i + 1:]), ABSORB_SUM, ((i,),), ())
    return None


def _common_prefix(fs1: tuple[RegExp, ...], fs2: tuple[RegExp, ...]) -> int:
    """The length of the longest common prefix of fs1 and fs2."""
    k = 0
    while k < len(fs1) and k < len(fs2) and fs1[k] == fs2[k]:
        k += 1
    return k


def _factor_out(ss: tuple[RegExp, ...]) -> Rewrite | None:
    """Factor out the longest common prefix or suffix of two summands, using the laws (h) and (g).

    Factoring out never makes the sum bigger.  It keeps the size only if one of the two summands consists
    of the common part alone, as in a + a ⋅ b* ≐ a ⋅ (ε + b*).  Then it is only done if the new inner sum
    can be simplified, as ε + b* can.  If several pairs of summands have a common part, the one is
    factored out whose result can be simplified to the smallest regular expression.
    """
    current = size(Sum(ss))
    best: tuple[int, Rewrite] | None = None
    for i in range(len(ss)):
        for j in range(i + 1, len(ss)):
            fi, fj = factors(ss[i]), factors(ss[j])
            candidates: list[tuple[RegExp, RegExp, str]] = []
            k = _common_prefix(fi, fj)
            if k > 0:
                inner = mk_sum([mk_prod(fi[k:]), mk_prod(fj[k:])])
                candidates.append((mk_prod(fi[:k] + (inner,)), inner, LAW_H))
            k = _common_prefix(fi[::-1], fj[::-1])
            if k > 0:
                inner = mk_sum([mk_prod(fi[:-k]), mk_prod(fj[:-k])])
                candidates.append((mk_prod((inner,) + fi[-k:]), inner, LAW_G))
            for summand, inner, law in candidates:
                rest = ss[:i] + (summand,) + ss[i + 1:j] + ss[j + 1:]
                result = mk_sum(rest)
                new_size = size(result)
                if new_size > current or (new_size == current and size(simplify(inner)) >= size(inner)):
                    continue
                final_size = size(simplify(result))
                if best is None or final_size < best[0]:
                    new_marks = ((i,),) if len(rest) > 1 else ((),)
                    best = (final_size, Rewrite(result, law, ((i,), (j,)), new_marks))
    return best[1] if best is not None else None
