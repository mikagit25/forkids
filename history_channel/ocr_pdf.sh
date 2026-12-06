#!/bin/bash
# OCR scanned PDFs (declassified files): page images (150 dpi PNG, for the video) + text per page and in one file.
#   bash heavy.sh "ocr <name>" bash ocr_pdf.sh <pdf> <out_dir>
set -e
pdf=$1; out=$2; mkdir -p "$out/pages"
base=$(basename "$pdf" .pdf)
pdftoppm -r 150 -png "$pdf" "$out/pages/$base"
: > "$out/$base.txt"
for p in "$out"/pages/"$base"-*.png; do
  n=$(basename "$p" .png | sed 's/.*-//')
  echo "===== page $n =====" >> "$out/$base.txt"
  tesseract "$p" - -l eng --psm 3 2>/dev/null >> "$out/$base.txt"
done
echo "done $out/$base.txt ($(wc -w < "$out/$base.txt") words)"
