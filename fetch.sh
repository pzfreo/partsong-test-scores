#!/usr/bin/env bash
# Downloads each score's PDF and MusicXML from CPDL into scores/<id>-<slug>/
set -euo pipefail
cd "$(dirname "$0")"
BASE="https://www.cpdl.org/wiki/images"
tail -n +2 manifest.tsv | while IFS=$'\t' read -r id slug title composer voicing acc no editor lic pages pdf mxl notes; do
  dir="scores/${id}-${slug}"
  mkdir -p "$dir/photos"
  for pair in "pdf:$pdf" "mxl:$mxl"; do
    ext="${pair%%:*}"; path="${pair#*:}"; out="$dir/score.$ext"
    if [ -s "$out" ]; then echo "skip  $out"; continue; fi
    echo "fetch $out"
    curl -fsSL --retry 3 -A "partsong-test-scores/1.0" -o "$out" "$BASE/$path"
    sleep 1   # be polite to CPDL
  done
  licence="$lic"
  if [ "$lic" = "CPDL" ]; then
    licence="CPDL copyright licence (https://www.cpdl.org/wiki/index.php/ChoralWiki:CPDL)"
  fi
  printf '%s - %s\nVoicing: %s; accompaniment: %s\nEdition: CPDL #%s, edited by %s\nLicence: %s\nSource: Choral Public Domain Library, https://www.cpdl.org\nPages: %s\nNotes: %s\n' \
    "$title" "$composer" "$voicing" "$acc" "$no" "$editor" "$licence" "$pages" "$notes" > "$dir/SOURCE.txt"
done
echo "Done. Put your photos in scores/*/photos/ (e.g. page-01.jpg)."
