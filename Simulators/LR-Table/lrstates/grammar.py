"""Context-free grammars: random generation, λ-generating variables, the sets First(a), and LaTeX.

The grammar symbols are named as in Larkita: the syntactic variables have lower case names, and a token is
either a literal, which is stored together with its double quotes, e.g. '"x"', or has an upper case name,
e.g. 'NUMBER'.  The start variable is the head of the first rule.  The grammar is augmented with the new
start variable ŝ, the rule ŝ → s, and the end marker $.

Random grammars have the variables s, a, b, c, and d, where s is the start variable, and the literals "x",
"y", and "z".  As in Chapter 10 of the lecture notes, literals are shown in single quotes and names of tokens
in small capitals.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

VARIABLES = ('s', 'a', 'b', 'c', 'd')
"""The names of the syntactic variables of random grammars, the start variable first."""
TOKENS = ('"x"', '"y"', '"z"')
"""The tokens of random grammars."""
START = 'ŝ'
"""The start variable of the augmented grammar."""
END = '$'
"""The end marker."""


@dataclass(frozen=True)
class Rule:
    """The grammar rule head → body."""
    head: str
    body: tuple[str, ...]


@dataclass(frozen=True)
class Grammar:
    """A context-free grammar whose start variable is variables[0].

    The rules of every variable are consecutive and the variables occur in the order of variables.  The
    augmented rule ŝ → s is not among the rules.
    """
    variables: tuple[str, ...]
    rules:     tuple[Rule, ...]

    def is_variable(self, symbol: str) -> bool:
        return symbol in self.variables or symbol == START

    @property
    def tokens(self) -> tuple[str, ...]:
        """The tokens that occur in the rules, in the order of their first occurrence."""
        return tuple(dict.fromkeys(x for rule in self.rules for x in rule.body if not self.is_variable(x)))

    @property
    def augmented(self) -> tuple[Rule, ...]:
        """The rules of the augmented grammar: ŝ → s followed by the rules of the grammar."""
        return (Rule(START, (self.variables[0],)),) + self.rules

    def rules_of(self, variable: str) -> list[Rule]:
        """The rules of the augmented grammar that define variable, in their order."""
        return [rule for rule in self.augmented if rule.head == variable]


# ---------------------------------------------------------------------------------------------------------
# λ-generating variables and First
# ---------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class FirstSets:
    """The λ-generating variables and the sets First(a) of a grammar."""
    grammar:  Grammar
    nullable: frozenset[str]
    first:    dict[str, frozenset[str]]

    def of(self, symbols: tuple[str, ...]) -> tuple[frozenset[str], bool]:
        """First(symbols), together with the information whether symbols ⇒* λ."""
        result: set[str] = set()
        for x in symbols:
            if not self.grammar.is_variable(x):
                result.add(x)
                return frozenset(result), False
            result |= self.first[x]
            if x not in self.nullable:
                return frozenset(result), False
        return frozenset(result), True

    def follow_tokens(self, delta: tuple[str, ...], tokens: frozenset[str]) -> frozenset[str]:
        """The set ⋃{First(δ t) | t ∈ L} for δ = delta and L = tokens."""
        first, empty = self.of(delta)
        return first | tokens if empty else first


def first_sets(grammar: Grammar) -> FirstSets:
    """Compute the λ-generating variables and the sets First(a) with fixpoint iterations."""
    rules = grammar.augmented
    nullable: set[str] = set()
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule.head not in nullable and all(x in nullable for x in rule.body):
                nullable.add(rule.head)
                changed = True
    first: dict[str, frozenset[str]] = {v: frozenset() for v in grammar.variables + (START,)}
    sets = FirstSets(grammar, frozenset(nullable), first)
    changed = True
    while changed:
        changed = False
        for rule in rules:
            tokens, _ = sets.of(rule.body)
            if not tokens <= first[rule.head]:
                first[rule.head] = first[rule.head] | tokens
                changed = True
    return sets


# ---------------------------------------------------------------------------------------------------------
# Random grammars
# ---------------------------------------------------------------------------------------------------------

BODY_LENGTHS = (0, 1, 2, 3)
LENGTH_WEIGHTS = (1, 3, 4, 3)
"""The weights of the lengths of the bodies: empty bodies are rare, bodies of length 2 are the most frequent."""
VARIABLE_PROBABILITY = 0.4
"""The probability that a symbol of a body is a variable."""


def random_rules(n_variables: int, n_rules: int, rng: random.Random) -> Grammar:
    """Create a grammar with the given numbers of variables and rules, without checking it."""
    variables = VARIABLES[:n_variables]
    counts = [1] * n_variables
    for _ in range(n_rules - n_variables):
        counts[rng.randrange(n_variables)] += 1
    rules: list[Rule] = []
    for variable, count in zip(variables, counts):
        for _ in range(count):
            length = rng.choices(BODY_LENGTHS, LENGTH_WEIGHTS)[0]
            body = tuple(rng.choice(variables) if rng.random() < VARIABLE_PROBABILITY else rng.choice(TOKENS)
                         for _ in range(length))
            rules.append(Rule(variable, body))
    return Grammar(variables, tuple(rules))


def is_sensible(grammar: Grammar) -> bool:
    """Check that grammar has no duplicate rules and no rule a → a, that it contains a token, and that
    every variable is reachable from the start variable and derives a string of tokens.
    """
    rules = grammar.rules
    if len(set(rules)) < len(rules) or any(rule.body == (rule.head,) for rule in rules):
        return False
    if not grammar.tokens:
        return False
    reachable = {grammar.variables[0]}
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule.head in reachable:
                for x in rule.body:
                    if grammar.is_variable(x) and x not in reachable:
                        reachable.add(x)
                        changed = True
    productive: set[str] = set()
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule.head not in productive and all(x in productive or not grammar.is_variable(x)
                                                   for x in rule.body):
                productive.add(rule.head)
                changed = True
    return reachable == productive == set(grammar.variables)


# ---------------------------------------------------------------------------------------------------------
# LaTeX
# ---------------------------------------------------------------------------------------------------------

def is_literal(x: str) -> bool:
    """Whether the grammar symbol x is a literal, e.g. '"x"'."""
    return len(x) >= 2 and x[0] == '"' and x[-1] == '"'


def is_token_name(x: str) -> bool:
    """Whether the grammar symbol x is the upper case name of a token, e.g. 'NUMBER'."""
    return x.lstrip('_')[:1].isupper()


TEXT_ESCAPES = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '#': r'\#', '%': r'\%', '&': r'\&',
                '_': r'\_', '^': r'\textasciicircum{}', '~': r'\textasciitilde{}', '$': r'\$'}
"""The characters that have to be escaped in text mode."""


def text_latex(text: str) -> str:
    """Escape text for the text mode of LaTeX."""
    return ''.join(TEXT_ESCAPES.get(c, c) for c in text)


def symbol_latex(x: str) -> str:
    """The LaTeX code of a grammar symbol: variables in italics, literals in single quotes, and names of
    tokens in small capitals, which KaTeX does not have: the letters after the first one are smaller.
    """
    if x == START:
        return r'\widehat{s}'
    if x == END:
        return r'\$'
    if is_literal(x):
        return rf"\text{{'\texttt{{{text_latex(x[1:-1])}}}'}}"
    if is_token_name(x):
        first = len(x) - len(x.lstrip('_')) + 1
        rest = rf'{{\footnotesize {text_latex(x[first:])}}}' if x[first:] else ''
        return rf'\text{{{text_latex(x[:first])}{rest}}}'
    return x if len(x) == 1 else rf'\textsl{{{text_latex(x)}}}'


def symbol_plain(x: str) -> str:
    """A grammar symbol as plain text: literals in single quotes, all other symbols by their names."""
    return f"'{x[1:-1]}'" if is_literal(x) else x


def symbols_latex(xs: tuple[str, ...]) -> str:
    """The LaTeX code of a string of grammar symbols."""
    return r'\;'.join(symbol_latex(x) for x in xs)


def token_key(t: str) -> tuple[bool, str]:
    """Sort tokens alphabetically with the end marker last."""
    return (t == END, t)


def token_set_latex(tokens: frozenset[str] | set[str], braces: bool = True) -> str:
    """The LaTeX code of a set of tokens.  If braces is False, a set with one element is written without braces."""
    ordered = sorted(tokens, key=token_key)
    if len(ordered) == 1 and not braces:
        return symbol_latex(ordered[0])
    return r'\{' + ', '.join(symbol_latex(t) for t in ordered) + r'\}'


def rule_latex(rule: Rule) -> str:
    """The LaTeX code of the grammar rule head → body, where an empty body is written as λ."""
    body = symbols_latex(rule.body) if rule.body else r'\lambda'
    return rf'{symbol_latex(rule.head)} \rightarrow {body}'


def grammar_latex(grammar: Grammar) -> str:
    """The LaTeX code of the augmented grammar as an array, with the alternatives of a variable below each other."""
    lines: list[str] = []
    for variable in (START,) + grammar.variables:
        for i, rule in enumerate(grammar.rules_of(variable)):
            body = symbols_latex(rule.body) if rule.body else r'\lambda'
            head = symbol_latex(variable) if i == 0 else ''
            arrow = r'\rightarrow' if i == 0 else r'\mid'
            lines.append(f'{head} & {arrow} & {body}')
    return r'\begin{array}{lcl}' + r' \\ '.join(lines) + r'\end{array}'


def first_latex(sets: FirstSets) -> list[str]:
    """The LaTeX code of the sets First(a) and of the λ-generating variables, one formula per entry."""
    grammar = sets.grammar
    lines = [rf'\textsl{{First}}({symbol_latex(v)}) = {token_set_latex(sets.first[v])}' for v in grammar.variables]
    nullable = [v for v in grammar.variables if v in sets.nullable]
    if nullable:
        lines.append(', '.join(rf'\textsl{{nullable}}({symbol_latex(v)})' for v in nullable))
    return lines
