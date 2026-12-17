**Where:** a comment on upstream PR 9849 ("MzLoader: start a segment block at its lowest far
CALL/JMP target").

---

I ran this PR against the unmodified loader on two real-mode DOS executables: `GOAL.EXE` of
*goal (version 2)* (New Era Software, 1993) and `1-0.EXE` of *One-Nil 96* (Wizard). Both are
LZEXE-packed and were unpacked first.

- **Control build:** `master` `dcce2022b6` plus #10547, the fix for the GP-5427 rel16
  regression (#10546), so that near branches decode as in 12.2.
- **PR build:** the control with `6da503c8cb` cherry-picked. In `Base.jar`, only
  `MzLoader.class` and `MzLoader$RelocationFixup.class` differ.
- **Runs:** each executable on each build, loader-only (`-noanalysis`) and with default
  auto-analysis.

Addresses are given as listing segment (image paragraph) : offset. Ghidra loads listing segment
`S` at `S + 0x1000`.

**It fixes the case it targets in both programs.** Each has a one-paragraph segment holding an
empty far procedure at offset `0000`, followed by zero padding:

- `2138:0000` in goal: `PUSH BP; MOV BP,SP; MOV SP,BP; POP BP; RETF` (7 bytes);
- `2316:0000` in One-Nil: `PUSH BP; MOV BP,SP; LEAVE; RETF` (5 bytes).

Each is the target of exactly one relocated `CALLF seg:0000`. The stock loader's `CB` scan moved
each procedure into the preceding block:

| program | segment | stock block start | with this PR | function after analysis, stock → PR |
| --- | --- | --- | --- | --- |
| goal | `2138` (Ghidra `3138`) | `3138:0007`; 7 bytes joined to the block at `2771:0000` | `3138:0000` | `FUN_2771_9c70`, CS `2771` → `FUN_3138_0000`, CS `3138` |
| One-Nil | `2316` (Ghidra `3316`) | `3316:0005`; 5 bytes joined to the block at `2b55:0000` | `3316:0000` | `FUN_2b55_7c10`, CS `2b55` → `FUN_3316_0000`, CS `3316` |

**It also moves one segment start that the stock loader had right.** This is One-Nil segment
`245A` (Ghidra `345a`):

- The segment's only relocation is the `CALLF 245A:000D` at `0000:000A`, in the entry routine.
- Offset `0000` holds a 13-byte near routine: `PUSH BP; MOV BP,SP; MOV AX,0x00FF;
  CALLF 26C9:0116; POP BP; RET`. A near `JMP 0000` at `245A:0174`, in the same segment, reaches it.
- The preceding segment `232A` ends with a `RETF` at `232A:12F3` and twelve `00` bytes to the
  paragraph boundary.

No far return lies below `000D`, so the PR cuts at `000D` and joins the 13 bytes to `232A`'s
block. After analysis the routine is `FUN_332a_1300` with CS `332a`. The `JMP` at `345a:0174` now
has its flow reference into the other segment's block (`332a:1300`); on the control build it
points to `345a:0000`. The stock loader leaves `245A` whole.

Totals over the 27 initialized segment blocks (25 code segments and 2 data segments):

| | count |
| --- | --- |
| segment starts changed by the PR (each also changes the preceding block's length) | 3 |
| changed correctly | 2 |
| changed incorrectly | 1 |
| segment starts wrong on both builds | 0 |
| cuts caused by the new `CA` match | 0 |

The ground truth is a disassembly listing in which every segment's own code or constants start at
offset `0000`.

In these two programs, the PR made one cut of its own, in `245A`, and that cut was wrong. It
came from the "cut at the far target when no far return precedes it" rule. The two fixes came
from the "a target at offset 0 keeps the block whole" rule. Two possible refinements, neither
tested:

1. Apply the cut-at-target rule only when the bytes just before the segment's paragraph don't
   look like a finished predecessor. Here they are a `RETF` followed only by `00` bytes. A
   predecessor whose code runs on into the next paragraph, such as a jump tail, would not end
   in padding.
2. Drop the cut-at-target rule and cut only after a far return. This is simpler, but it gives up
   the jump-tail case described in the PR.
