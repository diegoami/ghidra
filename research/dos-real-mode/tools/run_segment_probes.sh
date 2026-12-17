#!/bin/bash
# Loader-only (no analysis) block tables for the make_segment_fixtures.py cases.
# Usage: run_segment_probes.sh <ghidra-install-dir> <segment-fixtures-dir> <out-dir>
set -euo pipefail
GH="$1"; FIX="$2"; OUT="$3"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$OUT"
for mzf in "$FIX"/*.mz; do
  name=$(basename "$mzf" .mz); proj=$(mktemp -d)
  "$GH/support/analyzeHeadless" "$proj" seg -import "$mzf" -loader MzLoader \
    -processor 'x86:LE:16:Real Mode' -noanalysis -scriptPath "$HERE/ghidra_scripts" \
    -postScript ProbeLoad.java "$OUT/$name.load.tsv" -deleteProject > "$OUT/$name.log" 2>&1
  rm -rf "$proj"
done
python3 -I "$HERE/tools/check_segment_fixtures.py" "$FIX/expected.tsv" "$OUT" "$(basename "$OUT")"
