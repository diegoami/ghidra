# MzLoader: adjustSegmentStarts reassigns a short far routine at a segment start to the preceding block

`MzLoader.adjustSegmentStarts()` takes the last byte `0xCB` among the first 16 bytes of each initialized block. It splits the block after that byte and joins the prefix to the previous block. It does not check that the byte decodes as `RETF`, or that offset 0 of the segment is a known far-call target.

Fixture `segment-start` (E041). On both 12.2 and master `dcce2022b`, immediately after loading:

| block | start | end | length |
| --- | --- | --- | --- |
| `CODE_0` | `1000:0000` | `1000:0106` | 263 |
| `CODE_1` | `1010:0007` | `1010:00ff` | 249 |
| `CODE_2` | `1020:0000` | `1020:002f` | 48 |

The 7-byte far routine at listing `0010:0000` (the target of a relocated `CALLF 0010:0000`) is joined to `CODE_0` and analysed as `FUN_1000_0100` with CS `1000`. Its bytes are intact. The `0020` neighbour (no `CB` in its first 16 bytes) is unaffected.

The original-game equivalents are Goal2 `2138:0000` (7 bytes) and One-Nil `2316:0000` (5 bytes).

The heuristic dates from the initial public release (`79d8f164f8`). The function body is byte-identical in 12.1.4, 12.2 and master.

## Prior art (upstream, read-only)
Open PR #9849, "MzLoader: start a segment block at its lowest far CALL/JMP target" (Loader/MZ, Triage, self-assigned by ryanmkurtz). It has had no maintainer review. Earlier related fixes: #5320, #6277, #5970 and #6414.

## Next
Validate #9849's approach against the fixture and both original-game cases before considering an independent patch.
