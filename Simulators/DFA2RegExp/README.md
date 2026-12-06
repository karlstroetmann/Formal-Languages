# DFA2RegExp

DFA2RegExp shows step by step how a deterministic finite automaton (DFA) is converted into a regular
expression, as described in Section 4.5 of the lecture notes.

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
DFA2RegExp
```

It opens a page in your web browser.  The program keeps running in the terminal until you press `Ctrl-C`.

- `n` specifies the states `0`, ..., `n` of the DFA and `transitions` the number of its transitions.
- `Start` creates a random DFA.  The left side shows its graph, the right side the regular expression
  `r(F)` that has to be computed.
- `Step` (or the space bar) carries out the next step:
  1. First, each step adds the definition of one of the regular expressions `r^(k)(p, q)` that are
     needed to compute `r(F)`.
  2. Then, starting with `k = 0`, the regular expressions are filled in and simplified one law at a time
     until `r(F)` is computed.  Every row names the law that was applied.  The parts that a step
     replaces are shown in red, the parts that it creates in blue.
- `Next` (or Shift and the space bar) carries out all steps of the computation of the current line at
  once, until the line shows its final regular expression.  While the regular expressions that are needed
  are added, `Next` is the same as `Step`.
- `Back` (or the backspace key) undoes the last step.
- `Previous` (or Shift and the backspace key) undoes the steps back to the end of the previous line, so
  that it undoes what `Next` has done.  In the middle of the computation of a line, it undoes the steps of
  this line that are done.
- `Reset` undoes all steps, so that the computation for the same DFA starts again.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`dfa2regexp/static/katex` and is distributed under the MIT license.
