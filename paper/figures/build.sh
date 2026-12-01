#!/bin/bash
# Render the HTML figure sources to cropped vector PDFs: bash paper/figures/build.sh
set -euo pipefail
cd "$(dirname "$0")"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for f in src/*.html; do
  name=$(basename "$f" .html)
  "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf-no-header \
    --print-to-pdf="$PWD/$name.raw.pdf" "file://$PWD/$f" 2>/dev/null
  pdfcrop --margins 1 "$name.raw.pdf" "$name.pdf" >/dev/null
  rm "$name.raw.pdf"
  echo "built $name.pdf"
done
