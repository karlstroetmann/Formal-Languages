# Changes that are missing in the book versions

A change of the lecture notes is only built into the online version `formal-languages.pdf`.  This file lists the
changes that still have to be transferred to the book versions.  All versions are built from the same source, so
transferring a change means rebuilding the version (see "Building" in `CLAUDE.md`) and checking the points listed
with the change.

## State of the versions

| Version         | File                              | Built      | Pages | Missing changes |
|:----------------|:----------------------------------|:-----------|------:|:----------------|
| Print (KDP)     | `formal-languages-print.pdf`      | 2026-12-09 |   321 | 1               |
| Hardcover (KDP) | `formal-languages-hardcover.pdf`  | 2026-12-09 |   321 | 1               |
| E-book, PDF     | `formal-languages-ebook.pdf`      | 2026-12-09 |   313 | 1               |
| E-book, EPUB    | `epub/formal-languages-ebook.epub`| 2026-12-09 |     – | 1               |

After a version has been rebuilt, update its row.  A change is deleted from the list below as soon as no version is
missing it.

## Changes

### 1. Section 4.6 on Arden's lemma (2026-12-11, simplified to complete DFAs on the same day)

What has changed:

- `finite-state-machines.tex`: new Section 4.6 "From DFAs to Regular Expressions via Arden's Lemma" with one theorem,
  two exercises, and four figures; a new question in "Check Your Understanding"; "In this last section" at the
  beginning of Section 4.5 is now "In this section"; the proposition on complete DFAs in Section 4.1 has got the label
  `proposition:complete`.
- `Abbildungen/divisible-by-3.pdf`: new figure.  It is a vector graphic, so `print-images.py` need not be run for it.
- `cs.bib`: new entry `arden:1961`, so every version needs `bibtex`.

What has to be checked:

- Print and hardcover: the book grows from 321 to about 329 pages (measured before the simplification, which did not
  change the number of pages of the online version).  Therefore, the width of the spine has to be computed again for the
  covers.
- All numbers after the new section have changed: "Reachable States" is now Section 4.7, "Minimization of Finite State
  Machines" is Section 4.8, and the later theorems, exercises, and figures of chapter 4 are renumbered, too.
- `description.txt` says that the book has 39 exercises.  There are 35 numbered exercises now (33 before this change).

Test builds of the print version and of the EPUB before the simplification had no errors, and `epubcheck` reported
none.  The page breaks of the print version and the EPUB in Kindle Previewer have not been checked.
