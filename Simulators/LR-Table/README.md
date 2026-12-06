# LRStates

LRStates shows step by step how the states of a canonical LR parser are computed for a grammar and how these
states are examined for conflicts, as described in Section 10.5 of the lecture notes.

## Installation

The program needs Python 3.12 or newer and [Graphviz](https://graphviz.org).  In the conda environment of
the lecture, Graphviz is already installed.  Otherwise, install it with `conda install graphviz` or, on a
Mac, with `brew install graphviz`.

Install the program from this directory:

```
pip install .
```

## Usage

Start the program with the command

```
LRStates
```

It opens a page in your web browser.  The program keeps running in the terminal until you press `Ctrl-C`.

- `variables` specifies the number of syntactic variables of the grammar: `s`, `a`, `b`, `c`, and `d`,
  where `s` is the start variable.  `rules` specifies the number of grammar rules.  The tokens are `'x'`,
  `'y'`, and `'z'`.
- `Start` creates a random grammar.  Every variable of the grammar is reachable from `s` and derives a
  string of tokens, and the parser has at most 20 states.  The left side shows the augmented grammar, the
  sets `First(a)`, and the λ-generating variables.  Below them, the graph of the states grows while the
  states are found.
- `Step` (or the space bar) carries out the next step:
  1. The states are computed in the order of a computation by hand: the start state `s0` first, then for
     every state, in the order in which the states are found, `goto(s, x)` for every symbol `x` that
     follows the dot, in the order in which these symbols occur in the state.
  2. For a new state, the first step shows its kernel `K0`.  Every further step carries out one iteration
     `K(n+1) = K(n) ∪ ...` of the computation of the closure: it computes the successors of those
     extended marked rules that the previous iteration has added.  The last step combines the extended
     marked rules with the same core.
  3. If `goto(s, x)` yields a state that has been found before, one step shows this in a single line.
  4. Finally, every state is examined for conflicts that contains a complete extended marked rule and
     another extended marked rule that is complete or has a token after the dot.  The last step tells
     whether the grammar is a canonical LR grammar.

  New parts are shown in blue, successors that are already elements of the set in gray, and conflicts in
  red.
- `Next` (or Shift and the space bar) carries out all steps up to the end of the next state at once: the
  iterations of its closure, together with the gotos that yield states found before.  If the computation
  of a state has already begun, `Next` completes it.  During the examination for conflicts, `Next` is the
  same as `Step`.
- `Back` (or the backspace key) undoes the last step.
- `Previous` (or Shift and the backspace key) undoes the steps back to the previous state, so that it
  undoes what `Next` has done.  In the middle of the computation of a state, it undoes the steps of this
  state that are done.
- `Reset` undoes all steps, so that the computation for the same grammar starts again.
- `Edit` replaces the grammar on the left side by an editor that contains the grammar in the syntax of
  Larkita.  `Save` reads the edited grammar: if it is correct, it is shown as before and the computation
  starts again for it; otherwise, the line with the error is selected.  `Cancel` closes the editor and
  keeps the grammar.  `Edit` also works before `Start`, so that a grammar can be typed from scratch.

  The head of the first rule is the start variable.  Variables have lower case names; tokens are
  literals like `"+"` or have upper case names like `NUMBER`.  An alternative may be empty, e.g.
  `a : "x" a | ;`.  The definitions of terminals, `%import`, `%ignore`, and aliases like `-> name` are
  allowed, but they do not change the states.  Precedence declarations are ignored, since LRStates shows
  the conflicts of the grammar without resolving them.  The operators of EBNF, like `*`, `+`, `?`, and
  groups, are not supported.  An edited grammar may have at most 100 states.

The page can also be opened with parameters, e.g. `http://127.0.0.1:8000/?variables=3&rules=5&seed=4&step=10`:
then it creates the grammar that the seed determines and carries out the given number of steps.  The
options `--port` and `--no-browser` of the command `LRStates` choose the port of the web server and keep it
from opening the browser.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`lrstates/static/katex` and is distributed under the MIT license.
