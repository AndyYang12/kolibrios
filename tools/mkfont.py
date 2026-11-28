#!/usr/bin/env python3
"""Generate 12x16 CJK bitmap fonts for the KolibriOS CJK localization branch.

Output format "KOF1":

    offset  size  description
    0       4     magic "KOF1"
    4       2     version (1)
    6       2     cell width in pixels (12)
    8       2     cell height in pixels (16)
    10      2     bytes per glyph row (2)
    12      4     glyph count
    16      4     offset of the codepoint index
    20      4     offset of the glyph data
    24      4     reserved
    28      4     reserved
    32      ...   index: glyph count * uint32 codepoint (ascending)
    ...     ...   glyph data: glyph count * 32 bytes (16 rows, 2 bytes per row,
                     little endian word, the most significant bit of a row is
                     the leftmost pixel)
"""

import argparse
import struct
import sys

MAGIC = b"KOF1"
CELL_W = 12
CELL_H = 16
ROW_BYTES = 2
GLYPH_BYTES = CELL_H * ROW_BYTES
SIZE_BOX = 24

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow is required: pip install pillow", file=sys.stderr)
    sys.exit(1)


def gb2312_codepoints():
    """All GB2312 level 1 and level 2 hanzi."""
    result = []
    for hi in range(0xA1, 0xFE):
        for lo in range(0xA1, 0xFE):
            try:
                ch = bytes([hi, lo]).decode("gb2312")
            except UnicodeDecodeError:
                continue
            result.append(ord(ch))
    return result


def jis_level1_codepoints():
    """JIS X 0208 level 1 kanji (rows 16..47)."""
    result = []
    for hi in range(0x30, 0x40):
        for lo in range(0xA1, 0xFF):
            try:
                ch = bytes([hi, lo]).decode("euc_jp")
            except UnicodeDecodeError:
                continue
            result.append(ord(ch))
    return result


def kana_codepoints():
    """Hiragana, katakana and the punctuation used by japanese text."""
    result = list(range(0x3041, 0x30FF))
    result += [0x3000, 0x3001, 0x3002, 0x300C, 0x300D, 0x300E, 0x300F,
               0x301C, 0x301D, 0x301E, 0x301F, 0x30FB, 0x30FC, 0x30FD, 0x30FE]
    result += list(range(0xFF01, 0xFF5F))
    return result


def latin_codepoints():
    """ASCII and latin-1 supplement, always present in every font."""
    return list(range(0x20, 0x7F)) + list(range(0xA0, 0x100))


def text_codepoints(paths):
    """Every non ascii character used by the given text files."""
    result = set()
    for path in paths:
        with open(path, "r", encoding="utf-8") as handle:
            for ch in handle.read():
                if ord(ch) > 0x7F:
                    result.add(ord(ch))
    return sorted(result)


class FontMaker:
    def __init__(self, ttf, size=16):
        self.font = ImageFont.truetype(ttf, size)

    def render(self, ch):
        """Render one character into a 12x16 bitmap (list of 16 row words)."""
        big = Image.new("L", (SIZE_BOX, SIZE_BOX), 0)
        draw = ImageDraw.Draw(big)
        try:
            draw.text((0, 0), ch, font=self.font, fill=255)
        except Exception:
            return None
        box = big.getbbox()
        if box is None:
            return None
        glyph = big.crop(box)
        scale = min(CELL_W / glyph.width, CELL_H / glyph.height)
        new_w = max(1, min(CELL_W, int(round(glyph.width * scale))))
        new_h = max(1, min(CELL_H, int(round(glyph.height * scale))))
        glyph = glyph.resize((new_w, new_h), Image.BILINEAR)
        cell = Image.new("L", (CELL_W, CELL_H), 0)
        cell.paste(glyph, ((CELL_W - new_w) // 2, (CELL_H - new_h) // 2))
        pixels = cell.load()
        rows = []
        for y in range(CELL_H):
            value = 0
            for x in range(CELL_W):
                if pixels[x, y] >= 96:
                    value |= 1 << (15 - x)
            rows.append(value)
        return rows

    def build(self, codepoints):
        glyphs = []
        kept = []
        for cp in codepoints:
            ch = chr(cp)
            rows = self.render(ch)
            if rows is None:
                continue
            glyphs.append(rows)
            kept.append(cp)
        return kept, glyphs


def write_font(path, codepoints, glyphs):
    index = b"".join(struct.pack("<I", cp) for cp in codepoints)
    data = b""
    for rows in glyphs:
        for value in rows:
            data += struct.pack("<H", value)
    header = struct.pack("<4sHHHHIII", MAGIC, 1, CELL_W, CELL_H, ROW_BYTES,
                         len(codepoints), 32, 32 + len(index))
    header += struct.pack("<I", 0)
    with open(path, "wb") as handle:
        handle.write(header + index + data)
    return len(header) + len(index) + len(data)


def split_glyph(rows):
    """Split a 12x16 glyph into the two 8x16 halves the kernel draws.

    The kernel draws text with 8 pixel wide cells, so a CJK character is
    drawn as an 8 pixel left half followed by a 4 pixel right half.
    """
    left = []
    right = []
    for row in rows:
        l = 0
        r = 0
        for c in range(8):
            if row & (1 << (15 - c)):
                l |= 1 << c
        for c in range(8, 12):
            if row & (1 << (15 - c)):
                r |= 1 << (c - 8)
        left.append(l)
        right.append(r)
    return left, right


def write_inc(path, codepoints, glyphs, label):
    """Write the font as a fasm include file for the kernel.

    The data is placed in the initialized global data section of the kernel,
    the kernel reaches it through a label, so that it stays valid no matter
    where the kernel image is loaded.
    """
    lines = []
    lines.append("; %s" % label)
    lines.append("; generated by tools/mkfont.py, do not edit")
    lines.append("%s_count equ %d" % (label, len(codepoints)))
    lines.append("iglobal")
    lines.append("%s_index:" % label)
    for cp in codepoints:
        lines.append("    dd 0x%08X" % cp)
    lines.append("%s_data:" % label)
    for rows in glyphs:
        left, right = split_glyph(rows)
        for value in left:
            lines.append("    db 0x%02X" % value)
        for value in right:
            lines.append("    db 0x%02X" % value)
    lines.append("%s_end:" % label)
    lines.append("endg")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ttf", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--inc")
    parser.add_argument("--label", default="cjk_font_sub")
    parser.add_argument("--set", default="subset",
                        choices=["subset", "gb2312", "jis", "latin"])
    parser.add_argument("--text", action="append", default=[])
    args = parser.parse_args()

    if args.set == "gb2312":
        codepoints = sorted(set(gb2312_codepoints()) | set(latin_codepoints()))
    elif args.set == "jis":
        codepoints = sorted(set(jis_level1_codepoints()) | set(kana_codepoints())
                            | set(latin_codepoints()))
    elif args.set == "latin":
        codepoints = latin_codepoints()
    else:
        codepoints = sorted(set(latin_codepoints())
                            | set(text_codepoints(args.text)))

    maker = FontMaker(args.ttf)
    kept, glyphs = maker.build(codepoints)
    size = write_font(args.out, kept, glyphs)
    if args.inc:
        write_inc(args.inc, kept, glyphs, args.label)
    print("%s: %d glyphs, %d bytes" % (args.out, len(kept), size))


if __name__ == "__main__":
    main()
