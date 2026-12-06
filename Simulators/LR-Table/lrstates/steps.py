"""The steps that show the computation of the LR states and of the conflicts.

Every step is a dictionary that the browser carries out and undoes.  It has the key "kind":
- A step of kind "block" adds a new block with the name "block" to the right pane.  If "heading" is not
  None, a heading precedes the block.
- A step of kind "rows" adds rows to the block "block".
Both kinds of steps have the keys "rows", the rows they add, "reveal", the elements of the graph of the
states that become visible, "flag", the elements of the graph that are marked as conflicts, "focus", the
elements of the graph that are highlighted while the step is the current one, "desc", which describes
the step for the status line, and "stop".  The steps described here are the micro steps.  Without micro
steps, the browser carries out all micro steps up to the next one whose key "stop" is True: the closure of a
new state, a goto that yields a state found before, and every step of the examination for conflicts each
form one step.

A row is a dictionary with the keys "lhs", "rel", "expr", "marked", "rule", "cls", and "only".  "expr" is a
list of pieces; the browser may break the line between two pieces.  While the step is the current one, the
row shows "marked" instead of "expr", if "marked" is not None, where the new parts are blue.  "rule" is a
list of justifications and "cls" is "conflict" for a row that shows a conflict.  "only" is "micro" for a row
that is shown only with micro steps, like the iterations of a closure, "coarse" for a row that is shown only
without micro steps, and None for a row that is always shown.  All texts may contain formulas enclosed in
\\( and \\).
"""

from __future__ import annotations

from .grammar import symbol_latex, symbol_plain, symbols_latex, token_set_latex
from .lr import EMR, Automaton, Check, Examination, Goto, Iteration, State, Successors

type Step = dict[str, object]
type Row  = dict[str, object]

BLUE = '#1565c0'
GRAY = '#9e9e9e'
RED  = '#c62828'
DOT  = r'\:\mathpunct{\bullet}\mkern1mu'


def m(tex: str) -> str:
    """A formula inside a text."""
    return rf'\({tex}\)'


def color(tex: str, c: str) -> str:
    return rf'\textcolor{{{c}}}{{{tex}}}'


def state_name(i: int) -> str:
    return f's_{{{i}}}'


def k_name(n: int) -> str:
    return rf'\mathcal{{K}}_{{{n}}}'


def marked_rule_latex(e: EMR) -> str:
    """The LaTeX code of the marked rule of e, i.e. e without its follow tokens."""
    parts = [symbol_latex(e.head), r'\rightarrow']
    if e.alpha:
        parts.append(symbols_latex(e.alpha))
    parts.append(DOT)
    if e.beta:
        parts.append(symbols_latex(e.beta))
    return ' '.join(parts)


def emr_latex(e: EMR) -> str:
    """The LaTeX code of the e.m.r. a → β • γ: L, where a set L with one element is written without braces."""
    return f'{marked_rule_latex(e)}: {token_set_latex(e.follow, braces=False)}'


def set_pieces(items: list[str], prefix: str = '', suffix: str = '') -> list[str]:
    """The pieces of the formula prefix {items} suffix: the prefix and every element are pieces of their own,
    so that the line can be broken after the prefix and between the elements.
    """
    if not items:
        return [m(prefix + r'\{\}' + suffix)]
    pieces: list[str] = [m(prefix + '{}')] if prefix else []    # {} keeps the spacing of a final ∪ or =
    for i, item in enumerate(items):
        tex = item
        if i == 0:
            tex = r'\bigl\{' + tex
        tex += ',' if i < len(items) - 1 else r'\bigr\}' + suffix
        pieces.append(m(tex))
    return pieces


def row(lhs: str = '', rel: str = '', expr: list[str] | None = None, marked: list[str] | None = None,
        rule: list[str] | None = None, cls: str | None = None, only: str | None = None) -> Row:
    return {'lhs': lhs, 'rel': rel, 'expr': expr or [], 'marked': marked, 'rule': rule or [], 'cls': cls,
            'only': only}


# ---------------------------------------------------------------------------------------------------------
# The states
# ---------------------------------------------------------------------------------------------------------

def successors_row(s: Successors, current: bool) -> Row:
    """The row successors(e) = {...}: the successors that are already known are gray, the new ones are blue
    if current is True.
    """
    items = []
    for e, new in zip(s.result, s.new):
        tex = emr_latex(e)
        if not new:
            tex = color(tex, GRAY)
        elif current:
            tex = color(tex, BLUE)
        items.append(tex)
    prefix = rf'\textsl{{successors}}\bigl({emr_latex(s.emr)}\bigr) = '
    delta = s.emr.beta[1:]
    if len(s.emr.follow) == 1:
        (t,) = s.emr.follow
        argument = symbols_latex(delta + (t,))
        rule = rf'\textsl{{First}}({argument}) = {token_set_latex(s.follow)}'
    else:
        argument = symbols_latex(delta + ('t',)) if delta else 't'
        rule = (rf'\bigcup\bigl\{{\textsl{{First}}({argument}) \bigm| t \in {token_set_latex(s.emr.follow)}\bigr\}}'
                rf' = {token_set_latex(s.follow)}')
    return row(expr=set_pieces(items, prefix), rule=[m(rule)])


def plain_successors_row(s: Successors) -> Row:
    """The row successors(e) = {...} without blue parts, with the blue version as "marked"."""
    result = successors_row(s, False)
    if any(s.new):
        result['marked'] = successors_row(s, True)['expr']
    return result


def iteration_rows(state: State, n: int, iteration: Iteration) -> list[Row]:
    """The rows of the iteration that computes K_(n+1) from K_n.  They are shown only with micro steps."""
    rows = [plain_successors_row(s) for s in iteration.rows]
    if iteration.added:
        plain  = set_pieces([emr_latex(e) for e in iteration.added], k_name(n) + r' \cup ')
        marked = set_pieces([color(emr_latex(e), BLUE) for e in iteration.added], k_name(n) + r' \cup ')
        rows.append(row(m(k_name(n + 1)), m('='), plain, marked))
    else:
        if not iteration.rows:
            where = m(k_name(0)) if n == 0 else 'the e.m.r.s added to ' + m(k_name(n))
            reason = f'fixpoint: no variable follows the dot in {where}'
        else:
            reason = 'fixpoint: all successors are elements of ' + m(k_name(n))
        rows.append(row(m(k_name(n + 1)), m('='), [m(k_name(n))], rule=[reason]))
    for r in rows:
        r['only'] = 'micro'
    return rows


def combined_row(state: State, only: str) -> Row:
    """The row s_i = {...} with the e.m.r.s after combining those with the same core.  With micro steps
    (only = 'micro'), it is the last row of the closure; without them (only = 'coarse'), it is the result
    of the goto.
    """
    cores = [e.core for e in state.closure]
    merged = {core for core in cores if cores.count(core) > 1}
    plain  = set_pieces([emr_latex(e) for e in state.emrs])
    marked = set_pieces([color(emr_latex(e), BLUE) if e.core in merged else emr_latex(e) for e in state.emrs])
    if merged:
        rule = ['combine the e.m.r.s with the same core']
    else:
        rule = ['no two e.m.r.s have the same core'] if only == 'micro' else []
    return row(m(state_name(state.number)), m('='), plain, marked if merged else None, rule, only=only)


def state_steps(automaton: Automaton, state: State, goto: Goto | None, heading: str | None) -> list[Step]:
    """The steps that find a new state and compute its closure."""
    i = state.number
    block = f's{i}'
    node = f'n{i}'
    kernel = [emr_latex(e) for e in state.kernel]
    if goto is None:
        reason = 'the augmented rule, followed by the end marker ' + m(r'\$')
        header = row(m(state_name(0)), m(':='), [m(rf'\textsl{{closure}}({k_name(0)})')], only='micro')
        coarse = row(m(state_name(0)), m(':='), set_pieces(kernel, r'\textsl{closure}\bigl(', r'\bigr)'),
                     rule=[reason], only='coarse')
        k0 = row(m(k_name(0)), m('='), set_pieces(kernel), rule=[reason], only='micro')
        reveal = ['nstart', 'estart', node]
        focus = [node]
        desc = 'compute the start state s0'
    else:
        x = symbol_latex(goto.symbol)
        j = goto.source
        reason = 'a new state: no state found so far has this kernel'
        goto_tex = rf'\textsl{{goto}}({state_name(j)}, {x}) = \textsl{{closure}}'
        header = row(m(state_name(i)), m(':='), [m(rf'{goto_tex}({k_name(0)})')], rule=[reason], only='micro')
        coarse = row(m(state_name(i)), m(':='), set_pieces(kernel, goto_tex + r'\bigl(', r'\bigr)'),
                     rule=[reason], only='coarse')
        k0 = row(m(k_name(0)), m('='), set_pieces(kernel),
                 rule=[f'the e.m.r.s of {m(state_name(j))} with {m(x)} after the dot, the dot moved over {m(x)}'],
                 only='micro')
        reveal = [node, f'e{goto.number}']
        focus = [f'n{j}', f'e{goto.number}', node]
        desc = f'compute goto(s{j}, {symbol_plain(goto.symbol)})'
    steps: list[Step] = [{'kind': 'block', 'block': block, 'heading': heading, 'rows': [header, coarse, k0],
                          'reveal': reveal, 'flag': [], 'focus': focus, 'desc': desc}]
    for n, iteration in enumerate(state.iterations[:-1]):
        steps.append({'kind': 'rows', 'block': block, 'rows': iteration_rows(state, n, iteration),
                      'reveal': [], 'flag': [], 'focus': [node],
                      'desc': f'compute K{n + 1} for s{i}'})
    last = len(state.iterations) - 1
    rows = iteration_rows(state, last, state.iterations[-1]) + [combined_row(state, 'micro'),
                                                                combined_row(state, 'coarse')]
    steps.append({'kind': 'rows', 'block': block, 'rows': rows, 'reveal': [], 'flag': [], 'focus': [node],
                  'desc': f'finish the closure of s{i} and combine e.m.r.s with the same core'})
    return steps


def known_goto_step(goto: Goto) -> Step:
    """The step that computes a goto that leads to a state found before."""
    x = symbol_latex(goto.symbol)
    prefix = rf'\textsl{{goto}}({state_name(goto.source)}, {x}) = \textsl{{closure}}\bigl('
    pieces = set_pieces([emr_latex(e) for e in goto.kernel], prefix, rf'\bigr) = {state_name(goto.target)}')
    return {'kind': 'block', 'block': f'g{goto.number}', 'heading': None,
            'rows': [row(expr=pieces, rule=[m(state_name(goto.target)) + ' has this kernel'])],
            'reveal': [f'e{goto.number}'], 'flag': [],
            'focus': [f'n{goto.source}', f'e{goto.number}', f'n{goto.target}'],
            'desc': f'compute goto(s{goto.source}, {symbol_plain(goto.symbol)})'}


# ---------------------------------------------------------------------------------------------------------
# The conflicts
# ---------------------------------------------------------------------------------------------------------

def check_row(check: Check) -> Row:
    """The row that shows a test for a conflict."""
    left, right, tokens = check.left, check.right, check.tokens
    conflict = 'conflict' if tokens else None
    on = ' on ' + m(token_set_latex(tokens, braces=False)) if tokens else ''
    match check.kind:
        case 'shift-reduce':
            assert check.second is not None
            expr = rf'{token_set_latex(left)} \cap {token_set_latex(right)} = {token_set_latex(tokens)}'
            rule = [f'shift or reduce with {m(marked_rule_latex(check.second))}',
                    f'shift-reduce conflict{on}' if tokens else 'no shift-reduce conflict']
        case 'reduce-reduce':
            assert check.first is not None and check.second is not None
            expr = rf'{token_set_latex(left)} \cap {token_set_latex(right)} = {token_set_latex(tokens)}'
            rule = [f'reduce with {m(marked_rule_latex(check.first))} or with {m(marked_rule_latex(check.second))}',
                    f'reduce-reduce conflict{on}' if tokens else 'no reduce-reduce conflict']
        case 'accept-reduce':
            assert check.second is not None
            expr = rf'\$ {r"\in" if tokens else r"\notin"} {token_set_latex(right)}'
            rule = [f'accept or reduce with {m(marked_rule_latex(check.second))}',
                    f'accept-reduce conflict{on}' if tokens else 'no accept-reduce conflict']
        case _:
            expr = rf'\$ \notin {token_set_latex(right)}'
            rule = ['accept or shift', 'no conflict, since ' + m(r'\$') + ' is never shifted']
    return row(expr=[m(expr)], rule=rule, cls=conflict)


def examination_step(automaton: Automaton, exam: Examination) -> Step:
    """The step that examines a state for conflicts."""
    involved = {e for c in exam.conflicts for e in (c.first, c.second) if e is not None}
    shift_tokens = {t for c in exam.conflicts if c.kind == 'shift-reduce' for t in c.tokens}
    items = []
    for e in exam.relevant:
        tex = emr_latex(e)
        if e in involved or e.next_symbol in shift_tokens:
            tex = color(tex, RED)
        items.append(tex)
    header = row(m(state_name(exam.state)), m(r'\supseteq'), set_pieces(items),
                 rule=['the complete e.m.r.s and the e.m.r.s with a token after the dot'])
    rows = [header] + [check_row(c) for c in exam.checks]
    node = f'n{exam.state}'
    return {'kind': 'block', 'block': f'c{exam.state}', 'heading': None, 'rows': rows, 'reveal': [],
            'flag': [node] if exam.conflicts else [], 'focus': [node],
            'desc': f'examine s{exam.state} for conflicts'}


def conflict_steps(automaton: Automaton) -> list[Step]:
    """The steps that examine the states for conflicts, followed by the verdict."""
    names = ', '.join(state_name(e.state) for e in automaton.examinations)
    intro = ('States with a complete e.m.r. and another e.m.r. that is complete or has a token after the '
             'dot: ' + (m(names) if names else 'none') + '.')
    steps: list[Step] = [{'kind': 'block', 'block': 'conflicts', 'heading': 'Conflicts',
                          'rows': [row(expr=[intro])], 'reveal': [], 'flag': [], 'focus': [],
                          'desc': 'find the states that have to be examined for conflicts'}]
    steps += [examination_step(automaton, e) for e in automaton.examinations]
    bad = [e.state for e in automaton.examinations if e.conflicts]
    if bad:
        verdict = ('The grammar is not a canonical LR grammar: there are conflicts in '
                   + ('the state ' if len(bad) == 1 else 'the states ')
                   + m(', '.join(state_name(i) for i in bad)) + '.')
    else:
        verdict = 'The grammar is a canonical LR grammar: no state has a conflict.'
    steps.append({'kind': 'block', 'block': 'verdict', 'heading': None,
                  'rows': [row(expr=[verdict], cls='conflict' if bad else 'ok')],
                  'reveal': [], 'flag': [], 'focus': [], 'desc': 'decide whether the grammar is a canonical LR grammar'})
    return steps


def all_steps(automaton: Automaton) -> list[Step]:
    """All steps: first the states in the order of a computation by hand, then the conflicts."""
    steps: list[Step] = []
    for event in automaton.events:
        if event.state is not None:
            heading = 'LR States' if event.goto is None else None
            found = state_steps(automaton, event.state, event.goto, heading)
            for step in found:
                step['stop'] = False
            found[-1]['stop'] = True
            steps += found
        elif event.goto is not None:
            steps.append(known_goto_step(event.goto) | {'stop': True})
    return steps + [step | {'stop': True} for step in conflict_steps(automaton)]

