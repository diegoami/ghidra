# DOS real-mode analysis defects: baseline

Fork-only research record for `diegoami/ghidra`. This directory is not part of any proposed
upstream change. It holds a reproduction harness, its text results and the baseline that later
fix work is measured against. It contains no game executable, no game bytes and no private
analysis database.

Recorded 2026-12-17. Tracking issues in this fork: diegoami/ghidra#3 (baseline), diegoami/ghidra#1
(rel16 targets and the GP-5427 regression), diegoami/ghidra#2 (MZ segment start). The texts they
were filed from are in `issue-drafts/`.

## Summary

| | Ghidra 12.2 (release) | upstream `master` `dcce2022b` |
| --- | --- | --- |
| **A. Real-mode near relative branch targets** (`E8`/`E9`/`0F 8x` rel16) | Wrong only when the flow crosses a linear 64 KiB boundary or IP wraps; ordinary branches are correct. | **Every** rel16 branch in code above linear `0x10000` is wrong: the target is forced into segment `0000`. This is a regression from 12.2. |
| **A'. 16-bit Protected Mode rel16 targets** | Correct. | **Regressed**: the selector is dropped and every rel16 target lands in selector `0000`. |
| **B. MZ segment start reassigned to the preceding block** (`MzLoader.adjustSegmentStarts`) | Present. | Present and unchanged. |

The regression comes from **GP-5427** (`48fb92ed50`, merged to `patch` and `master` in
`e01389e165` on 2026-12-11, "Closes #7418", milestone 12.2.1). It changes every 16-bit near
`CALL`/`JMP`/`Jcc` to `jmpRel16 = (inst_next + simm16) & 0xffff`. That formula is right for an
operand-size-16 branch in 32-bit flat code, which is the subject of #7418. In
`x86:LE:16:Real Mode`, however, `inst_next` is a 20-bit linear address. In
`x86:LE:16:Protected Mode` it is `selector << 16 | offset`. In both cases the mask discards the
segment/selector part.

Unless it is changed first, the regression ships in the next patch release. At the time of
recording, no upstream issue or pull request reported it. The owner filed it as upstream issue
10546 and opened the fix as upstream PR 10547, both on 2026-12-17. The PR comes from fork branch
`x86-16-rel16-regression`; fork PR #5 was its preview and is closed.

## Exact revisions

| item | value |
| --- | --- |
| fork `diegoami/ghidra` `master` | `dcce2022b68c68201787615fc0bb5942d5f0b5ea`, identical to upstream `master` |
| upstream `master` | `dcce2022b68c68201787615fc0bb5942d5f0b5ea` (2026-12-15, "Merge remote-tracking branch 'origin/patch'") |
| upstream `patch` | `1ab7dcb0bb6f22f1874ac0be029194def533c712` (contains GP-5427) |
| Ghidra 12.2 tag | `Ghidra_12.2_build` = `8ca9077040cc43cd790babcfccf19475622a3e9a` |
| Ghidra 12.1.4 tag | `Ghidra_12.1.4_build` = `8b6bbb857accdfa20dc5b2f5dea471178c2e9fbc` (source inspected only) |
| fixtures | `diegoami/goal2-archaeology` `895f19eefda1943b280c5baa65a2b237948625d1`, `experiments/E041-ghidra-12-2/fixtures/` |

## Toolchain

| item | value |
| --- | --- |
| OS | Ubuntu 24.04.5 LTS, x86_64 |
| JDK | OpenJDK `25.0.5.1+2-1-24.04.1-Ubuntu` (master and 12.2 both require Java 25) |
| Gradle | 9.9.3, from the repository's `gradlew` |
| native toolchain | gcc 13.3.0 |
| Ghidra 12.2 | official `ghidra_12.2_PUBLIC_20261016.zip`, SHA-256 `2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67` (identical to E041) |
| Ghidra master | built here with `gradlew buildGhidra -x ip -x :BSim:buildNatives`, giving `ghidra_12.3_DEV_20261217.zip`, `application.revision.ghidra=dcce2022b…` |

Build notes for the master distribution:

- Dependencies were fetched with `gradle/support/fetchDependencies.gradle`. Two downloads
  were skipped: the PostgreSQL source tarball (BSim server natives) and Eclipse CDT (GhidraDev).
  The sandbox's network policy blocks both hosts. Neither affects the x86 language or the MZ
  loader.
- Maven Central was reached through `repo1.maven.org`. `protoc` was pre-seeded into a local
  Maven repository with SHA-1 checks. No repository source file was changed.
- `-x :BSim:buildNatives` omits only the BSim PostgreSQL extension. The decompiler and
  SLEIGH natives were built.

## Analysis configuration

Each MZ run is a fresh project and a fresh import, using:

- loader `MzLoader`
- language `x86:LE:16:Real Mode`
- compiler spec `default`
- default load segment `1000`
- default loader options
- default auto-analysis options, with no `-analysisOptions` overrides
- `-max-cpu 2`
- no project setup script

`ProbeLoad.java` runs as a pre-script, after loading and before analysis. It records the block
partition and CS context. `ProbeAnalysis.java` runs as a post-script and records:

- for each census branch: the instruction, `Instruction.getFlows()`, flow references, the
  containing block, CS and the containing function
- for each authored routine: decoding and function entries

A second run (`force_true`) disassembles any census source that auto-analysis missed. In these
fixtures none were missing.

Expected targets are computed independently of Ghidra: `CS:((IP + length + signed displacement)
mod 0x10000)`, with CS unchanged and listing segment `S` loaded at `S + 0x1000`.

The supplementary opcode fixture (`tools/make_opcode_fixture.py`) is a 1 KiB raw image covering
`E8`, `E9` and `0F 84` (rel16) and `EB` (rel8). It is loaded with `BinaryLoader` at `1800:0000`
(Real Mode) and at `1000:0000` (Protected Mode), with no analysis, and disassembled from
`:0100`.

The operand-size fixture (`tools/make_opsize_fixture.py`) guards upstream #7418's fix. It is a
1 KiB raw image of `66`-prefixed `E8`, `0F 84` and `E9` rel16 branches, plus an unprefixed `E8`
rel32 control. It is loaded at `0x401000` (`x86:LE:32:default`) and at `0x140001000`
(`x86:LE:64:default`). Per the Intel SDM, the prefixed targets are truncated to 16 bits
(`0x1200`, `0x1300`, `0x1310`).

## Results

Every table below comes from the files in `results/`. The 12.2 and master MZ and opcode TSVs were identical across three fresh runs.

### A. Relative branches: `relative-branches` fixture plus the `segment-start` near-call control

| case (listing) | expected | 12.2 flow | master flow |
| --- | --- | --- | --- |
| ordinary `0800:0100 → 0200` | `1800:0200` (`0x18200`) | `1800:0200` correct | `0000:8200` (`0x08200`) **wrong** |
| 64 KiB crossing `0800:1000 → 8F03` | `1800:8f03` (`0x20f03`) | `1000:0f03` (`0x10f03`) wrong | `0000:0f03` (`0x00f03`) **wrong** |
| IP wrap `0800:FFF0 → 0013` | `1800:0013` (`0x18013`) | `2800:0013` (`0x28013`) wrong | `0000:8013` (`0x08013`) **wrong** |
| ordinary `0020:0010 → 0016` (segment-start fixture) | `1020:0016` (`0x10216`) | `1020:0016` correct | `0000:0216` (`0x00216`) **wrong** |

The flow reference equals the flow in every cell. The 12.2 column reproduces E041's recorded
12.2 results exactly.

### A/A'. Opcode coverage

| instruction | Real Mode 12.2 | Real Mode master | Protected Mode 12.2 | Protected Mode master |
| --- | --- | --- | --- | --- |
| `E8` CALL rel16 | `1800:0200` correct | `0000:8200` wrong | `1000:0200` correct | `0000:0200` wrong |
| `E9` JMP rel16 | `1800:0210` correct | `0000:8210` wrong | `1000:0210` correct | `0000:0210` wrong |
| `0F 84` JZ rel16 | `1800:0300` correct | not reached (preceding JMP leaves) | `1000:0300` correct | not reached |
| `EB` JMP rel8 | `1800:0220` correct | not reached | `1000:0220` correct | not reached |

In source, `jccRel16` uses the same `jmpRel16` subconstructor, and `rel8` is unchanged.

12.2 renders the real-mode operand text in the default segment (for example
`CALL 0x1000:8200`), while its flow is `1800:0200`. Compare flows, not rendered operands.

### B. Segment start: `segment-start` fixture

Immediately after loading, before any analysis, 12.2 and master produce the same partition:

| block | start | end | length |
| --- | --- | --- | --- |
| `CODE_0` | `1000:0000` | `1000:0106` | 263 |
| `CODE_1` | `1010:0007` | `1010:00ff` | 249 |
| `CODE_2` | `1020:0000` | `1020:002f` | 48 |

The seven-byte far routine at listing `0010:0000` (linear `0x10100`, ending in `CB` at offset 6)
should start `CODE_1` at `1010:0000`. Instead, all seven bytes are joined to `CODE_0`. In both
builds the routine becomes `FUN_1000_0100` with CS `1000`. The bytes are intact, but their block
and CS are wrong. The `0020` neighbour, with no `CB` in its first 16 bytes, keeps its own block.

In this fixture, a relocated `CALLF 0010:0000` targets that routine. A far-call target at offset 0
of segment `0010` is direct evidence that byte 0 belongs to segment `0010`.

## Root cause in source

**A.** `Ghidra/Processors/x86/data/languages/ia.sinc`:

```
# initial public release (79d8f164f8, 2019-03-26) through 12.2:
rel16: reloc is simm16 [ reloc=((inst_next >> 16) << 16) | ((inst_next + simm16) & 0xFFFF); ] ...
# master since GP-5427 (all 16-bit near CALL/JMP/Jcc):
jmpRel16: reloc is simm16 [ reloc=(inst_next+simm16) & 0xffff; ] ...
```

SLEIGH sees only the flat `inst_next`. The 12.2 form wraps within the linear 64 KiB page, which
is correct only when CS is a multiple of `0x1000`. The master form wraps within linear
`0x0000-0xFFFF`. Real-mode `currentCS` (`faf93508e6`, 2019-08-26) uses the same
page-alignment assumption: `(inst_next >> 4) & 0xf000`.

**B.** `MzLoader.adjustSegmentStarts()` dates from the initial public release. For each
initialized block after the first, it takes the last byte `0xCB` among the first 16 bytes. It
splits the block after that byte and joins the prefix to the previous block. It does not check
that the byte decodes as `RETF`, or that the segment's offset 0 is a known far-call or entry
target. In the current loader (`processMemoryBlocks`), the blocks themselves start at the
paragraphs named by relocations, plus the load and initial-CS segments. The function body is byte-identical in 12.1.4, 12.2 and master: SHA-256
`f1b104b4aa31e27494d3e6f983d1604509c49dd0ffa295ac65c0da65934a7457`, the same value E041
recorded.

## Prior upstream work

Read-only survey of `NationalSecurityAgency/ghidra`. Quotes are as rendered by GitHub's web view.

| item | state | relevance |
| --- | --- | --- |
| #981 (2019) Incorrect relative CALL decoding on x86-16 | open, Bug | Same defect A. User workarounds only; no team comment. |
| #4074 (2022) Wrong call/jump address calculation in real mode | open | Same defect A. |
| #9122 (2026) real-mode relative jumps/calls mistargeted | open | Same defect A (80C188 firmware). |
| #9130 (2026) real-mode CS-relative addressing assumes 64 KiB-aligned segments | open | `currentCS` counterpart of A. |
| #9392 (2026) rel16 wraps at the linear 64 KiB page instead of in CS | open, Triage, assigned GhidorahRex | Same defect A, with a synthetic repro. |
| #7418 (2025) x86-32 `CALL rel16` should zero EIP's upper bits | **closed by GP-5427** (milestone 12.2.1) | The 32-bit fix that introduced the 16-bit regression. The thread never mentions real or protected mode. |
| PR #4439 (2022) real-mode rel16 plus MZ segment table | closed, *Reason: Invalid* | caheckman: SLEIGH "only has access to the linear address… in real mode its impossible to generally recover the correct segment from just the linear address"; a plain `inst_next+simm16` "will fix some cases but break others". |
| #5700 (2023) initial CS from the MZ header | open, Status: Internal | emteere sketched an unmerged `ia.sinc` change that splits CS out of real-mode decoding, plus an analyzer that assumes CS at function entry. |
| PR #9393 (2026) rel16 without page wrap | closed by its author | Superseded by #9856. |
| PR #9856 (2026) wrap real-mode rel16 in CS via a loader-set `cseg` context field | open, no review | Context-based design for A. Predates GP-5427; depends on #9849. |
| PR #10346 (2026) derive the selector from the segmented instruction address | open, labelled | Alternative design for A. |
| PR #8366, #8521, #9703 | open | Real-mode CS handling: stop recomputing CS and read the CS register instead. |
| PR #9849 (2026) MzLoader: start a segment block at its lowest far CALL/JMP target | open, Loader/MZ, Triage, self-assigned by ryanmkurtz | Same defect B. Replaces the `CB` scan with relocated far-target evidence and handles `RETF imm16`. No maintainer review yet. |
| PR #6414 (2024) | merged | Preserves the block source name in `adjustSegmentStarts`. |
| #5320, #6277, #5970 | closed | Earlier `adjustSegmentStarts`/MzLoader fixes (overlay header, Program Tree sync, unsigned segments). |

On record, no maintainer has commented on #9392, #9849, #9856 or #10346.

## Fix for the GP-5427 regression

Branch `claude/x86-16-rel16-regression`, a single commit `ca5b673442` on top of `master`
`dcce2022b`. It changes one file, `ia.sinc`:

```
jmpRel16: reloc is prefix_66=0 & simm16 [ reloc=((inst_next >> 16) << 16) | ((inst_next + simm16) & 0xffff); ] ...
jmpRel16: reloc is prefix_66=1 & simm16 [ reloc=(inst_next+simm16) & 0xffff; ] ...
```

Every `jmpRel16` user requires `opsize=0`. Within it, `prefix_66` (set by a real `0x66` byte)
separates the two cases:

- **`prefix_66=0`**: 16-bit operands are the code segment's default, which happens only in the
  16-bit languages. The pre-GP-5427 target computation is restored.
- **`prefix_66=1`**: an operand-size override in 32/64-bit code. GP-5427's 16-bit truncation is
  kept.

The patch deliberately does not touch defect A's crossing/wrap error, which is the subject of
separate open upstream PRs.

Verification against the patched master build (`results/fix-ca5b673442/`):

| check | outcome |
| --- | --- |
| SLEIGH compile (`x86`, `x86-64`) | succeeds; `-u -t` warnings identical to master after line-number normalization |
| `gradlew :x86:sleighCompile` | BUILD SUCCESSFUL |
| MZ fixtures (load and analysis TSVs, both runs) | byte-identical to 12.2 |
| Real/Protected Mode opcode fixture (`E8`, `E9`, `0F 84`, `EB`) | byte-identical to 12.2; all targets correct |
| 32-bit and 64-bit `66`-prefixed fixture | byte-identical to master: `0x1200`, `0x1300`, `0x1310` (12.2 had the un-truncated `0x401200`, …) |

In 64-bit mode, the `66 0F 84` at `+0x109` is not decoded by 12.2, master or the fix. The
unprefixed control `E8` before it decodes identically in all three.

An independent read-only review found no correctness defect. It confirmed four points:

- A `0x66` prefix toggles bit 14 (`prefix_66`, the least significant bit of `mandover`).
- Bit 14 is otherwise written only by VEX/EVEX prefixes, and `jmpRel16` users require
  `vexMode=0`.
- No instruction other than the `E8`, `E9` and `0F 8x` rel16 forms changes. `XBEGIN` uses
  `rel16` and is untouched.
- The two constructors differ only in the target value.

Residual risks it recorded:

- **Real mode with a code segment that isn't 64K-aligned.** Targets are still wrong on a
  linear 64 KiB crossing or an IP wrap. This is defect A, unchanged from 12.2 and documented in
  the patch comment.
- **Non-default operand-size context set by the user.** `prefix_66` stands in for "operand
  size differs from the segment default". In a USE32 region of a 16-bit language, a `66`-prefixed
  rel16 branch is still masked into segment/selector `0000`, as on master. A USE16 region in a
  flat language now gets the page formula instead of the mask.
- **Repeated `66 66`.** This toggles `opsize` back, which is existing Ghidra behaviour.

## Evaluation of upstream PR #9849 (defect B)

PR #9849, "MzLoader: start a segment block at its lowest far CALL/JMP target", is by an
outside contributor: head `6da503c8cb`, open, Loader/MZ, Triage, with no maintainer review.

It was evaluated as a local, unpushed cherry-pick onto the GP-5427 fix branch. The fix branch is
included so that branch decoding matches 12.2 and the loader change is isolated. Only `Base.jar`
was rebuilt; it differs from master's only in the `MzLoader` classes.

**What it does.** For each relocated segment it finds the lowest far `CALL`/`JMP ptr16:16`
(`9A`/`EA`) target offset, from relocations whose site is 3 bytes after such an opcode. Then:

- it cuts after the last `RETF` or `RETF imm16` (`CA iw`) that lies before that target in the
  block's first paragraph;
- if the target is inside the paragraph and no far return precedes it, it cuts at the target;
- a target at offset 0 keeps the block whole;
- without any far target it falls back to the old 16-byte scan, which now also matches `CA`.

**E041 fixtures** (`results/pr9849-6da503c8cb-on-fix/`). The segment-start defect is fixed:
`CODE_1` starts at `1010:0000`, and the 7-byte routine is `FUN_1010_0000` with CS `1010`. Every
other table is byte-identical to the fix build.

**Original-game cases**, inferred from the public listings, not executed:

- Goal2 `code/seg_0000_01.asm` has `0014  9A 00 00 38 21  call far 2138:0000`.
- One-Nil `code/seg_0000_01.asm` has `0019  9A 00 00 16 23  call far 2316:0000`.

Both are relocated direct far calls to offset 0, so #9849 keeps both blocks whole.

**Owner run on the private executables** (`results/private-games/pr9849.md`):
- Both cases are confirmed fixed, loader-only and after full analysis.
- Across 27 segments, the PR changes 3 boundaries: 2 correctly (`2138`, `2316`) and 1
  incorrectly. The wrong one is One-Nil `245A`: a 13-byte near helper at `245A:0000`, below
  the lowest far target `000D`, is moved into `232A`. That is the `near-helper-first` case.
- No `CA`-related change occurs, and no segment is wrong on both builds.

**Supplementary edge cases** (`tools/make_segment_fixtures.py`, loader only,
`results/segment-fixtures/verdicts.tsv`):

| case | truth | 12.2 / master | #9849 |
| --- | --- | --- | --- |
| `tail-retf`: previous far routine ends `CB` at offset 3 of the next frame; next target `0012:0004` | `1012:0004` | correct | correct |
| `tail-retf-imm`: same, ending in `CA 04 00` | `1012:0004` | wrong (`1012:0000`) | **correct** |
| `tail-jmp`: previous routine ends with a near `JMP`; next target `0012:0006` | `1012:0006` | wrong (`1012:0000`) | **correct** |
| `data-cb`: data segment (only `MOV AX,seg`) with `CB` at offset 2 | `1020:0000` | wrong (3 bytes moved) | wrong |
| `data-ca`: data segment with `CA` at offset 1 | `1020:0000` | correct | **wrong (new)** |
| `near-helper-first`: near helper at `0020:0000`; first far target `0020:0004` | `1020:0000` | correct | **wrong (new)** |
| `far-pointer-only`: 7-byte far routine at `0020:0000`, reached only through a relocated far pointer | `1020:0000` | wrong | wrong |

Assessment:

- #9849 fixes the class that matters for both games (a short far routine at offset 0 reached by a
  relocated `CALLF`). It also fixes `RETF imm16` and jump tails.
- It adds two misattribution classes that the old scan did not have:
  - `CA` bytes in segments with no far-call evidence, typically data;
  - code below a segment's lowest far target that isn't a predecessor's tail.
- Without far-call evidence it is still the old byte scan, so the data and far-pointer cases stay
  wrong.

The owner posted these results as a review comment on upstream PR 9849 on 2026-12-17
(`upstream-drafts/03-pr9849-review.md`). They are review points for #9849, not reasons to
write a competing patch. Two refinements
look worth suggesting:

1. Don't extend the fallback scan to `CA`.
2. When cutting at a far target without a preceding far return, require some further evidence
   that the bytes below it are the previous segment's, for example that they continue code
   reachable from the previous block.

In the two games, `near-helper-first` occurs once and `data-ca` never; the other cases were not
measured beyond them.

## Implications for the contribution plan (not decided here)

1. Before any older defect, the GP-5427 regression is the most time-sensitive and most broadly
   useful report. It affects every real-mode and 16-bit protected-mode program and is about to
   ship in a patch release. The fix above is the smallest correct change found so far.
2. Defect A's long-standing wrap/crossing error has several competing designs upstream:
   #9856 (context), #10346 (segmented address) and #8521/#9703 (CS register). A further
   independent patch would duplicate open work. Independent fixtures and measurements of those
   designs may be more valuable.
3. Defect B is the subject of open PR #9849. Its approach (far-target evidence) fixes the E041
   fixture and both original-game cases (confirmed on the executables). It also moves One-Nil
   `245A`'s first routine into the wrong block; see the evaluation above. Drafts of the
   upstream texts (a GP-5427 issue, a PR and a review comment on #9849) are in `upstream-drafts/`.
4. CONTRIBUTING.md asks for AI-assisted tests only where they extend an existing test file.
   Upstream currently has no MzLoader tests and no real-mode decoder tests.

## Limitations

- The fixtures are small, hand-authored and static. They establish loader and decoder facts, not
  runtime behaviour.
- 12.1.4 was not re-run. Its `rel16` line and `adjustSegmentStarts` are identical to 12.2's, and
  E041 recorded identical 12.1.4/12.2 fixture results.
- Master was built locally with BSim's PostgreSQL extension and GhidraDev omitted. Both are
  unrelated to the code under test.
- Prior-art survey quotes come from GitHub's rendered pages through a read-only fetch.
- Original-game measurements (Goal2 and One-Nil) are not repeated here. See diegoami/rea#2,
  diegoami/goal2-archaeology#751 and diegoami/onenil-archaeology#598.

## Reproduce

```bash
research/dos-real-mode/tools/fetch_fixtures.sh /tmp/dos-fixtures
JAVA_HOME=/path/to/jdk-25 research/dos-real-mode/tools/run_probes.sh \
  /path/to/ghidra_install /tmp/dos-fixtures /tmp/dos-results
```

Supplementary MZ segment-start cases (loader only):

```bash
python3 research/dos-real-mode/tools/make_segment_fixtures.py /tmp/seg-fixtures
JAVA_HOME=/path/to/jdk-25 research/dos-real-mode/tools/run_segment_probes.sh \
  /path/to/ghidra_install /tmp/seg-fixtures /tmp/seg-results/<build-label>
```

`fetch_fixtures.sh` downloads the fixtures at the pinned commit and regenerates them with
their generator. It fails unless all four SHA-256 values match. `results/SHA256SUMS` lists
the recorded TSVs.
