"""Regular expressions: their representation, a parser, their notations, and random regular expressions.

A regular expression is represented as in the notebook 03-Regexp-2-NFA: the number 0 is ∅, the string '𝜀'
is ε, a string of length 1 is a character, (r1, '⋅', r2) is the concatenation, (r1, '+', r2) the union, and
(r, '*') the Kleene closure.  The parser reads the syntax of the notebook RegExp-Parser:

    regExp  → product ('+' product)*
    product → factor factor*
    factor  → atom '*'*
    atom    → '(' regExp ')' | LETTER | DIGIT | '𝜀' | '∅'

Unlike that parser, it also accepts 'ε' for '𝜀' and '⋅' or '·' between two factors, and it reports every
character that it does not know.  Both binary operators associate to the left.

A subexpression is identified by its path: the indices of the components of the tuples that lead from the
regular expression to the subexpression.  The path of the regular expression itself is ().
"""

from __future__ import annotations

import random
import string
from typing import Literal

type BinaryOp = Literal['⋅', '+']
type UnaryOp  = Literal['*']
type RegExp   = int | str | tuple[RegExp, UnaryOp] | tuple[RegExp, BinaryOp, RegExp]
type Path     = tuple[int, ...]

EPS   = '𝜀'
EMPTY = '∅'
CHARACTERS = string.ascii_letters + string.digits
EPSILONS = (EPS, 'ε')
DOTS = ('⋅', '·')
MAX_LENGTH = 200
"""The maximal length of a regular expression that has been edited."""

BLUE   = '#1565c0'
YELLOW = '#fff3c4'


class RegExpError(ValueError):
    """An error in a regular expression.  start and end are the positions of the characters to select."""

    def __init__(self, message: str, start: int, end: int) -> None:
        super().__init__(message)
        self.start = start
        self.end = end


def tokenize(text: str) -> list[tuple[str, int]]:
    """The tokens of text with their positions.  Spaces are skipped, the alternative spellings of ε and of the
    operator of concatenation are replaced by '𝜀' and '⋅'.
    """
    tokens: list[tuple[str, int]] = []
    for i, c in enumerate(text):
        if c.isspace():
            continue
        if c in CHARACTERS or c in '()+*' or c == EMPTY:
            tokens.append((c, i))
        elif c in EPSILONS:
            tokens.append((EPS, i))
        elif c in DOTS:
            tokens.append(('⋅', i))
        else:
            raise RegExpError(f'the character "{c}" cannot occur in a regular expression: only letters, '
                              f'digits, "+", "*", "(", ")", "𝜀", and "∅" can', i, i + 1)
    return tokens


class Parser:
    """A recursive descent parser for the grammar given above."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.tokens = tokenize(text)
        self.index = 0

    def peek(self) -> str:
        """The next token, or '' at the end."""
        return self.tokens[self.index][0] if self.index < len(self.tokens) else ''

    def position(self) -> int:
        return self.tokens[self.index][1]

    def parse(self) -> RegExp:
        if not self.tokens:
            raise RegExpError('the regular expression is empty', 0, len(self.text))
        result = self.reg_exp()
        if self.index < len(self.tokens):
            # The parser stops only at a parenthesis that has not been opened.
            i = self.position()
            raise RegExpError('this ")" has no matching "("', i, i + 1)
        return result

    def reg_exp(self) -> RegExp:
        result = self.product()
        while self.peek() == '+':
            self.index += 1
            result = (result, '+', self.product())
        return result

    def product(self) -> RegExp:
        result = self.factor()
        while True:
            token = self.peek()
            if token == '⋅':
                self.index += 1
            elif token in ')+*':      # also at the end, where token is ''
                return result
            result = (result, '⋅', self.factor())

    def factor(self) -> RegExp:
        result = self.atom()
        while self.peek() == '*':
            self.index += 1
            result = (result, '*')
        return result

    def atom(self) -> RegExp:
        token = self.peek()
        if token == '':
            _, i = self.tokens[-1]
            raise RegExpError(f'the regular expression ends too early: an expression is missing after "{self.text[i]}"',
                              len(self.text), len(self.text))
        i = self.position()
        if token in ')+*⋅':
            raise RegExpError(f'an expression is missing in front of "{self.text[i]}"', i, i + 1)
        self.index += 1
        if token == '(':
            result = self.reg_exp()
            if self.peek() != ')':
                raise RegExpError('this "(" has no matching ")"', i, i + 1)
            self.index += 1
            return result
        if token == EMPTY:
            return 0
        return token


def parse(text: str) -> RegExp:
    if len(text) > MAX_LENGTH:
        raise RegExpError(f'the regular expression is too long: it may have at most {MAX_LENGTH} characters',
                          MAX_LENGTH, len(text))
    return Parser(text).parse()


PLUS, DOT, STAR, ATOM = 1, 2, 3, 4
"""The precedences of the operators and of the atoms."""


def to_text(r: RegExp, context: int = 0) -> str:
    """r in the syntax of the parser, with as few parentheses as possible.  context is the precedence that
    the surrounding expression requires.
    """
    match r:
        case int():
            return EMPTY
        case str():
            return r
        case (r1, '*'):
            text, precedence = to_text(r1, STAR) + '*', STAR     # a** is (a*)*
        case (r1, '+', r2):
            text, precedence = f'{to_text(r1, PLUS)} + {to_text(r2, PLUS + 1)}', PLUS
        case (r1, _, r2):
            text, precedence = to_text(r1, DOT) + to_text(r2, DOT + 1), DOT
    return f'({text})' if precedence < context else text


def char_latex(c: str) -> str:
    return r'\varepsilon' if c == EPS else rf'\mathtt{{{c}}}'


def to_latex(r: RegExp, marks: dict[Path, str] | None = None, path: Path = (), context: int = 0) -> str:
    """r as a LaTeX formula in the notation of the lecture notes.  marks maps the paths of subexpressions to
    'blue', which colors them blue, or to 'yellow', which gives them a yellow background.
    """
    marks = marks or {}
    match r:
        case int():
            tex, precedence = r'\emptyset', ATOM
        case str():
            tex, precedence = char_latex(r), ATOM
        case (r1, '*'):
            tex, precedence = to_latex(r1, marks, path + (0,), ATOM) + '^{*}', STAR
        case (r1, '+', r2):
            tex = f'{to_latex(r1, marks, path + (0,), PLUS)} + {to_latex(r2, marks, path + (2,), PLUS + 1)}'
            precedence = PLUS
        case (r1, _, r2):
            tex = rf'{to_latex(r1, marks, path + (0,), DOT)} \cdot {to_latex(r2, marks, path + (2,), DOT + 1)}'
            precedence = DOT
    if precedence < context:
        tex = rf'\left({tex}\right)'
    match marks.get(path):
        case 'blue':
            return rf'\textcolor{{{BLUE}}}{{{tex}}}'
        case 'yellow':
            return rf'\colorbox{{{YELLOW}}}{{${tex}$}}'
        case _:
            return tex


def characters(r: RegExp) -> list[str]:
    """The characters that occur in r, sorted."""
    match r:
        case int():
            return []
        case str():
            return [] if r == EPS else [r]
        case (r1, '*'):
            return characters(r1)
        case (r1, _, r2):
            return sorted(set(characters(r1)) | set(characters(r2)))


def count_states(r: RegExp) -> int:
    """The number of states of A(r): every atom, union, and Kleene closure adds two states."""
    match r:
        case int() | str():
            return 2
        case (r1, '*'):
            return count_states(r1) + 2
        case (r1, '+', r2):
            return count_states(r1) + count_states(r2) + 2
        case (r1, _, r2):
            return count_states(r1) + count_states(r2)


def sigma_latex(r: RegExp) -> str:
    return r'\Sigma = \{' + ', '.join(char_latex(c) for c in characters(r)) + r'\}'


# Random regular expressions

def random_tree(n: int, rng: random.Random) -> RegExp:
    """A random regular expression with n characters, which are 'a' and 'b', and without Kleene closures.
    Sometimes, a union with ε occurs.
    """
    if rng.random() < 0.04:
        return (random_core(n, rng), '+', EPS)
    return random_core(n, rng)


def random_core(n: int, rng: random.Random) -> RegExp:
    if n == 1:
        return rng.choice('ab')
    k = rng.randint(1, n - 1)
    left, right = random_tree(k, rng), random_tree(n - k, rng)
    if rng.random() < 0.55:
        return (left, '⋅', right)
    return (left, '+', right)


def paths(r: RegExp, path: Path = ()) -> list[Path]:
    """The paths of all subexpressions of r that are not ε."""
    match r:
        case (r1, '*'):
            return [path] + paths(r1, path + (0,))
        case (r1, _, r2):
            return [path] + paths(r1, path + (0,)) + paths(r2, path + (2,))
        case _:
            return [] if r == EPS else [path]


def star_at(r: RegExp, starred: set[Path], path: Path = ()) -> RegExp:
    """r where the subexpressions with the given paths are replaced by their Kleene closures."""
    result: RegExp
    match r:
        case (r1, '*'):
            result = (star_at(r1, starred, path + (0,)), '*')
        case (r1, op, r2):
            result = (star_at(r1, starred, path + (0,)), op, star_at(r2, starred, path + (2,)))
        case _:
            result = r
    return (result, '*') if path in starred else result


def operands(r: RegExp, op: BinaryOp) -> list[RegExp]:
    """The operands of a chain of operators op, e.g. [r1, r2, r3] for r1 + (r2 + r3)."""
    match r:
        case (r1, o, r2) if o == op:
            return operands(r1, op) + operands(r2, op)
        case _:
            return [r]


def left_assoc(r: RegExp) -> RegExp:
    """r where every chain of the same binary operator associates to the left, as the parser reads it."""
    match r:
        case (r1, '*'):
            return (left_assoc(r1), '*')
        case (_, op, _):
            args = [left_assoc(arg) for arg in operands(r, op)]
            result = args[0]
            for arg in args[1:]:
                result = (result, op, arg)
            return result
        case _:
            return r


def has_trivial_union(r: RegExp) -> bool:
    """Tells whether r contains a union of two equal regular expressions."""
    match r:
        case (r1, '*'):
            return has_trivial_union(r1)
        case (r1, op, r2):
            return (op == '+' and r1 == r2) or has_trivial_union(r1) or has_trivial_union(r2)
        case _:
            return False


def random_regexp(n: int, stars: int, rng: random.Random) -> RegExp:
    """A random regular expression with n characters and the given number of Kleene closures."""
    for _ in range(1000):
        r = random_tree(n, rng)
        candidates = paths(r)
        if len(candidates) < stars:
            continue
        r = left_assoc(star_at(r, set(rng.sample(candidates, stars))))
        if has_trivial_union(r) or (n >= 2 and characters(r) != ['a', 'b']):
            continue
        return r
    raise ValueError('no suitable regular expression was found: try other numbers')
