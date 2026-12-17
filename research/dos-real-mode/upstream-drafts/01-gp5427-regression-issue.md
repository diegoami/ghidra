**Title:** x86 16-bit: since GP-5427, every rel16 near CALL/JMP/Jcc in Real Mode and 16-bit Protected Mode targets segment 0000

---

**Describe the bug**

GP-5427 (the fix for #7418, on `patch` and `master` since 2026-12-11, milestone 12.2.1) changed
`jmpRel16` in `Ghidra/Processors/x86/data/languages/ia.sinc` to

```
jmpRel16: reloc is simm16 [ reloc=(inst_next+simm16) & 0xffff; ] ...
```

for every 16-bit near `CALL` (`E8`), `JMP` (`E9`) and `Jcc` (`0F 8x`). That is correct for a
`66`-prefixed rel16 branch in 32/64-bit code, which is the case #7418 reports. In the 16-bit
languages, however, `inst_next` also carries the code segment:

- `x86:LE:16:Real Mode`: a 20-bit linear address;
- `x86:LE:16:Protected Mode`: `selector << 16 | offset`.

The mask discards that part. Every rel16 branch in code outside segment/selector `0000` now flows
into `0000`, including ordinary branches that 12.2 decodes correctly. `rel8` (`EB`, `7x`) is
unaffected.

**To Reproduce**

1. Create a 1 KiB file of zero bytes, then write these bytes at these offsets:

   | offset | bytes | instruction |
   | --- | --- | --- |
   | `0x100` | `E8 FD 00` | `CALL` rel16 to `0x200` |
   | `0x103` | `E9 0A 01` | `JMP` rel16 to `0x210` |
   | `0x200` | `C3` | `RET` |
   | `0x210` | `0F 84 EC 00` | `JZ` rel16 to `0x300` |
   | `0x214` | `EB 0A` | `JMP` rel8 to `0x220` |
   | `0x220` | `C3` | `RET` |
   | `0x300` | `C3` | `RET` |

2. Import it as Raw Binary:
   - with language `x86:LE:16:Real Mode` and base address `1800:0000`;
   - separately, with `x86:LE:16:Protected Mode` and base address `1000:0000`.
3. Disassemble at offset `0100` and look at the flows of the first two instructions.

**Expected behavior**

The targets stay in the code segment, as in Ghidra 12.2:

| instruction | Real Mode, 12.2 | Real Mode, master | Protected Mode, 12.2 | Protected Mode, master |
| --- | --- | --- | --- | --- |
| `E8` `CALL` rel16 at `:0100` | `1800:0200` | `0000:8200` | `1000:0200` | `0000:0200` |
| `E9` `JMP` rel16 at `:0103` | `1800:0210` | `0000:8210` | `1000:0210` | `0000:0210` |

On master, `JZ` and `JMP` rel8 are not reached, because the `JMP` at `:0103` leaves for segment
`0000`. In source, `Jcc` rel16 uses the same `jmpRel16` subconstructor.

A real-mode MZ program shows the same thing at scale. Its code segments load at `1000` and
above, so on master every near `CALL` and `JMP` in the program is mistargeted, and functions and
cross-references land in segment `0000`.

**Environment (please complete the following information):**
 - OS: Ubuntu 24.04.5 LTS, x86_64
 - Java Version: OpenJDK 25.0.5.1
 - Ghidra Version: 12.3 DEV, `master` `dcce2022b6` (2026-12-15); `patch` `1ab7dcb0bb` has the same `ia.sinc`. The 12.2 release is correct.
 - Ghidra Origin: locally built from `master` (`gradlew buildGhidra`); 12.2 is the official GitHub distro

**Additional context**

- The regression is not in a release yet. It would ship in 12.2.1.
- A PR follows with a one-constructor fix. It keys the 16-bit truncation on `prefix_66`, so a
  `66`-prefixed branch in 32/64-bit code keeps GP-5427's behaviour: with `66 E8`, `66 0F 84`
  and `66 E9` in `x86:LE:32:default` at `0x401100`, the targets stay `0x1200`, `0x1300` and
  `0x1310`. The 16-bit languages get the 12.2 computation back.
- **Not a duplicate of #9392.** That issue is the long-standing real-mode defect, reported
  against master before GP-5427 was merged: a branch that crosses a linear 64 KiB boundary or
  wraps IP gets a target 0x10000 away, while ordinary branches are correct. It is also reported
  in #981, #4074 and #9122, and PRs #9856 and #10346 address it. This issue is new since
  GP-5427, and it affects every rel16 branch outside segment/selector `0000`, including the
  ordinary ones. The fix proposed here only restores 12.2's behaviour and leaves #9392 as it
  is. A fix for #9392 that computes in-segment targets would also cover this regression.
- **Not a duplicate of #9677** either. That issue is about emulation: the missing `segment`
  user op, and CS handling in `RETF imm16`, `IRET` and indirect far branches. It does not
  involve the near `jmpRel16` targets.
