#!/usr/bin/env python3
"""Compares two versions of the fonts: every outline, advance, kerning pair and vertical metric.

    python tools/compare_fonts.py OLD_FOLDER NEW_FOLDER [characters that may have another outline]

Ends with an error if anything else is different.
"""
import sys
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

FILES = ("Vernier-Bold.otf", "VernierText-Bold.otf", "VernierWide-Bold.otf", "VernierKeys-Bold.otf")
METRICS = {"hhea": ("ascent", "descent", "lineGap"),
           "OS/2": ("sTypoAscender", "sTypoDescender", "sTypoLineGap", "usWinAscent", "usWinDescent", "sCapHeight", "sxHeight", "usWeightClass"),
           "head": ("unitsPerEm",)}


def content(path):
    font = TTFont(path)
    shapes, outlines = font.getGlyphSet(), {}
    for code, name in font.getBestCmap().items():
        pen = RecordingPen()
        shapes[name].draw(pen)
        outlines[chr(code)] = pen.value
    char = {name: chr(code) for code, name in font.getBestCmap().items()}
    advances = {char[n]: font["hmtx"][n][0] for n in char}
    pairs = {}
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for table in lookup.SubTable:
            for first, row in zip(table.Coverage.glyphs, table.PairSet):
                for r in row.PairValueRecord:
                    pairs[char[first], char[r.SecondGlyph]] = r.Value1.XAdvance
    metrics = {(t, k): getattr(font[t], k) for t, keys in METRICS.items() for k in keys}
    return outlines, {"advances": advances, "kerning pairs": pairs, "vertical metrics": metrics}


if __name__ == "__main__":
    old, new, allowed = Path(sys.argv[1]), Path(sys.argv[2]), set("".join(sys.argv[3:]))
    failed = False
    for file in FILES:
        if not (old / file).exists():
            print(f"{file}: only in the new version")
            continue
        (shapes, values), (new_shapes, new_values) = content(old / file), content(new / file)
        changed = sorted(c for c in shapes.keys() | new_shapes.keys() if shapes.get(c) != new_shapes.get(c))
        failed |= not set(changed) <= allowed
        print(f"{file}: {len(shapes)} characters, {len(shapes) - len(changed)} with the same outline, changed: {' '.join(changed) or 'none'}")
        for what, a in values.items():
            different = [k for k in a.keys() | new_values[what].keys() if a.get(k) != new_values[what].get(k)]
            failed |= bool(different)
            print(f"  {len(a)} {what}: {'all the same' if not different else 'DIFFERENT ' + str(different[:10])}")
    sys.exit(1 if failed else 0)
