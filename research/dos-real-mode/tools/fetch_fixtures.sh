#!/bin/bash
# Fetch the independently authored E041 MZ fixtures at a pinned commit, regenerate them from
# their generator, and require byte identity with the recorded SHA-256 values.
# Usage: fetch_fixtures.sh <output-dir>
set -euo pipefail
OUT="$1"
COMMIT=895f19eefda1943b280c5baa65a2b237948625d1
BASE="https://raw.githubusercontent.com/diegoami/goal2-archaeology/$COMMIT/experiments/E041-ghidra-12-2/fixtures"
mkdir -p "$OUT/tracked" "$OUT/regenerated"
curl -sSf -o "$OUT/make_fixtures.py" "$BASE/make_fixtures.py"
for fx in relative-branches segment-start; do
  mkdir -p "$OUT/tracked/$fx"
  for f in fixture.mz branch-census.tsv routines.tsv probes.tsv manifest.json; do
    curl -sSf -o "$OUT/tracked/$fx/$f" "$BASE/mz/$fx/$f"
  done
done
python3 -I "$OUT/make_fixtures.py" --output "$OUT/regenerated"
sha256sum -c - <<SUMS
303270ccb55b008762bb652d5213bf4ffe4bd40e1b87e6349ad967962802d651  $OUT/tracked/relative-branches/fixture.mz
9420af187b2d5132718be0913e383db478a7b357ce218cb408948da4241543c6  $OUT/tracked/segment-start/fixture.mz
303270ccb55b008762bb652d5213bf4ffe4bd40e1b87e6349ad967962802d651  $OUT/regenerated/relative-branches/fixture.mz
9420af187b2d5132718be0913e383db478a7b357ce218cb408948da4241543c6  $OUT/regenerated/segment-start/fixture.mz
SUMS
