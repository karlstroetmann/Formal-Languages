# RegExp2NFA

RegExp2NFA shows step by step how the NFA `A(r)` is constructed for a regular expression `r`, as described in
Section 4.4 of the lecture notes and implemented in the notebook `03-Regexp-2-NFA`.

The simulator can also be used in the browser without any installation:
https://karlstroetmann.github.io/Formal-Languages/RegExp2NFA/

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
RegExp2NFA
```

It opens a page in your web browser.  The program keeps running in the terminal until you press `Ctrl-C`.

The left side shows the regular expression `r` and, below it, the graph of `A(r)`, which grows while the
NFAs of the subexpressions are constructed.  The right side shows the construction.

- `Create` creates a random regular expression over the alphabet `{a, b}`.  `characters` specifies the
  number of characters in it and `Kleene closures` the number of its operators `*`.  Sometimes, a union
  with `𝜀` occurs.
- `Edit` replaces the regular expression by an editor that contains it in the syntax of the notebook
  `RegExp-Parser`, e.g. `(a + b)a*b`: concatenation is written without an operator, the characters are
  letters and digits, `𝜀` is the empty string, and `∅` is the empty set.  The buttons `𝜀` and `∅` insert
  these symbols; `ε` may be typed instead of `𝜀`, and `⋅` or `·` may be written between two factors.  As
  in the notebook, `*` binds more strongly than concatenation, which binds more strongly than `+`, and both
  binary operators associate to the left.  `A(r)` may have at most 60 states.  `Apply` (or the return key)
  reads the edited regular expression: if it is correct, the construction starts again for it; otherwise,
  the error is selected.  `Cancel` (or the escape key) closes the editor and keeps the regular expression.
- `Step` (or the space bar) carries out the next step.  As in the method `toNFA` of the notebook, the NFAs
  of the subexpressions are constructed from the inside out, the left operand before the right one, and the
  states are numbered `1, 2, ...` in the order in which they are created:
  - `A(∅)`, `A(𝜀)`, and `A(c)` for a character `c` have two new states.
  - `A(r1 ⋅ r2)` adds an ε-transition from the accepting state of `A(r1)` to the start state of `A(r2)`.
  - `A(r1 + r2)` has a new start state and a new accepting state, which are connected by ε-transitions
    with the start states and the accepting states of `A(r1)` and `A(r2)`.
  - `A(r*)` has a new start state and a new accepting state, too, and ε-transitions that allow to skip
    `A(r)` or to repeat it.

  The last step shows `A(r)` and its start state.  The regular expression shows the current subexpression
  in blue and its operands with a yellow background; the graph shows the states of the operands in yellow
  and the states and transitions that the step adds in blue.  An accepting state is a double circle; it
  becomes a simple circle when the NFA that contains it is used by a larger one.
- `Back` (or the backspace key) undoes the last step.
- `Reset` undoes all steps, so that the construction for the same regular expression starts again.
- The line between the two panes can be dragged to change their widths; a double click on it restores
  the original widths.  The browser remembers the widths.

The page can also be opened with parameters, e.g.
`http://127.0.0.1:8000/?characters=4&stars=1&seed=7&step=5`: then it creates the regular expression that
the seed determines and carries out the given number of steps.  The options `--port` and `--no-browser` of
the command `RegExp2NFA` choose the port of the web server and keep it from opening the browser.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`regexp2nfa/static/katex` and is distributed under the MIT license.
