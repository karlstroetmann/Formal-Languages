# MinimizeDFA

MinimizeDFA shows step by step how a DFA `F` is minimized, as described in Section 4.7 of the lecture
notes and in the notebook `Python/Chapter-04-05/08-Minimize-Table.ipynb`.

The simulator can also be used in the browser without any installation:
https://karlstroetmann.github.io/Formal-Languages/MinimizeDFA/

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
MinimizeDFA
```

It opens a page in your web browser.  The program keeps running in the terminal until you press `Ctrl-C`.

The left side shows the DFA `F` and, below it, the graph of the minimal DFA `Min(F)`, which appears while
its states and transitions are computed.  The right side shows the computation.

- `Create` creates a random complete DFA with the given number of `states` `q0, q1, ...`, the start state
  `q0`, and the alphabet `{a, b}`.  `states of Min(F)` specifies the number of states of the minimal DFA,
  and `unreachable` the number of states that cannot be reached from the start state.
- `Open` reads a DFA in the notation of the notebooks (see `Edit`) from a file.  If the DFA has an error,
  the editor shows it with the line of the error selected.
- `Save` writes the DFA in the notation of the notebooks to a file, whose name ends with `.py`: the text in
  the editor if it is open, and the DFA shown otherwise.  Browsers that can show a dialog for saving files,
  like Chrome, ask for the file; other browsers download it.
- `Edit` replaces the graph of the DFA by an editor that contains the DFA in the notation of the
  notebooks, e.g.

  ```
  delta = { ('q0', 'a'): 'q1', ('q0', 'b'): 'q2',
            ('q1', 'a'): 'q3', ('q1', 'b'): 'q3',
            ('q2', 'a'): 'q4', ('q2', 'b'): 'q4',
            ('q3', 'a'): 'q1', ('q3', 'b'): 'q1',
            ('q4', 'a'): 'q2', ('q4', 'b'): 'q2'
          }
  F = {'q0', 'q1', 'q2', 'q3', 'q4'}, {'a', 'b'}, delta, 'q0', {'q3', 'q4'}
  ```

  This is the DFA of the example in the lecture notes.  `F` is the tuple `Q, Σ, delta, q0, A` of the
  states, the alphabet, the transition function, the start state, and the accepting states.  The text is
  not executed: it may only consist of assignments whose values are built from integers, strings, tuples,
  sets, dictionaries, `set()`, and names assigned before, and it must define exactly one such tuple.  The
  states are integers or names like `'q0'`, at most 12 of them, and the alphabet consists of at most 6
  letters or digits.  The transition function may be incomplete.  `Apply` reads the edited DFA: if it is
  correct, its graph is shown and the computation starts again for it; otherwise, the line with the error
  is selected.  `Cancel` closes the editor and keeps the DFA.
- `Step` (or the space bar) carries out the next step:
  1. If the DFA is incomplete, the first step adds a trap state, which is not accepting and is never left,
     and lets the missing transitions lead to it.
  2. The fixpoint iteration `R0 = {q0}, R1, ...` computes the states that can be reached from the start
     state.  The next step removes the other states, if there are any.
  3. Step 1 of the separation separates every accepting state from every other state.  Step `k + 1`
     separates the pairs `⟨p, q⟩` for which there is a character `c` such that the pair
     `⟨δ(p, c), δ(q, c)⟩` has been separated in one of the steps `1, ..., k`.  As in the lecture notes, every
     step ends with a table that contains the number of the step in which a pair has been separated.  The
     first step that separates no pair shows for every remaining pair why it cannot be separated and marks
     it with `∼` in the final table.
  4. The last steps compute the equivalence classes, which are the states of `Min(F)`, the transition
     function `Δ`, the start state, and the accepting states of `Min(F)`.

  If the switch `micro steps` is on, the steps are divided into micro steps: every set `Ri`, every pair
  that is separated, every remaining pair, every equivalence class, and the transitions of every
  equivalence class form a micro step of their own.  The switch can be changed at any time.

  The graphs and the tables show the states and pairs that the current step starts from in yellow and the
  states, transitions, and pairs that it reaches in blue.
- `Back` (or the backspace key) undoes the last step, or the last micro step if the switch `micro steps`
  is on.
- `Reset` undoes all steps, so that the computation for the same DFA starts again.
- The line between the two panes can be dragged to change their widths; a double click on it restores
  the original widths.  The browser remembers the widths.

The page can also be opened with parameters, e.g.
`http://127.0.0.1:8000/?n=6&minimal=3&unreachable=1&seed=7&micro=1&step=10`: then it creates the DFA
that the seed determines and carries out the given number of steps, which are micro steps if `micro` is
`1`.  The options `--port` and `--no-browser` of the command `MinimizeDFA` choose the port of the web
server and keep it from opening the browser.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`minimizedfa/static/katex` and is distributed under the MIT license.
