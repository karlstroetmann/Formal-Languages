"""Regular expressions as immutable trees.

Sums and products are n-ary: a sum never has a sum as a summand and a product never has a product as a
factor.  The laws of associativity are thus built into the representation, while the order of the summands
and factors is kept, so that the expressions are displayed in the order in which they arise.

Besides the regular expressions themselves, a tree may contain the symbols r^(k)(p, q).  They only occur in
the formulas that define these regular expressions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache


@dataclass(frozen=True)
class Empty:
    """The regular expression ∅ that describes the empty language."""


@dataclass(frozen=True)
class Epsilon:
    """The regular expression ε that describes the language {ε}."""


@dataclass(frozen=True)
class Char:
    """A regular expression consisting of a single character."""
    c: str


@dataclass(frozen=True)
class Star:
    """The Kleene closure arg*."""
    arg: RegExp


@dataclass(frozen=True)
class Sum:
    """The sum args[0] + ... + args[-1].  There are at least two summands and none of them is a sum."""
    args: tuple[RegExp, ...]


@dataclass(frozen=True)
class Prod:
    """The product args[0] ⋅ ... ⋅ args[-1].  There are at least two factors and none of them is a product."""
    args: tuple[RegExp, ...]


@dataclass(frozen=True)
class Ref:
    """The symbol r^(k)(p, q)."""
    k: int
    p: int
    q: int


type RegExp = Empty | Epsilon | Char | Star | Sum | Prod | Ref

type Path = tuple[int, ...]
"""The position of a subexpression: the indices of the arguments that lead from the root to it."""

EMPTY = Empty()
EPS   = Epsilon()


def mk_sum(args: Sequence[RegExp]) -> RegExp:
    """Build the sum of args, splicing in the summands of the arguments that are sums themselves.

    The empty sum is ∅ and a sum with a single summand is this summand.  Apart from associativity, no
    law is applied: summands ∅ and duplicates are kept, since removing them is a step of its own.
    """
    flat = [s for a in args for s in (a.args if isinstance(a, Sum) else (a,))]
    if len(flat) == 0:
        return EMPTY
    if len(flat) == 1:
        return flat[0]
    return Sum(tuple(flat))


def mk_prod(args: Sequence[RegExp]) -> RegExp:
    """Build the product of args, splicing in the factors of the arguments that are products themselves.

    The empty product is ε and a product with a single factor is this factor.  Apart from
    associativity, no law is applied.
    """
    flat = [f for a in args for f in (a.args if isinstance(a, Prod) else (a,))]
    if len(flat) == 0:
        return EPS
    if len(flat) == 1:
        return flat[0]
    return Prod(tuple(flat))


def factors(r: RegExp) -> tuple[RegExp, ...]:
    """The factors of r.  If r is not a product, r is its only factor."""
    return r.args if isinstance(r, Prod) else (r,)


def size(r: RegExp) -> int:
    """The number of nodes of the syntax tree of r, where a sum or product of n arguments has n - 1 operators."""
    match r:
        case Star(arg):
            return 1 + size(arg)
        case Sum(args) | Prod(args):
            return sum(size(a) for a in args) + len(args) - 1
        case _:
            return 1


@cache
def nullable(r: RegExp) -> bool:
    """Check whether ε ∈ L(r)."""
    match r:
        case Epsilon() | Star():
            return True
        case Sum(args):
            return any(nullable(a) for a in args)
        case Prod(args):
            return all(nullable(a) for a in args)
        case Empty() | Char():
            return False
        case Ref():
            raise TypeError(f'{r} is not a regular expression')


@cache
def included(r1: RegExp, r2: RegExp) -> bool:
    """Check whether the syntax of r1 and r2 shows that L(r1) ⊆ L(r2).

    If the result is True, the inclusion holds.  If it is False, the inclusion might still hold.  The
    function uses the following facts:
    1. L(r) ⊆ L(r) and L(∅) ⊆ L(r).
    2. L(ε) ⊆ L(r) iff r is nullable.
    3. L(s1 + ... + sn) ⊆ L(r) iff L(si) ⊆ L(r) for all i.
    4. If L(r) ⊆ L(si) for some i, then L(r) ⊆ L(s1 + ... + sn).
    5. If L(r) ⊆ L(s), then L(r) ⊆ L(s*).  If L(t) ⊆ L(s*), then L(t*) ⊆ L(s*).  If L(fi) ⊆ L(s*) for
       all i, then L(f1 ⋅ ... ⋅ fn) ⊆ L(s*).
    6. If the factors of r1 are contained in some of the factors of r2, in the same order, and the
       remaining factors of r2 are nullable, then L(r1) ⊆ L(r2).
    """
    if r1 == r2 or r1 == EMPTY:
        return True
    if r1 == EPS:
        return nullable(r2)
    if isinstance(r1, Sum):
        return all(included(s, r2) for s in r1.args)
    match r2:
        case Sum(args):
            return any(included(r1, s) for s in args)
        case Star(s):
            if included(r1, s):
                return True
            match r1:
                case Star(t):
                    return included(t, r2)
                case Prod(fs):
                    return all(included(f, r2) for f in fs)
                case _:
                    return False
        case Prod(fs2):
            return embeds(factors(r1), fs2)
        case _:
            return False


def embeds(fs1: tuple[RegExp, ...], fs2: tuple[RegExp, ...]) -> bool:
    """Check whether the factors fs1 are contained in some of the factors fs2, in the same order, while
    the remaining factors of fs2 are nullable.  Then L(f1 ⋅ ... ⋅ fm) ⊆ L(g1 ⋅ ... ⋅ gn).
    """
    m, n = len(fs1), len(fs2)
    # ok[i][j] is True if fs1[i:] embeds into fs2[j:].
    ok = [[False] * (n + 1) for _ in range(m + 1)]
    ok[m][n] = True
    for j in range(n - 1, -1, -1):
        ok[m][j] = nullable(fs2[j]) and ok[m][j + 1]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            ok[i][j] = ((included(fs1[i], fs2[j]) and ok[i + 1][j + 1])
                        or (nullable(fs2[j]) and ok[i][j + 1]))
    return ok[0][0]


# ---------------------------------------------------------------------------------------------------------
# LaTeX
# ---------------------------------------------------------------------------------------------------------

RED  = '#c62828'
"""The color of the parts of an expression that the next step replaces or removes."""
BLUE = '#1565c0'
"""The color of the parts of an expression that the last step created."""


def precedence(r: RegExp) -> int:
    """The precedence of the operator at the root of r.  Atoms bind strongest."""
    match r:
        case Sum():
            return 1
        case Prod():
            return 2
        case Star():
            return 3
        case Ref():
            return 4
        case _:
            return 5


def ref_latex(ref: Ref) -> str:
    """The LaTeX code of the symbol r^(k)(p, q)."""
    return rf'r^{{({ref.k})}}({ref.p}, {ref.q})'


def to_latex(r: RegExp, marks: Mapping[Path, str] | None = None) -> str:
    """The LaTeX code of r with as few parentheses as possible.

    marks maps the paths of subexpressions to the colors in which they are set.
    """
    return _latex(r, marks or {}, (), 0)


def _latex(r: RegExp, marks: Mapping[Path, str], path: Path, prec: int) -> str:
    """The LaTeX code of the subexpression r at the position path.  It is put in parentheses if its
    precedence is lower than prec.
    """
    match r:
        case Empty():
            body = r'\emptyset'
        case Epsilon():
            body = r'\varepsilon'
        case Char(c):
            body = rf'\mathtt{{{c}}}'
        case Ref():
            body = ref_latex(r)
        case Star(arg):
            body = _latex(arg, marks, path + (0,), 5) + '^{*}'
        case Sum(args):
            body = ' + '.join(_latex(a, marks, path + (i,), 1) for i, a in enumerate(args))
        case Prod(args):
            body = r' \cdot '.join(_latex(a, marks, path + (i,), 2) for i, a in enumerate(args))
    if precedence(r) < prec:
        body = rf'\bigl({body}\bigr)' if isinstance(r, Ref) else f'({body})'
    color = marks.get(path)
    if color is not None:
        body = rf'\textcolor{{{color}}}{{{body}}}'
    return body
