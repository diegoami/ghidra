#!/usr/bin/env python3
"""Write a 1 KiB raw 16-bit code fixture covering E8, E9, 0F 84 (rel16) and EB (rel8).

Hand-authored; no external input.  Load it as a raw binary at <segment>:0000.
  0x0100 E8 rel16 CALL -> 0x0200      0x0103 E9 rel16 JMP -> 0x0210
  0x0200 C3                           0x0210 0F 84 rel16 JZ -> 0x0300
  0x0214 EB rel8  JMP  -> 0x0220      0x0220 C3       0x0300 C3
"""
import struct
import sys


def rel16(at: int, length: int, target: int) -> bytes:
    return struct.pack('<h', target - (at + length))


image = bytearray(0x400)
image[0x100:0x103] = b'\xE8' + rel16(0x100, 3, 0x200)
image[0x103:0x106] = b'\xE9' + rel16(0x103, 3, 0x210)
image[0x200] = 0xC3
image[0x210:0x214] = b'\x0F\x84' + rel16(0x210, 4, 0x300)
image[0x214:0x216] = b'\xEB' + struct.pack('<b', 0x220 - 0x216)
image[0x220] = 0xC3
image[0x300] = 0xC3
with open(sys.argv[1], 'wb') as out:
    out.write(image)
