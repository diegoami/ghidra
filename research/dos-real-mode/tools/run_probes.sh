#!/bin/bash
# Fresh stock imports with default loader and analysis options; no project setup script.
# Usage: run_probes.sh <ghidra-install-dir> <fixtures-dir from fetch_fixtures.sh> <out-dir>
# Requires JAVA_HOME (or PATH) to select the JDK that the Ghidra build requires.
set -euo pipefail
GH="$1"; FIX="$2/tracked"; OUT="$3"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPTS="$HERE/ghidra_scripts"
mkdir -p "$OUT"
run() {  # <project-name> <log> <analyzeHeadless args...>
  local proj; proj=$(mktemp -d)
  "$GH/support/analyzeHeadless" "$proj" "$1" "${@:3}" -scriptPath "$SCRIPTS" \
    -deleteProject -max-cpu 2 > "$2" 2>&1
  rm -rf "$proj"
}
for fx in relative-branches segment-start; do
  for force in false true; do
    tag="$fx-force_$force"
    run probe "$OUT/$tag.log" -import "$FIX/$fx/fixture.mz" \
      -loader MzLoader -processor 'x86:LE:16:Real Mode' \
      -preScript ProbeLoad.java "$OUT/$tag.load.tsv" \
      -postScript ProbeAnalysis.java "$FIX/$fx/branch-census.tsv" "$FIX/$fx/routines.tsv" \
        "$OUT/$tag.analysis.tsv" "$force"
  done
done
python3 -I "$HERE/tools/make_opcode_fixture.py" "$OUT/opcodes.bin"
for mode in "Real Mode:1800" "Protected Mode:1000"; do
  lang="${mode%%:*}"; seg="${mode#*:}"; tag="opcodes-${lang// /-}"
  run opcodes "$OUT/$tag.log" -import "$OUT/opcodes.bin" -loader BinaryLoader \
    -loader-baseAddr "$seg:0000" -processor "x86:LE:16:$lang" -noanalysis \
    -postScript ProbeOpcodes.java "$seg"
  { printf 'address\tinstruction\tflows\n'; grep -o 'OPC.*' "$OUT/$tag.log" | sed 's/^OPC\t//; s/ *(GhidraScript) *$//'; } > "$OUT/$tag.tsv"
done
rm -f "$OUT/opcodes.bin"
