**Where:** a comment on upstream PR 9849 ("MzLoader: start a segment block at its lowest far
CALL/JMP target").

---

I ran this PR against the unmodified loader on two real-mode DOS games from the 1990s, *goal
(version 2)* (New Era Software, 1993) and *One-Nil* (Wizard, 1995/96):

- **Base:** `master` `dcce2022b6` plus #10547, the fix for the GP-5427 rel16 regression
  (#10546), so that near branches decode as in 12.2.
- **PR build:** that base with `6da503c8cb` cherry-picked. Only `MzLoader*.class` differ in
  `Base.jar`.
- **Runs:** both games on both builds, loader-only and with full default analysis.

**It fixes the case it targets in both games.** Each has a short far routine at offset `0000` of
a 16-byte segment, reached by a relocated `CALLF seg:0000`. The stock `CB` scan moved it into the
preceding block:

| program | segment | stock block start | with this PR | routine after analysis |
| --- | --- | --- | --- | --- |
| goal (version 2) | `2138` (Ghidra `3138`) | `3138:0007`; 7 bytes joined to `2771` | `3138:0000` | `FUN_3138_0000`, CS `3138` (stock: `FUN_2771_9c70`, CS `2771`) |
| One-Nil | `2316` (Ghidra `3316`) | `3316:0005`; 5 bytes joined to `2b55` | `3316:0000` | `FUN_3316_0000`, CS `3316` (stock: `FUN_2b55_7c10`, CS `2b55`) |

**It also moves one boundary that the stock loader had right.** In One-Nil, segment `245A`
(Ghidra `345a`):

- The only far reference into the segment is `CALLF 245A:000D`, the unit's initialisation
  routine, called from the main program.
- Offset `0000` holds a 13-byte near helper: `PUSH BP; MOV BP,SP; MOV AX,0xFF; CALLF ...;
  POP BP; RET`. It is reached by a near `JMP 0000` at `245A:0174`, inside the same segment.
- The preceding segment `232A` ends with `RETF` and zero padding to the paragraph boundary.

With no far return below `000D`, the PR cuts at `000D` and joins the helper to `232A`'s block. It
becomes `FUN_332a_1300` with CS `332a`, and the intra-segment `JMP` at `345a:0174` now references
a function in another segment's block. The stock loader keeps the segment whole.

Totals over the 27 segment blocks, including the two data segments:

| | count |
| --- | --- |
| boundaries changed by the PR | 3 (one segment start each, plus the predecessor's length) |
| changed correctly | 2 |
| changed incorrectly | 1 |
| stock boundaries that are wrong and that the PR leaves wrong | 0 |
| changes from the new `CA` match | 0 |

Only one branch of the new logic misfired: **cut at the far target when no far return precedes
it**. Two options, which I haven't tested on these programs:

1. Take that branch only when the bytes just before the segment's paragraph don't look like a
   finished predecessor. In this case they are a `RET`/`RETF` followed only by padding
   (`00`/`90`). A predecessor whose code runs into the next paragraph, as with a jump tail, has
   no such padding.
2. Drop that branch and cut only after a far return. This is simpler, but it gives up the
   jump-tail case the PR description mentions.
