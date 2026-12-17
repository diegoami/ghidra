**Title:** x86: restore 16-bit code segment rel16 branch targets

**Branch to open it from:** fork branch `x86-16-rel16-regression`. It holds one commit,
`a8f9e4ceac`, authored by the owner without trailers, on upstream `master` `dcce2022b6`; its
tree is identical to `ca5b673442`. Fork PR #5 previews it.

---

Fixes #10546

GP-5427 changed every 16-bit near `CALL`, `JMP` and `Jcc` to compute
`(inst_next + simm16) & 0xffff`. That is right for an operand-size override in 32/64-bit code,
where EIP/RIP is truncated to 16 bits (#7418). In the 16-bit languages, however, `inst_next` also
carries the code segment: it is a linear address in Real Mode and `selector:offset` in Protected
Mode. Masking it sends every near relative branch outside segment/selector `0000` into `0000`.

Every `jmpRel16` user requires `opsize=0`. Within that, `prefix_66` separates the two cases:

- it is clear when 16-bit operands are the code segment's default, which happens only in the
  16-bit languages;
- it is set for an operand-size override.

The change keeps the 16-bit truncation for the override, and restores the previous target
computation for 16-bit code segments:

```
jmpRel16: reloc is prefix_66=0 & simm16 [ reloc=((inst_next >> 16) << 16) | ((inst_next + simm16) & 0xffff); ] ...
jmpRel16: reloc is prefix_66=1 & simm16 [ reloc=(inst_next+simm16) & 0xffff; ] ...
```

Verification:

| check | result |
| --- | --- |
| SLEIGH compile of `x86` and `x86-64` | succeeds; warnings are the same as on master |
| Real Mode and 16-bit Protected Mode `E8`, `E9`, `0F 84` and `EB` (the issue's repro) | same targets as 12.2, all correct |
| `66`-prefixed `E8`, `0F 84` and `E9` in `x86:LE:32:default` and `x86:LE:64:default` (#7418) | same as master: `0x1200`, `0x1300`, `0x1310` |
| unprefixed `E8` rel32 control | unchanged |
| MZ loader and analysis on real-mode test programs | same output as 12.2 |

Not changed:

- **Real mode with a code segment that isn't 64 KiB-aligned.** A branch that crosses a linear
  64 KiB boundary or wraps IP still gets 12.2's wrong target. That defect is older, and open PRs
  already address it.
- **`66 66`.** It toggles `opsize` back, which is existing behaviour.
- **A user-set non-default operand size.** In a USE32 region of a 16-bit language, a `66` rel16
  branch is still masked, as on master.
