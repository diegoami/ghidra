# Follow-up texts for upstream issue 10546, PR 10547 and PR 9849

Prepared 2026-12-17 ~03:40 UTC for the owner to post under their own account. Claude does not write
upstream. Upstream items are written as `#N` because these texts are meant for upstream; don't paste
them into fork issues.

State when checked: no maintainer or author response on any of the three items, no labels or
assignee on 10546/10547, `master` `dcce2022b6` and `patch` `1ab7dcb0bb` unchanged, no
`Ghidra_12.2.1_build` tag.

## A. Correction to make now: the body of issue 10546 is truncated

The stored body ends mid-sentence. The search API's raw body and the rendered page agree: the last
bullet stops at "It does not". Edit the issue and replace the last bullet with this (its final line
was lost):

```
- **Not a duplicate of #9677** either. That issue is about emulation: the missing `segment`
  user op, and CS handling in `RETF imm16`, `IRET` and indirect far branches. It does not
  involve the near `jmpRel16` targets.
```

The body of PR 10547 matches `02-gp5427-regression-pr.md` exactly. The comment on PR 9849 is
complete: it ends "…it gives up the jump-tail case described in the PR.", has both refinements and
the totals 3 / 2 / 1 / 0 / 0, and links #10546 and #10547.

## B. Replies to have ready (post only if the matching question comes)

### B1. PR 10547: "Can you add a test?"

```
Happy to. I didn't include one because I couldn't find an existing test that covers x86 real-mode
or 16-bit protected-mode decoding, and CONTRIBUTING.md asks for new tests only where they fit an
existing test file. If you point me at where you'd like it (or a pattern to follow), I'll add a
test that covers the repro in #10546: `E8`/`E9`/`0F 84` rel16 in `x86:LE:16:Real Mode` at
`1800:0000` and `x86:LE:16:Protected Mode` at `1000:0000`, plus the `66`-prefixed `E8`/`0F 84`/`E9`
cases in `x86:LE:32:default` and `x86:LE:64:default` that #7418 is about.
```

### B2. PR 10547: "Why `prefix_66` and not `protectedMode` / a separate define?"

```
The constructor has to tell "16-bit operands are this segment's default" apart from "a 0x66
override in 32/64-bit code", and the obvious fields can't:

- Only `x86-16.pspec` (Protected Mode and System Management Mode) sets `protectedMode=1`.
  `x86.pspec` doesn't set it, so 32-bit flat code has `protectedMode=0`, the same as Real Mode.
- `opsize` and `addrsize` are toggled by the 0x66/0x67 prefixes, so `opsize=0` alone means either
  case.

`prefix_66` records that a 0x66 byte was present, and every `jmpRel16` user also requires
`opsize=0`. Within that, `prefix_66=1` is exactly the override (32/64-bit code) and `prefix_66=0`
is exactly 16-bit-default code. VEX/EVEX also set `prefix_66`, but all `jmpRel16` users require
`vexMode=0`. I'm happy to switch to another discriminator if you prefer one.
```

### B3. Issue 10546 / PR 10547: "This will be handled with #9392" (or closed as a duplicate)

```
That works for me, as long as the #9392 fix keeps both cases:

- 16-bit code: targets stay in the code segment, which this PR restores to the 12.2 behaviour;
- `66` rel16 branches in 32/64-bit code: the 16-bit truncation from #7418.

The repro bytes in #10546 cover both. The one concern is timing: GP-5427 is on `patch`, so
unless a fix lands first, 12.2.1 will ship with every near branch in Real Mode and 16-bit
Protected Mode pointing into segment 0000. I can test a candidate fix against these cases and
against two real-mode MZ programs if that helps.
```

### B4. PR 10547: "Please rebase" / "please squash"

No text needed. The PR is a single commit on `dcce2022b6`. If asked to rebase, rebase
`x86-16-rel16-regression` onto the new upstream `master`, re-run the fixtures (`../README.md`,
"Reproduce") and force-push. Then reply:

```
Rebased onto current master; still one commit. I re-ran the repro from #10546 and the #7418 cases
on the rebased build, and the results are unchanged.
```

Only post that line after the re-run has actually been done.

### B5. PR 9849: the author or a maintainer replies to the `245A` finding

If eb4x pushes a revision, the useful answer is a re-run, not a text. Re-run:

- the synthetic segment fixtures (`tools/make_segment_fixtures.py`), which any machine can run;
- both games, on the owner's machine (`~/pr9849-eval`).

Then post:

```
Re-ran <commit> on the same two executables and control build: <N> segment starts changed,
<N> correctly, <N> incorrectly (<details>). `2138` (goal) and `2316` (One-Nil) are still fixed;
`245A` is <now correct / still cut at 000D>.
```

If they ask whether `245A` could be a listing artifact rather than a real segment start, the
evidence is in `../results/private-games/pr9849.md`:

- the near `JMP 0` at `245A:0174` targets `245A:0000`, and a near jump cannot leave its code
  segment;
- `232A` ends with `RETF` at `12F3` followed by zero padding to the paragraph boundary.

## C. Polite follow-up: hold for now

**Update, 2026-12-17 21:05 UTC.** The 12.2.1 ChangeHistory on `patch` lists GP-5427, so release
preparation has started. Within about 7 hours, issue 10546 and PR 10547 were assigned to
GhidorahRex, who wrote GP-5427. The issue body already says the regression would ship in 12.2.1.
The note below would repeat that, so it stays on hold.

Post it only if a `Ghidra_12.2.1_build` tag or release appears while PR 10547 is still unreviewed,
or a maintainer asks about timing. If 12.2.1 ships without the fix, update the issue body's
release line instead, as described at the end of this section.

Don't post a nudge yet. CONTRIBUTING.md asks for patience and a polite inquiry only after a
reasonable time. The one exception is timing: if a `Ghidra_12.2.1_build` tag appears, or the
12.2.1 release is being prepared, while #10547 is still unreviewed, this short comment on #10546
is reasonable:

```
A note on timing: GP-5427 is on `patch` and milestoned for 12.2.1, so unless #10547 (or another
fix) goes in first, 12.2.1 will ship with near CALL/JMP/Jcc in Real Mode and 16-bit Protected
Mode targeting segment 0000. Happy to adjust the PR if a different approach is preferred.
```

If 12.2.1 ships with GP-5427 and without a fix, edit the issue's "The regression is not in a
release yet. It would ship in 12.2.1." to "The regression shipped in 12.2.1; 12.2 is correct."
Before posting, re-run the repro on the release.
