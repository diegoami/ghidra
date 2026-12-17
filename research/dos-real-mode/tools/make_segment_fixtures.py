#!/usr/bin/env python3
"""Write hand-authored MZ fixtures for MzLoader segment-start ownership.

Supplementary to the independently authored E041 fixtures; no external input.  Each case is
a separate minimal MZ.  Segments become separate Ghidra blocks because a relocation names
them.  The file `expected.tsv` gives, for the segment under test, its frame (listing
paragraph) and the offset of its first own byte; any bytes below that offset are the tail of
the previous segment.

Usage: make_segment_fixtures.py <output-dir>
"""
import hashlib
import struct
import sys
from pathlib import Path


class MZ:
    def __init__(self):
        self.image = bytearray()
        self.relocs = []  # (segment, offset) of each relocated segment word

    def put(self, linear, data):
        end = linear + len(data)
        if end > len(self.image):
            self.image.extend(b'\0' * (end - len(self.image)))
        self.image[linear:end] = data

    def reloc_word(self, linear, segment_value):
        self.put(linear, struct.pack('<H', segment_value))
        self.relocs.append((linear >> 4, linear & 0xF))

    def callf(self, linear, seg, off):  # 9A off seg ; reloc on seg
        self.put(linear, b'\x9A' + struct.pack('<H', off))
        self.reloc_word(linear + 3, seg)
        return linear + 5

    def mov_ax_seg(self, linear, seg):  # B8 seg ; reloc on imm16
        self.put(linear, b'\xB8')
        self.reloc_word(linear + 1, seg)
        return linear + 3

    def build(self):
        header_size = (0x1C + 4 * len(self.relocs) + 15) // 16 * 16
        total = header_size + len(self.image)
        header = bytearray(header_size)
        struct.pack_into('<14H', header, 0, 0x5A4D, total % 512, (total + 511) // 512,
                         len(self.relocs), header_size // 16, 0, 0xFFFF, 0, 0x100, 0,
                         0, 0, 0x1C, 0)
        for i, (seg, off) in enumerate(self.relocs):
            struct.pack_into('<HH', header, 0x1C + 4 * i, off, seg)
        return bytes(header + self.image)


def pad_to(mz, linear):
    if len(mz.image) < linear:
        mz.put(linear, b'')


def case_tail_retf():
    """Previous far routine ends with RETF inside the next frame's first paragraph."""
    mz = MZ()
    p = mz.callf(0, 0x0010, 0x0000)
    p = mz.callf(p, 0x0012, 0x0004)
    mz.put(p, b'\xCB')
    # 0010:0000 .. linear 0x123: far routine of segment 0010 ending in RETF at linear 0x123
    mz.put(0x100, b'\x55\x8B\xEC' + b'\x90' * 29 + b'\x5D\x5D\x5D' + b'\xCB')
    # 0012:0004 (linear 0x124): far routine of segment 0012
    mz.put(0x124, b'\x55\x8B\xEC' + b'\x90' * 20 + b'\x5D\xCB')
    return mz, 0x0012, 4


def case_tail_retf_imm():
    """Previous far routine ends with RETF imm16 (CA iw) inside the next frame's paragraph."""
    mz = MZ()
    p = mz.callf(0, 0x0010, 0x0000)
    p = mz.callf(p, 0x0012, 0x0004)
    mz.put(p, b'\xCB')
    mz.put(0x100, b'\x55\x8B\xEC' + b'\x90' * 29 + b'\x5D' + b'\xCA\x04\x00')
    mz.put(0x124, b'\x55\x8B\xEC' + b'\x90' * 20 + b'\x5D\xCB')
    return mz, 0x0012, 4


def case_tail_jmp():
    """Previous far routine ends with a near JMP inside the next frame's paragraph."""
    mz = MZ()
    p = mz.callf(0, 0x0010, 0x0000)
    p = mz.callf(p, 0x0012, 0x0006)
    mz.put(p, b'\xCB')
    # 0010:0000: far routine ending in RETF at 0x112 (beyond its own first paragraph);
    # the routine at 0x113 tail-jumps back to it from inside frame 0012's first paragraph
    mz.put(0x100, b'\x55\x8B\xEC' + b'\x90' * 14 + b'\x5D\xCB')
    body = b'\x55\x8B\xEC' + b'\x90' * 13 + b'\x5D'  # linear 0x113 .. 0x123
    mz.put(0x113, body)
    jmp_at = 0x113 + len(body)  # 0x124 -> E9 rel16 to 0x100, ends at 0x126
    assert jmp_at == 0x124
    mz.put(jmp_at, b'\xE9' + struct.pack('<h', 0x100 - (jmp_at + 3)))
    mz.put(0x126, b'\x55\x8B\xEC' + b'\x90' * 20 + b'\x5D\xCB')  # 0012:0006
    return mz, 0x0012, 6


def case_data_cb():
    """A data segment, named only by MOV AX,seg, whose first bytes include 0xCB."""
    mz = MZ()
    p = mz.callf(0, 0x0010, 0x0000)
    p = mz.mov_ax_seg(p, 0x0020)
    mz.put(p, b'\xCB')
    mz.put(0x100, b'\x55\x8B\xEC' + b'\x90' * 20 + b'\x5D\xCB')
    mz.put(0x200, bytes([0x01, 0x02, 0xCB, 0x04, 0x05, 0x06, 0x07, 0x08]) + bytes(range(0x10, 0x30)))
    return mz, 0x0020, 0


def case_data_ca():
    """A data segment, named only by MOV AX,seg, whose first bytes include 0xCA."""
    mz = MZ()
    p = mz.callf(0, 0x0010, 0x0000)
    p = mz.mov_ax_seg(p, 0x0020)
    mz.put(p, b'\xCB')
    mz.put(0x100, b'\x55\x8B\xEC' + b'\x90' * 20 + b'\x5D\xCB')
    mz.put(0x200, bytes([0x01, 0xCA, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07]) + bytes(range(0x10, 0x30)))
    return mz, 0x0020, 0


def case_near_helper_first():
    """Segment starts with a near helper; its first far-called routine is at offset 4."""
    mz = MZ()
    p = mz.callf(0, 0x0010, 0x0000)
    p = mz.callf(p, 0x0020, 0x0004)
    mz.put(p, b'\xCB')
    mz.put(0x100, b'\x55\x8B\xEC' + b'\x90' * 20 + b'\x5D\xCB')
    # 0020:0000 near helper (PUSH BX; POP BX; RET; NOP); 0020:0004 far routine calls it
    mz.put(0x200, b'\x53\x5B\xC3\x90')
    call_at = 0x204 + 3
    far = b'\x55\x8B\xEC' + b'\xE8' + struct.pack('<h', 0x0000 - (0x0007 + 3)) + b'\x90' * 16 + b'\x5D\xCB'
    mz.put(0x204, far)
    assert call_at == 0x207
    return mz, 0x0020, 0


def case_far_pointer_only():
    """A short far routine at offset 0 reached only through a relocated far pointer."""
    mz = MZ()
    p = mz.callf(0, 0x0010, 0x0000)
    # CALL FAR [0040:0000] via DS=0040: MOV AX,seg 0040; MOV DS,AX; CALL FAR [0000]
    p = mz.mov_ax_seg(p, 0x0040)
    mz.put(p, b'\x8E\xD8' + b'\xFF\x1E\x00\x00' + b'\xCB')
    mz.put(0x100, b'\x55\x8B\xEC' + b'\x90' * 20 + b'\x5D\xCB')
    mz.put(0x200, b'\x55\x8B\xEC\x89\xEC\x5D\xCB' + b'\x90' * 9 + b'\xC3')  # 0020:0000
    mz.put(0x400, b'\x00\x00')  # far pointer 0020:0000 in data segment 0040
    mz.reloc_word(0x402, 0x0020)
    mz.put(0x410, b'\x00' * 16)
    return mz, 0x0020, 0


CASES = {
    'tail-retf': case_tail_retf,
    'tail-retf-imm': case_tail_retf_imm,
    'tail-jmp': case_tail_jmp,
    'data-cb': case_data_cb,
    'data-ca': case_data_ca,
    'near-helper-first': case_near_helper_first,
    'far-pointer-only': case_far_pointer_only,
}


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    rows = ['case\tframe\tfirst_own_offset\tsha256\tdescription']
    for name, fn in CASES.items():
        mz, frame, first = fn()
        data = mz.build()
        (out / f'{name}.mz').write_bytes(data)
        doc = ' '.join(fn.__doc__.split())
        rows.append(f'{name}\t{frame:04X}\t{first:X}\t{hashlib.sha256(data).hexdigest()}\t{doc}')
    (out / 'expected.tsv').write_text('\n'.join(rows) + '\n')


if __name__ == '__main__':
    main()
