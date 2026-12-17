#!/usr/bin/env python3
"""Compare ProbeLoad block tables with make_segment_fixtures.py expectations.

Usage: check_segment_fixtures.py <expected.tsv> <results-dir> [<label>]
Each <results-dir>/<case>.load.tsv must come from ProbeLoad.  Listing frame F is loaded at
F + 0x1000.  The case is correct when the block holding the segment's first own byte starts
exactly there and the bytes below it (if any) belong to the preceding block.
Prints one TSV row per case.
"""
import csv
import sys
from pathlib import Path

LOAD = 0x1000


def main():
    expected = list(csv.DictReader(open(sys.argv[1]), delimiter='\t'))
    results = Path(sys.argv[2])
    label = sys.argv[3] if len(sys.argv) > 3 else results.name
    print('build\tcase\texpected_block_start\tobserved_block_start\tverdict')
    for row in expected:
        frame = int(row['frame'], 16)
        first = int(row['first_own_offset'], 16)
        own = ((frame + LOAD) << 4) + first
        blocks = [b for b in csv.DictReader(open(results / f"{row['case']}.load.tsv"),
                                            delimiter='\t') if b['block'] != 'HEADER']
        holder = next((b for b in blocks
                       if int(b['linear_start'], 16) <= own <= int(b['linear_end'], 16)), None)
        observed = holder['start'] if holder else '-'
        ok = holder is not None and int(holder['linear_start'], 16) == own
        print(f"{label}\t{row['case']}\t{frame + LOAD:04x}:{first:04x}\t{observed}\t"
              f"{'correct' if ok else 'WRONG'}")


if __name__ == '__main__':
    main()
