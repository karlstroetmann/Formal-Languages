# LRStates

LRStates shows step by step how the states of a canonical LR parser are computed for a grammar and how these
states are examined for conflicts, as described in Section 10.5 of the lecture notes.

The simulator can also be used in the browser without any installation:
https://karlstroetmann.github.io/Formal-Languages/LRStates/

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

The left side shows the augmented grammar, the sets `First(a)`, and the λ-generating variables.  Below
them, the graph of the states grows while the states are found.  The right side shows the computation.

- `Create` creates a random grammar.  `variables` specifies the number of its syntactic variables: `s`,
  `a`, `b`, `c`, and `d`, where `s` is the start variable.  `rules` specifies the number of its rules.  The
  tokens are `'x'`, `'y'`, and `'z'`.  Every variable is reachable from `s` and derives a string of tokens,
  and the parser has at most 20 states.
- `Open` reads a grammar in the syntax of Larkita from a file.  If the grammar has an error, the editor
  shows it with the line of the error selected.
- `Save` writes the grammar in the syntax of Larkita to a file: the text in the editor if it is open, and
  the grammar shown otherwise.  Browsers that can show a dialog for saving files, like Chrome, ask for the
  file; other browsers download it.
- `Edit` replaces the grammar on the left side by an editor that contains the grammar in the syntax of
  Larkita.  `Apply` reads the edited grammar: if it is correct, it is shown as before and the computation
  starts again for it; otherwise, the line with the error is selected.  `Cancel` closes the editor and
  keeps the grammar.  `Edit` also works before `Create`, so that a grammar can be typed from scratch.
- `Step` (or the space bar) carries out the next step:
  1. The states are computed in the order of a computation by hand: the start state `s0` first, then for
     every state, in the order in which the states are found, `goto(s, x)` for every symbol `x` that
     follows the dot, in the order in which these symbols occur in the state.  Every step computes one
     goto, i.e. the closure of a new state or a state that has been found before.  If the switch
     `micro steps` is off (the default), only the result of every goto is shown: the new state or the
     state that has been found before.
  2. If the switch `micro steps` is on, the computation of a closure is divided into micro steps: the
     first one shows the kernel `K0` of the new state, every further one carries out one iteration
     `K(n+1) = K(n) ∪ ...`, which computes the successors of those extended marked rules that the
     previous iteration has added, and the last one combines the extended marked rules with the same
     core.  The switch can be changed at any time: it also shows or hides the micro steps of the states
     that have been computed so far.
  3. Finally, every state is examined for conflicts that contains a complete extended marked rule and
     another extended marked rule that is complete or has a token after the dot.  The last step tells
     whether the grammar is a canonical LR grammar.

  New parts are shown in blue, successors that are already elements of the set in gray, and conflicts in
  red.
- `Back` (or the backspace key) undoes the last step, or the last micro step if the switch `micro steps`
  is on.
- `Reset` undoes all steps, so that the computation for the same grammar starts again.
- The line between the two panes can be dragged to change their widths; a double click on it restores
  the original widths.  The browser remembers the widths.

In the syntax of Larkita, the head of the first rule is the start variable.  Variables have lower case
names; tokens are literals like `"+"` or have upper case names like `NUMBER`.  An alternative may be empty,
e.g. `a : "x" a | ;`.  The definitions of terminals, `%import`, `%ignore`, and aliases like `-> name` are
allowed, but they do not change the states.  Precedence declarations are ignored, since LRStates shows the
conflicts of the grammar without resolving them.  The operators of EBNF, like `*`, `+`, `?`, and groups,
are not supported.  A grammar that has been opened or edited may have at most 100 states.

The page can also be opened with parameters, e.g.
`http://127.0.0.1:8000/?variables=3&rules=5&seed=4&micro=1&step=10`: then it creates the grammar that the
seed determines and carries out the given number of steps, which are micro steps if `micro` is `1`.  The
options `--port` and `--no-browser` of the command `LRStates` choose the port of the web server and keep it
from opening the browser.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`lrstates/static/katex` and is distributed under the MIT license.
