# DFA2RegExp

DFA2RegExp shows step by step how a deterministic finite automaton (DFA) is converted into a regular
expression, as described in Section 4.5 of the lecture notes.

The simulator can also be used in the browser without any installation:
https://karlstroetmann.github.io/Formal-Languages/DFA2RegExp/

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
- The line between the two panes can be dragged to change their widths; a double click on it restores
  the original widths.  The browser remembers the widths.
- `Open` reads a DFA in the notation of the notebooks (see `Edit`) from a file.  If the DFA has an error,
  the editor shows it with the line of the error selected.
- `Save` writes the DFA in the notation of the notebooks to a file, whose name ends with `.py`: the text in
  the editor if it is open, and the DFA shown otherwise.  Browsers that can show a dialog for saving files,
  like Chrome, ask for the file; other browsers download it.
- `Edit` replaces the graph of the DFA by an editor that contains the DFA in the notation of the
  notebooks, e.g.

  ```
  delta = { (0, 'a'): 1,
            (1, 'b'): 0
          }
  F = {0, 1}, {'a', 'b'}, delta, 0, {1}
  ```

  `F` is the tuple `Q, Σ, delta, q0, A` of the states, the alphabet, the transition function, the start
  state, and the accepting states.  The text is not executed: it may only consist of assignments whose
  values are built from integers, strings, tuples, sets, dictionaries, `set()`, and names assigned before,
  and it must define exactly one such tuple.  The states must be integers, at most 7 of them, and the
  characters letters or digits; the transition function need not be total.  As in the lecture notes, the states are `q0, ..., qn`, where `q0` is the
  start state and the other states follow in increasing order.  `Apply` reads the edited DFA: if it is
  correct, its graph is shown and the computation starts again for it; otherwise, the line with the error
  is selected.  `Cancel` closes the editor and keeps the DFA.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`dfa2regexp/static/katex` and is distributed under the MIT license.
