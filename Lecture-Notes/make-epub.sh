#!/bin/zsh
# Builds the EPUB version of the notes for Kindle (KDP), formal-languages-ebook.epub:
#   conda activate fl && ./make-epub.sh
# tex4ebook writes about 60 files of its own, so it works in a copy of this directory
# outside of iCloud, and only the EPUB is copied back.  The copy is kept, so that minted
# and the conversion of the figures do not start from scratch the next time.  The settings
# are in formal-languages-ebook.cfg (LaTeX) and formal-languages-ebook.mk4 (build steps).
set -e
here="${0:A:h}"
build="${TMPDIR:-/tmp}/formal-languages-epub"
mkdir -p "$build"
# The outputs of the PDF versions stay behind; formal-languages-ebook.tex also makes a PDF,
# whose .aux and .idx would confuse tex4ebook.
rsync -a --exclude '*.pdf' --exclude '*.aux' --exclude '*.bbl' --exclude '*.blg' \
  --exclude '*.idx' --exclude '*.ind' --exclude '*.ilg' --exclude '*.toc' --exclude '*.out' \
  --exclude '*.log' --exclude '*.epub' --exclude '_minted*' --exclude '_region_*' --exclude '.mypy_cache' \
  --exclude 'print/' "$here/" "$build/"
rsync -a "$here/Abbildungen/" "$build/Abbildungen/"
cd "$build"
tex4ebook -s -f epub3 -c formal-languages-ebook.cfg formal-languages-ebook.tex
cp formal-languages-ebook.epub "$here/"
echo "Written: $here/formal-languages-ebook.epub"
