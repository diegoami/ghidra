#!/usr/bin/env python3
"""Write a 1 KiB raw 32/64-bit code fixture of 66-prefixed (operand-size 16) near branches.

Hand-authored; no external input.  Load it at a base whose low 16 bits are 0x1000
(e.g. 0x401000 or 0x140001000) and disassemble from base+0x100.  Per the Intel SDM, a
16-bit operand-size near branch truncates EIP to 16 bits, so the expected targets are:
  base+0x100 66 E8 rel16    CALL -> 0x1200        (masked)
  base+0x104 E8 rel32       CALL -> base+0x200    (control, unprefixed)
  base+0x109 66 0F 84 rel16 JZ   -> 0x1300        (masked)
  base+0x10E 66 E9 rel16    JMP  -> 0x1310        (masked)
  base+0x200 C3
"""
import struct
import sys

LOW = 0x1000  # low 16 bits of the load base


def rel(at: int, length: int, target: int, fmt: str) -> bytes:
    return struct.pack(fmt, (target - (LOW + at + length)) & (0xFFFF if fmt == '<H' else 0xFFFFFFFF))


image = bytearray(0x400)
image[0x100:0x104] = b'\x66\xE8' + rel(0x100, 4, 0x1200, '<H')
image[0x104:0x109] = b'\xE8' + struct.pack('<i', 0x200 - 0x109)
image[0x109:0x10E] = b'\x66\x0F\x84' + rel(0x109, 5, 0x1300, '<H')
image[0x10E:0x112] = b'\x66\xE9' + rel(0x10E, 4, 0x1310, '<H')
image[0x200] = 0xC3
with open(sys.argv[1], 'wb') as out:
    out.write(image)
