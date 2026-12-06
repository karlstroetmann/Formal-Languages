# NFA2DFA

NFA2DFA shows step by step how an NFA `F` is transformed into the DFA `det(F)`, as described in Section 4.3
of the lecture notes.

The simulator can also be used in the browser without any installation:
https://karlstroetmann.github.io/Formal-Languages/NFA2DFA/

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
NFA2DFA
```

It opens a page in your web browser.  The program keeps running in the terminal until you press `Ctrl-C`.

The left side shows the NFA `F` and, below it, the graph of `det(F)`, which grows while its states are
found.  The right side shows the computation.

- `Create` creates a random NFA with the states `0, ..., n`, the start state `0`, and the alphabet
  `{a, b}`.  `transitions` specifies the number of its transitions that read a character and
  `ε-transitions` the number of its ε-transitions.  Every state is reachable from the start state if there
  are at least `n` transitions and ε-transitions together, and `det(F)` has between 3 and 10 states.
- `Open` reads an NFA in the notation of the notebooks (see `Edit`) from a file.  If the NFA has an error,
  the editor shows it with the line of the error selected.
- `Save` writes the NFA in the notation of the notebooks to a file, whose name ends with `.py`: the text in
  the editor if it is open, and the NFA shown otherwise.  Browsers that can show a dialog for saving files,
  like Chrome, ask for the file; other browsers download it.
- `Edit` replaces the graph of the NFA by an editor that contains the NFA in the notation of the
  notebooks, e.g.

  ```
  delta = { (0, '𝜀'): {1, 2},
            (1, 'a'): {3},
            (2, 'b'): {3}
          }
  F = {0, 1, 2, 3}, {'a', 'b'}, delta, 0, {3}
  ```

  `F` is the tuple `Q, Σ, delta, q0, A` of the states, the alphabet, the transition relation, the start
  state, and the accepting states.  The empty string is written as `'𝜀'`, as in the notebooks, or as
  `'ε'`.  The text is not executed: it may only consist of assignments whose values are built from
  integers, strings, tuples, sets, dictionaries, `set()`, and names assigned before, and it must define
  exactly one such tuple.  The states are integers or names like `'q0'`, at most 10 of them, and the
  characters are letters or digits.  `det(F)` may have at most 64 states.  `Apply` reads the edited NFA: if
  it is correct, its graph is shown and the computation starts again for it; otherwise, the line with the
  error is selected.  `Cancel` closes the editor and keeps the NFA.
- `Step` (or the space bar) carries out the next step:
  1. The first step computes the start state `S0 := ec(q0)`.
  2. Then, for the states `S0, S1, ...` in the order in which they are found and for every character `c`,
     every step computes `Δ(Si, c)`, which is either a new state `Sk` or a state found before.
  3. The last steps show the set of all states, the transition function `Δ` as a table, the accepting
     states, and `det(F)`.

  If the switch `micro steps` is on, the computation of `S0` and of every `Δ(Si, c)` is divided into micro
  steps: they show the sets `δ̂(q, c)` of the states `q` of `Si` and, when an ε-closure `ec(p)` is needed for
  the first time, the fixpoint iteration `M0, M1, ...` that computes it.  If the NFA has no ε-transitions,
  the micro steps show the sets `δ(q, c)` instead.  The switch can be changed at any time: it also shows or
  hides the micro steps of the states that have been computed so far.

  The graphs show the states that the current step starts from in yellow and the states and transitions
  that it reaches in blue.
- `Back` (or the backspace key) undoes the last step, or the last micro step if the switch `micro steps`
  is on.
- `Reset` undoes all steps, so that the computation for the same NFA starts again.
- The line between the two panes can be dragged to change their widths; a double click on it restores
  the original widths.  The browser remembers the widths.

The page can also be opened with parameters, e.g.
`http://127.0.0.1:8000/?n=3&transitions=5&epsilons=2&seed=7&micro=1&step=10`: then it creates the NFA
that the seed determines and carries out the given number of steps, which are micro steps if `micro` is
`1`.  The options `--port` and `--no-browser` of the command `NFA2DFA` choose the port of the web server
and keep it from opening the browser.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`nfa2dfa/static/katex` and is distributed under the MIT license.
