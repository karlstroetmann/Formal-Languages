"""Grammars in the syntax of Larkita: writing a grammar as Larkita text and reading it back.

The reader accepts the grammars that consist of plain rules: lower case names are variables, upper case
names and string literals are tokens, and an alternative may be empty.  The head of the first rule is the
start variable.  The parts of a Larkita grammar that do not change the rules are skipped: the definitions of
terminals, %import, %ignore, %declare, and aliases.  Precedence declarations are skipped as well, since
LRStates shows the conflicts of the grammar without resolving them; the reader reports that it has skipped
them.  Everything else, e.g. the operators of EBNF, is rejected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .grammar import Grammar, Rule, is_literal

MAX_LENGTH = 20_000
"""The maximal length of a grammar text."""


class GrammarError(ValueError):
    """An error in a grammar text: line is the number of the line that contains the error."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f'Line {line}: {message}')
        self.line = line


# ---------------------------------------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------------------------------------

def larkita_symbol(x: str) -> str:
    """A grammar symbol in Larkita syntax: literals in double quotes, with " and \\ escaped."""
    if is_literal(x):
        return '"' + x[1:-1].replace('\\', '\\\\').replace('"', '\\"') + '"'
    return x


def to_larkita(grammar: Grammar) -> str:
    """The grammar in Larkita syntax: a rule with several alternatives has one alternative per line and the
    semicolon on a line of its own.
    """
    blocks: list[str] = []
    for v in grammar.variables:
        bodies = [' '.join(larkita_symbol(x) for x in rule.body) for rule in grammar.rules if rule.head == v]
        if len(bodies) == 1:
            blocks.append(f'{v} : {bodies[0]};' if bodies[0] else f'{v} : ;')
        else:
            pad = ' ' * len(v)
            lines = [f'{v} : {bodies[0]}'.rstrip()]
            lines += [f'{pad} | {body}'.rstrip() for body in bodies[1:]]
            lines.append(f'{pad} ;')
            blocks.append('\n'.join(lines))
    return '\n\n'.join(blocks) + '\n'


# ---------------------------------------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Token:
    """A token of a grammar text.  kind is 'rule', 'terminal', 'string', 'regexp', 'directive', 'arrow',
    'number', or the punctuation character itself.
    """
    kind: str
    text: str
    line: int


TOKEN_RE = re.compile(r'''
    (?P<space>[ \t\r\f]+) | (?P<newline>\n) | (?P<comment>//[^\n]*)
  | (?P<string>"(?:[^"\\\n]|\\.)*"i?)
  | (?P<regexp>/(?:[^/\\\n]|\\.)+/[imslux]*)
  | (?P<directive>%[a-z]+)
  | (?P<arrow>->)
  | (?P<name>[A-Za-z_][A-Za-z_0-9]*)
  | (?P<number>[0-9]+)
  | (?P<punct>[:|;,()\[\]?*+~.!])
''', re.VERBOSE)
RULE_NAME     = re.compile(r'_?[a-z][_a-z0-9]*')
TERMINAL_NAME = re.compile(r'_?[A-Z][_A-Z0-9]*')
ESCAPE        = re.compile(r'\\(.)')


def unescape(match: re.Match[str]) -> str:
    """Undo the escape of " and \\ in a string literal; other escapes are kept."""
    c = match.group(1)
    return c if c in '"\\' else match.group(0)


def tokenize(text: str) -> list[Token]:
    tokens: list[Token] = []
    line = 1
    pos = 0
    while pos < len(text):
        match = TOKEN_RE.match(text, pos)
        if match is None:
            if text[pos] == '"':
                raise GrammarError(line, 'the string is not closed by "')
            raise GrammarError(line, f'unexpected character {text[pos]!r}')
        kind = match.lastgroup or ''
        s = match.group()
        pos = match.end()
        if kind == 'newline':
            line += 1
        elif kind in ('space', 'comment'):
            continue
        elif kind == 'name':
            if RULE_NAME.fullmatch(s):
                tokens.append(Token('rule', s, line))
            elif TERMINAL_NAME.fullmatch(s):
                tokens.append(Token('terminal', s, line))
            else:
                raise GrammarError(line, f'{s} is neither the name of a variable, which is written in lower case '
                                         'letters, nor the name of a token, which is written in upper case letters')
        elif kind == 'string':
            if s.endswith('i'):
                raise GrammarError(line, f'case-insensitive literals like {s} are not supported')
            if s == '""':
                raise GrammarError(line, 'a literal must not be empty')
            tokens.append(Token('string', '"' + ESCAPE.sub(unescape, s[1:-1]) + '"', line))
        elif kind == 'punct':
            tokens.append(Token(s, s, line))
        else:
            tokens.append(Token(kind, s, line))
    return tokens


SKIPPED    = {'%import', '%ignore', '%declare'}
PRECEDENCE = {'%left', '%right', '%nonassoc', '%precedence'}
EBNF       = set('()[]?*+~')
PRECEDENCE_NOTICE = ('The precedence declarations are ignored, since LRStates shows the conflicts of the '
                     'grammar without resolving them.')


class Reader:
    """Reads the rules of a grammar text."""

    def __init__(self, text: str) -> None:
        if len(text) > MAX_LENGTH:
            raise GrammarError(1, f'the grammar is longer than {MAX_LENGTH} characters')
        self.tokens = tokenize(text)
        self.pos = 0
        self.variables: list[str] = []
        self.rules: list[Rule] = []
        self.defined: dict[str, int] = {}   # variable -> the line of its rule
        self.used: dict[str, int] = {}      # variable -> the first line where it occurs in a body
        self.notices: list[str] = []

    def peek(self, offset: int = 0) -> Token | None:
        i = self.pos + offset
        return self.tokens[i] if i < len(self.tokens) else None

    def notice(self, text: str) -> None:
        if text not in self.notices:
            self.notices.append(text)

    def skip_statement(self, what: str) -> None:
        """Skip the tokens up to and including the next semicolon."""
        start = self.tokens[self.pos]
        while (token := self.peek()) is not None and token.kind != ';':
            self.pos += 1
        if token is None:
            raise GrammarError(start.line, f'{what} does not end with ";"')
        self.pos += 1

    def read(self) -> tuple[Grammar, list[str]]:
        while (token := self.peek()) is not None:
            if token.kind == 'directive':
                if token.text in SKIPPED:
                    self.skip_statement(token.text)
                elif token.text in PRECEDENCE:
                    self.notice(PRECEDENCE_NOTICE)
                    self.skip_statement(token.text)
                else:
                    raise GrammarError(token.line, f'{token.text} is not supported')
            elif token.kind == 'terminal':
                following = self.peek(1)
                if following is None or following.kind not in (':', '.'):
                    raise GrammarError(token.line, f'":" is missing after the name of the terminal {token.text}')
                self.skip_statement(f'the definition of the terminal {token.text}')
            elif token.kind == 'rule':
                self.read_rule(token)
            elif token.kind in ('?', '!'):
                raise GrammarError(token.line, 'rule modifiers like ?rule and !rule are not supported')
            else:
                raise GrammarError(token.line, f'a rule was expected, but {token.text} was found')
        if not self.rules:
            raise GrammarError(1, 'the grammar has no rules')
        for v, line in self.used.items():
            if v not in self.defined:
                raise GrammarError(line, f'the variable {v} has no rule')
        return Grammar(tuple(self.variables), tuple(self.rules)), self.notices

    def read_rule(self, name: Token) -> None:
        head = name.text
        following = self.peek(1)
        if following is not None and following.kind == '.':
            raise GrammarError(name.line, 'priorities of rules are not supported')
        if following is None or following.kind != ':':
            raise GrammarError(name.line, f'":" is missing after the variable {head}')
        if head in self.defined:
            raise GrammarError(name.line, f'the variable {head} already has a rule in line {self.defined[head]}')
        self.defined[head] = name.line
        self.variables.append(head)
        self.pos += 2
        body: list[str] = []
        while True:
            token = self.peek()
            if token is None:
                raise GrammarError(name.line, f'the rule of {head} does not end with ";"')
            self.pos += 1
            if token.kind in ('|', ';'):
                rule = Rule(head, tuple(body))
                if rule in self.rules:
                    raise GrammarError(token.line, f'the rule of {head} has the alternative '
                                                   f'{" ".join(body) or "(empty)"} twice')
                self.rules.append(rule)
                body = []
                if token.kind == ';':
                    return
            elif token.kind == 'rule':
                body.append(token.text)
                self.used.setdefault(token.text, token.line)
            elif token.kind in ('terminal', 'string'):
                body.append(token.text)
            elif token.kind == 'arrow':
                self.skip_names(token, 1)       # an alias changes only the abstract syntax tree
            elif token.kind == 'directive' and token.text == '%ignore':
                self.skip_names(token, None)    # literals that the abstract syntax tree leaves out
            elif token.kind == 'directive' and token.text == '%prec':
                self.notice(PRECEDENCE_NOTICE)
                self.skip_names(token, 1)
            elif token.kind == 'regexp':
                raise GrammarError(token.line, f'regular expressions like {token.text} are not supported in rules: '
                                               'define a terminal for them')
            elif token.kind in EBNF:
                raise GrammarError(token.line, f'"{token.text}" is not supported: write the grammar without the '
                                               'operators of EBNF')
            elif token.kind == ':':
                raise GrammarError(token.line, 'unexpected ":": does the previous rule end with ";"?')
            else:
                raise GrammarError(token.line, f'unexpected {token.text} in the rule of {head}')

    def skip_names(self, start: Token, count: int | None) -> None:
        """Skip the names or literals after an alias, %ignore, or %prec: count of them, or a list of them
        separated by commas if count is None.
        """
        names = 0
        while (token := self.peek()) is not None:
            if token.kind in ('rule', 'terminal', 'string') and (count is None or names < count):
                names += 1
            elif token.kind == ',' and count is None and names > 0:
                pass
            else:
                break
            self.pos += 1
        if names == 0:
            raise GrammarError(start.line, f'a name is missing after {start.text}')


def parse_larkita(text: str) -> tuple[Grammar, list[str]]:
    """Read a grammar in Larkita syntax.  Return the grammar and the notices about the parts of the text
    that have been skipped although they matter for Larkita.
    """
    return Reader(text).read()
