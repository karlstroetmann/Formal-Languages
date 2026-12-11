# Lecture notes "Formal Languages and Their Applications"

## Before anything else

Activate the conda environment `fl` before running anything:  Every shell command starts with
`conda activate fl && ...`, since each command runs in a new shell.  `conda activate` keeps the environment
at the place of `base` in the `PATH`, behind the directories that `~/.zshrc` puts first (`~/.local/bin`,
`~/.pixi/bin`), so a `python` in one of them wins over the environment's.  For this reason, the link
`~/.local/bin/python` to Homebrew's Python, which lacks the required packages, was removed.  If in doubt, check
with `which python`.  `conda run -n fl python` does not avoid the problem.

If this directory contains a file `todo.md`, carry out its tasks before doing anything else, even before
answering the first request of a session, and report what was done.  The tasks are meant for every computer
on which the notes are built, and each of them checks first whether it is needed.  Hence `todo.md` stays in
this directory until the author says that it is done everywhere.  It reaches the other computers through
iCloud and is not committed.

## Building

```
pdflatex -shell-escape formal-languages.tex
```

- `-shell-escape` is required: `minted` calls `pygmentize`, and `imakeidx` runs `makeindex` automatically.
- Run it 2–3 times so that references, the index, and the list of notation settle.  A clean build has
  0 errors and no "multiply defined" or "undefined reference" warnings.
- The bibliography needs `bibtex formal-languages` only when `cs.bib` or the `\cite`s change.
- The tracked build output `formal-languages.idx` is committed together with source changes.  iCloud once
  emptied it right after a build, so check `git status` after building.
- The PDF is not tracked, since every version would stay in the history.  It is published as the asset of
  the GitHub release `lecture-notes`: `gh release upload lecture-notes formal-languages.pdf --clobber`.
  Keep the images small (about 200 dpi at the printed width), since the PDF contains all of them.
- After a change of the notes, build only `formal-languages.pdf`, neither the book versions (print, hardcover) nor
  the e-book (PDF, EPUB), not even as a test.  Instead, add the change to `book-todo.md`, which lists the changes that
  still have to be transferred to these versions and what has to be checked then.  The versions are only rebuilt when
  the author asks for it; afterwards, update `book-todo.md`.
- The print version for KDP is built from the same source:  `pdflatex -shell-escape formal-languages-print.tex`
  and `bibtex formal-languages-print`, run 2–3 times like the online version.  `formal-languages-print.tex` only
  defines `\printversion` and reads `formal-languages.tex`, where `\ifprintversion` selects the settings that
  differ.  The print version reads the chapters with `\input` instead of `\include`, so that it does not
  overwrite the chapter aux files of the online version.
- The print version has an inner margin of 2.5cm and an outer margin of 1.5cm, since KDP needs 0.625in of
  empty paper at the gutter and the line numbers of some listings stand 0.65cm left of the text block.
- The hardcover version for KDP (`formal-languages-hardcover.tex`, built like the print version) is the print
  version on 8.25in x 11in, since KDP prints no hardcovers in A4, with the hardcover's ISBN.  The text block
  keeps its size, so its pages break exactly as in the print version; only the top and bottom margins shrink.
  `\ifhardcoverversion` selects its settings.
- The Kindle e-book (no ISBN needed) is the EPUB built by `epub/make-epub.sh` (in `fl`, about 75 seconds),
  which writes `epub/formal-languages-ebook.epub`.  All files of the e-book are in `epub/`:  tex4ebook
  converts `formal-languages-ebook.tex` with formulas as MathML; `formal-languages-ebook.cfg` holds the LaTeX
  settings for tex4ht, `formal-languages-ebook.mk4` the build steps and the repairs of tex4ht's output (each
  one explained there).  The script builds in a copy of the notes in `$TMPDIR/formal-languages-epub`, since
  tex4ebook writes about 60 files of its own, and copies the three files next to the chapters there.  Check
  the result with `epubcheck epub/formal-languages-ebook.epub` (0 errors) and Kindle Previewer
  (`KindlePreviewer4CLI formal-languages-ebook.epub --convert --output DIR`, about 10 minutes;
  `DIR/Summary_Log.csv` must show 0 errors and Enhanced Typesetting "Supported").  As a PDF, the e-book
  (margins of the online version, no ISBN) is built in this directory with
  `pdflatex -shell-escape epub/formal-languages-ebook.tex` and `bibtex formal-languages-ebook`.
- Things that break the EPUB but not the PDF:  a sub- or superscript without braces around a command
  (`L_\mathbb{N}`, write `L_{\mathbb{N}}`); a formula `\( {}_G \)` (write `${}_G$`); a `\label` after a
  listing with line numbers, which needs `\phantomsection` before it.  In the EPUB, "Figure~\ref{x} on
  page \pageref{x}" loses "on page ...", and any other "on page \pageref{x}" becomes "in Section ...".
- KDP asks for images of 300 dpi.  Before building the print version, run `python Abbildungen/print-images.py`
  in this directory:  it writes 300 dpi copies of the raster images to `print/` (not tracked), and the print
  version's `\includegraphics` takes a copy from there if it exists.  Run it again after adding or changing an
  image.
- The figures drawn with Graphviz are rebuilt with `Abbildungen/dot-figures.sh [NAME ...]`.  Their `.dot`
  files must name the font `Atkinson Hyperlegible Next`, since TeX Live 2026 only ships this version; for an
  unknown font name, Graphviz silently uses a substitute (check with `pdffonts`).

## Structure

- `formal-languages.tex` is the main file: preamble (grouped by purpose, `hyperref`/`glossaries` last),
  then the `\include`d chapters.  Figures are included as `\includegraphics{Abbildungen/...}`.
- `preface.tex` holds the preface, which comes before the table of contents.
- Chapter order: introduction, regular-expressions, scanners, finite-state-machines, regular-languages,
  context-free-languages, larkita, larkita-interpreter (chapter 8), earley-parser, shift-reduce-parser +
  lr-parser (chapter 10), larkita-lalr, pytunia, compiler + compiler-2 (chapter 13).
- `notation.tex` holds the entries of the *List of Notation* (package `glossaries`).
- The Python notebooks live in `../Python/Chapter-NN/`, numbered like the chapters
  (`Chapter-04-05` covers chapters 4 and 5).  They run in the conda environment `fl` (see "Before
  anything else"), e.g. `jupyter nbconvert --to notebook --execute --output /tmp/out.ipynb X.ipynb`.
- Type checking of notebooks: all notebooks use basedpyright (`basedpyright X.ipynb` in `fl`; live in
  JupyterLab via jupyterlab-lsp).
  The settings are in `../Python/pyrightconfig.json` (mode "standard"; the default mode warns about every
  unused return value, e.g. of `outfile.write`; `extraPaths` names the Larkita checkout, because basedpyright
  cannot follow the import hook of its editable install).  JupyterLab is started in `../Python`, so the language
  server finds this file.  Recursive types are written as `type X = ...`; no forward declarations are
  needed.  The author does not want `# type: ignore` or other suppressions; errors are fixed by declarations:
  - basedpyright cannot follow `%run`.  After a `%run X.ipynb`, a cell `if TYPE_CHECKING:` declares the
    functions, classes, types, and variables that the notebook uses from `X` (never executed).
    `python3 ../Python/check_declarations.py` checks that these declarations agree with the definitions.
  - Methods that are defined in later cells are added to their class by the decorator `@method_of(Class)`,
    which every notebook that needs it defines.  They are declared in the class body with the body `...`, so
    that the checker knows them.  The checker does not compare the implementation with the declaration; the
    author accepts this for the sake of readability.
  - The type aliases of chapters 4 and 5 have one meaning in all notebooks (`State`, `Char`, `Delta`, `NFA`,
    `TransRel`, `DFA`, `RegExp` with `int` for the empty language, since the checker widens `Literal[0]`).
  - Bugs and limits of basedpyright: after `x += ...` in a later cell, `x` counts as unbound, so write
    `x = x + ...`; cells starting with a cell magic like `%%time` are skipped entirely.

## Conventions

- New notions are introduced as `\blue{term}` followed by `\index{term}`.  Index entries that start with a
  formatting command need a sort key, e.g. `\index{DFA@\simtextsc{Dfa}}`.  Use singular forms and English.
- Notation gets an entry in `notation.tex` plus `\glsadd{key}` at the place where it is defined
  (`\glsadd` prints nothing).
- `\simtextsc{...}` fakes small caps (the font Atkinson Hyperlegible has none).
- Characters of an alphabet, strings, and code in the text are set with `\texttt` (in formulas also `\mathtt`).  Both use
  Latin Modern Mono, like the labels of the figures, since the letters of Atkinson Hyperlegible Mono look almost like
  those of the main font.  Only listings use Atkinson Hyperlegible Mono (`\listingfont` in the preamble).
  `\mathtt` only affects letters and digits, so symbols in formulas need `\texttt`, e.g. `$a \;\texttt{\%}\; b$`.
- Equations between regular expressions, including those with unknowns, are written with `\doteq`, both in the notes and in
  the notebooks.  The sign `=` is only used for languages and strings and for naming an expression ("where $r = \texttt{b}$").
- Tokens of a grammar are quoted: `lr-parser.tex` and `larkita-lalr.tex` use single quotes (`\aquoted`,
  `\saquoted`), the rest of the notes double quotes (`\quoted`, `\squoted`).  The end marker `$` is not a
  literal of the grammar and is never quoted, neither in the text nor in the figures nor in the List of
  Notation.
- Chapter 10 writes SLR and LR in plain capitals.
- Action names of shift-reduce parsers are set as `\texttt{shift}`, `\texttt{reduce}`, `\texttt{accept}`, and
  `\texttt{error}`.  "Extended marked rule" is abbreviated "e.m.r.", written `e.m.r.\@` before a blank or a
  brace, since the notes do not use `\frenchspacing`.
- Code listings use `minted`.  Listings that show notebook code must match the notebook
  (`../Python/Chapter-13/Compiler.ipynb` for chapter 13).
- Larkita grammars (Larkita 0.7.0 or newer) end every rule, terminal definition, and directive with `;`.  A
  statement on one line has the `;` directly after its last token (`expr: NUMBER;`, `%ignore WS;`); a rule that
  spans several lines has the `;` on a line of its own, in the column of the `|`.  When the text refers to a
  rule by its lines, the range includes the line of the `;`.  In the text, complete statements keep their `;`,
  while fragments that the text calls alternatives (e.g. `expr: product`) have none.
- In the grammars of chapter 13 (`compiler.lark` and the solution `Exercises/compiler-for.lark`), the aliases
  stand at the end of their lines, aligned in columns.  The short names `stmnt`, `stmnts`, `decls`, and `params`
  keep the listings narrow enough for `\small`.  The author wants all aliases of a grammar written the same way:
  If a line ever gets too wide, every alias moves to a line of its own (`->` and everything after it, aligned
  with the first symbol of the alternative), not just the one that is too wide.
- Listings are set in `\small` (or larger), never in `\footnotesize`.  A listing that is too wide is fixed by
  breaking its lines, smaller margins, or `gobble`, not by a smaller font.
- Grammars for Larkita are set with the Pygments lexers in `larkita_lexer.py`:
  `{larkita_lexer.py:LarkitaLexer}` for a grammar on its own (it switches to Python after a closing `"""`),
  `{larkita_lexer.py:PythonLarkitaLexer}` for Python code whose raw strings `r"""..."""` are grammars.
  minted only loads a custom lexer whose SHA-256 hash is listed in `~/.latexminted_config`, otherwise the
  build fails:  `{"custom_lexers": {"larkita_lexer.py": ["<shasum -a 256 larkita_lexer.py>"]}}`.
  Larkita's tutorial uses an identical copy of the lexer.  After a change of the lexer, update the hash
  (list both hashes while the copies differ) and delete `_minted`, since minted's cache
  does not notice changes of a lexer.
- Assembler listings (chapters 12 and 13) use `{pytunia_lexer.py:PytuniaLexer}`: Pygments' Jasmin lexer
  extended by Pytunia's types in Java notation (`java.lang.String[]`, `max(int, int) int`).  Its hash is
  listed in `~/.latexminted_config` as well; the same rules apply after a change.  Pytunia (0.5 or newer)
  ships the identical class as the Pygments plugin `pytunia` (`pytunia/pygments_lexer.py`), which the
  notebooks use via `Code(filename=..., language='pytunia')`; keep both copies of the class identical.
- The notebooks keep their grammars in `.lark` files next to them (chapter 13: `compiler.lark`, containing the
  grammar rules followed by the lexical definitions), display them with `Code(filename=..., language='larkita')`,
  and load them with `Larkita.open`.  Listings of these grammars show the contents of the files, so line numbers
  in the text count from the first line of the file.
- Solutions of exercises are never committed, since the students see the repository.  The solution of the
  exercise on the `for` loop of `C` at the end of chapter 13 (`Compiler-For.ipynb`, `compiler-for.lark`, and
  its example programs) lives in the directory `../Python/Chapter-13/Exercises/`, which `.gitignore` excludes
  and which reaches the other computers through iCloud.
- Inline code with spaces (`\texttt`, `\mytt`, `\verb`) can be broken across two lines.  The author wants
  such code displayed on a line of its own (`\\[0.2cm]` `\hspace*{1.3cm}` ... `\\[0.2cm]`).
- The page layout is A4 with a 17cm text block.  The author does not want text or fonts to become smaller.

## Pitfalls

- `minted` listings that are too wide do not produce "Overfull \hbox" warnings; check the PDF itself.
- The login shell is zsh: unquoted `$VAR` lists are not word-split, and `set -- $x` does not split.

## Working with the author

- Ask before changes whose outcome is a matter of taste or content; the author prefers to be asked when
  in doubt.
- Commit and push only after the author has agreed.
- Commits go directly to `master`:  The author does not want branches or pull requests.
