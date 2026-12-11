# Arden

Arden shows step by step how a deterministic finite automaton (DFA) is converted into a regular expression
with Arden's lemma: every state gets an unknown regular expression, the transitions yield a system of
equations, and the unknowns are eliminated one at a time.  The method is explained in Section 4.6 of the lecture notes and in the
notebook `Python/Chapter-04-05/05-DFA-2-RegExp-Arden.ipynb`; the simulator DFA2RegExp shows the method of
Section 4.5 for the same problem.

The simulator can also be used in the browser without any installation:
https://karlstroetmann.github.io/Formal-Languages/Arden/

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
Arden
```

It opens a page in your web browser.  The program keeps running in the terminal until you press `Ctrl-C`.

- `n` specifies the states `0`, ..., `n` of the DFA and `transitions` the number of its transitions.
- `Create` creates a random DFA.  The left side shows its graph, the right side the regular expression
  `r(F) ≐ X_0` that has to be computed.  `X_p` is the unknown of the state `p`: it stands for a regular
  expression that describes the strings that take the DFA from `p` into an accepting state.
- `Step` (or the space bar) carries out the next step.  The status line tells what the next step does.
  1. First, the equation of every state `p` is set up: `X_p ≐ c_1 ⋅ X_δ(p, c_1) + ... + c_k ⋅ X_δ(p, c_k) + ε`,
     where `c_1`, ..., `c_k` are the characters for which `δ(p, c)` is defined and the summand `ε` is only
     present if `p` is accepting.  If several characters lead to the same state, their terms are collected.
  2. Then the unknowns other than `X_0` are eliminated one at a time.  If `X_p` occurs on the right-hand side
     of its own equation `X_p ≐ r ⋅ X_p + s`, Arden's lemma turns it into `X_p ≐ r* ⋅ s`.  Then `X_p` is
     substituted in every other equation that contains it.  The results are multiplied out with law (h), the
     terms of every unknown are collected with law (g), and the coefficients are simplified one law at a time.
  3. Finally, Arden's lemma solves the equation of `X_0`, whose solution is `r(F)`.

  Every row names its justification: the transitions, the law that was applied, Arden's lemma, or the equation
  that was substituted.  As in the lecture notes, `r ≐ s` means that the regular expressions `r` and `s` describe
  the same language.  The parts that a step replaces are shown in red, the parts that it creates in blue.
- The next unknown to be eliminated is one with the least cost `n_in ⋅ n_out`: `X_p` occurs in `n_in` other
  equations and the equation of `X_p` contains `n_out` other unknowns, so its elimination adds `n_out` terms to
  each of `n_in` equations.  The line that eliminates an unknown lists the costs of all candidates.  An
  unknown that occurs in no other equation, e.g. that of a state that cannot be reached, is dropped.
- Below the graph, the box *Current equations* shows the system of equations after the last step.
- `Next` (or Shift and the space bar) carries out all steps of the current line at once, until the line shows
  its final equation.
- `Back` (or the backspace key) undoes the last step.
- `Previous` (or Shift and the backspace key) undoes the steps back to the end of the previous line, so that
  it undoes what `Next` has done.  In the middle of a line, it undoes the steps of this line that are done.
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
  characters letters or digits; the transition function need not be total.  `Apply` reads the edited DFA: if
  it is correct, its graph is shown and the computation starts again for it; otherwise, the line with the
  error is selected.  `Cancel` closes the editor and keeps the DFA.
- The page accepts the URL parameters `n`, `transitions`, `seed`, and `step`, e.g.
  `?n=2&transitions=5&seed=9&step=16`.  They recreate the DFA determined by the seed and carry out the given
  number of steps, so that a particular example can be shown again.

The modules `dfa.py`, `notation.py`, and `simplify.py` are the same as in DFA2RegExp, and `regexp.py` differs
only in the unknowns `X_p`, which replace the symbols `r^(k)(p, q)`.  The module `derivation.py` computes the
steps.

The program uses [KaTeX](https://katex.org) to typeset the formulas.  KaTeX is included in the directory
`arden/static/katex` and is distributed under the MIT license.
