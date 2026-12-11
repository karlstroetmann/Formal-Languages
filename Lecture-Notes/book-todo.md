# Changes that are missing in the book versions

A change of the lecture notes is only built into the online version `formal-languages.pdf`.  This file lists the
changes that still have to be transferred to the book versions.  All versions are built from the same source, so
transferring a change means rebuilding the version (see "Building" in `CLAUDE.md`) and checking the points listed
with the change.

## State of the versions

| Version         | File                              | Built      | Pages | Missing changes |
|:----------------|:----------------------------------|:-----------|------:|:----------------|
| Print (KDP)     | `formal-languages-print.pdf`      | 2026-12-09 |   321 | 2               |
| Hardcover (KDP) | `formal-languages-hardcover.pdf`  | 2026-12-09 |   321 | 2               |
| E-book, PDF     | `formal-languages-ebook.pdf`      | 2026-12-09 |   313 | 2               |
| E-book, EPUB    | `epub/formal-languages-ebook.epub`| 2026-12-09 |     – | 2               |

After a version has been rebuilt, update its row.  A change is deleted from the list below as soon as no version is
missing it.

## Changes

### 1. Section 4.6 on Arden's lemma (2026-12-11, simplified to complete DFAs, example changed to the characters `a` and `b`, lemma formulated for regular expressions, and its proof expanded on the same day)

What has changed:

- `finite-state-machines.tex`: new Section 4.6 "From DFAs to Regular Expressions via Arden's Lemma" with one theorem,
  two exercises, and four figures; a new question in "Check Your Understanding"; "In this last section" at the
  beginning of Section 4.5 is now "In this section"; the proposition on complete DFAs in Section 4.1 has got the label
  `proposition:complete`.
- `Abbildungen/divisible-by-3.pdf`: new figure.  It is a vector graphic, so `print-images.py` need not be run for it.
- `cs.bib`: new entry `arden:1961`, so every version needs `bibtex`.

What has to be checked:

- Print and hardcover: the book grows from 321 to about 330 pages (329 were measured before the simplification, and the
  expanded proof has made the online version one page longer).  Therefore, the width of the spine has to be computed again for the
  covers.
- All numbers after the new section have changed: "Reachable States" is now Section 4.7, "Minimization of Finite State
  Machines" is Section 4.8, and the later theorems, exercises, and figures of chapter 4 are renumbered, too.
- `description.txt` says that the book has 39 exercises.  There are 35 numbered exercises now (33 before this change).

Test builds of the print version and of the EPUB before the simplification had no errors, and `epubcheck` reported
none.  The page breaks of the print version and the EPUB in Kindle Previewer have not been checked.

### 2. Typewriter text in Latin Modern Mono (2026-12-11)

What has changed:

- `formal-languages.tex`, section "Fonts": `\texttt`, `\mathtt`, and `\verb` use Latin Modern Mono, scaled by 1.18,
  instead of Atkinson Hyperlegible Mono, so that single characters like `a` and `b` can be distinguished from the text.
  Listings keep Atkinson Hyperlegible Mono (`\listingfont`).  The EPUB keeps its fonts, since tex4ht does not load them,
  but the macros `\monorightarrow` and `\monomath` for →, δ, Σ, 𝜀, and ⋅ now use the new macro `\iftypewriter`.

- `finite-state-machines.tex`, `pytunia.tex`, `scanners.tex`: the operators `%`, `/`, and `//` and the symbol `$` in
  formulas are written with `\texttt`, since `\mathtt` only affects letters and digits.

What has to be checked:

- Print, hardcover, and e-book PDF: no overfull lines and no bad page breaks.  In the online version, the number of pages
  did not change, but a few lines moved to another page in chapters 7 to 11.
- EPUB: the symbols →, δ, Σ, 𝜀, and ⋅ in listings and in typewriter text.
