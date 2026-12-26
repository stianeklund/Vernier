#!/usr/bin/env python3
"""Makes vernier-demo.html from the files in demo/ and the finished fonts. The page needs no other file and no network.

    uv run --with fonttools tools/make_demo.py
"""
import base64
import json
import unicodedata
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ("fonts.js", "specimen.js", "inspector.js", "downloads.js",
           "drawing.js", "fitting.js", "changes.js", "stage.js", "panel.js", "tool.js", "versions.js")
CUTS = (("Vernier", "Vernier-Bold.otf", "For the frequency and the clock"),
        ("Vernier Text", "VernierText-Bold.otf", "For labels in tight places"),
        ("Vernier Wide", "VernierWide-Bold.otf", "For labels with room around them"),
        ("Vernier Keys", "VernierKeys-Bold.otf", "For large words and numbers on keys"))
TEXTS = (("OFL.txt", "The license"), ("ORIGIN.md", "Where the outlines come from, and what was changed"))
OWN_NAMES = {0xE000: "Padlock, closed", 0xE001: "Padlock, open", 0xE010: "Gear", 0xE011: "Main screen", 0xE012: "Meters", 0xE013: "Display",
             0xE014: "Antenna", 0xE015: "CW", 0xE016: "Audio", 0xE017: "Macros", 0xE018: "CAT and transverter", 0xE030: "Slashed zero"}
GROUPS = (("Digits", lambda c: c in "0123456789"),
          ("Capitals", lambda c: "A" <= c <= "Z"),
          ("Small letters", lambda c: "a" <= c <= "z"),
          ("Other letters", lambda c: "\x7f" < c < "\u0180" and unicodedata.category(c) in ("Lu", "Ll") and c != "\xb5"),
          ("Symbols for a display", lambda c: "\ue000" <= c <= "\ue0ff"),
          ("Signs", lambda c: True))


class PathPen(BasePen):
    """Writes an outline as an SVG path with only M, L, C and Z"""

    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.path = ""

    def add(self, command, *points):
        self.path += command + " ".join(f"{x:g} {y:g}" for x, y in points)

    def _moveTo(self, p):
        self.add("M", p)

    def _lineTo(self, p):
        self.add("L", p)

    def _curveToOne(self, a, b, c):
        self.add("C", a, b, c)

    def _closePath(self):
        self.path += "Z"


def cut_data(name, file, use):
    font = TTFont(ROOT / file)
    shapes, glyphs = font.getGlyphSet(), {}
    for code, glyph in font.getBestCmap().items():
        pen = PathPen(shapes)
        shapes[glyph].draw(pen)
        glyphs[chr(code)] = [font["hmtx"][glyph][0], pen.path]
    return {"name": name, "file": file, "use": use, "base64": base64.b64encode((ROOT / file).read_bytes()).decode(),
            "capitals": font["OS/2"].sCapHeight, "xHeight": font["OS/2"].sxHeight, "glyphs": glyphs}


def character_name(c):
    return OWN_NAMES.get(ord(c)) or unicodedata.name(c).capitalize()


def grouped(characters):
    groups = {title: [] for title, _ in GROUPS}
    for c in sorted(characters):
        groups[next(title for title, fits in GROUPS if fits(c))].append(c)
    return list(groups.items())


def screen_data(folder):
    """The kinds of text, and every screen with its texts and its picture without them"""
    screens = json.loads((folder / "screens.json").read_text(encoding="utf-8"))
    return {"roles": json.loads((folder / "roles.json").read_text(encoding="utf-8")), "screens": screens,
            "pictures": {name: {display: base64.b64encode((folder / "screens" / display / f"{name}.png").read_bytes()).decode() for display in both}
                         for name, both in screens.items()}}


def make():
    folder = ROOT / "demo"
    version = f"{TTFont(ROOT / CUTS[0][1])['head'].fontRevision:.3f}"
    cuts = [cut_data(*cut) for cut in CUTS]
    characters = cuts[0]["glyphs"]
    data = {"cuts": cuts, "names": {c: character_name(c) for c in characters}, "groups": grouped(characters),
            "texts": [(name, use, (ROOT / name).read_text(encoding="utf-8")) for name, use in TEXTS], "version": version, **screen_data(folder)}
    parts = {"VERSION": version, "STYLE": (folder / "page.css").read_text(encoding="utf-8"),
             "SCRIPT": "\n".join((folder / name).read_text(encoding="utf-8") for name in SCRIPTS),
             "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    page = (folder / "page.html").read_text(encoding="utf-8")
    for name, text in parts.items():
        page = page.replace("{{%s}}" % name, text)
    (ROOT / "vernier-demo.html").write_text(page, encoding="utf-8", newline="\n")
    print(f"vernier-demo.html: {len(page.encode()) // 1024} KB, {len(characters)} characters")


if __name__ == "__main__":
    make()
