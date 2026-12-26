#!/usr/bin/env python3
"""Builds the four fonts of Vernier from the data in design/.

    uv run --with fonttools --with numpy --with skia-pathops build_vernier.py [folder]

The letters, digits and signs are the outlines of Milford Bold by Roger White (1994, public domain), cleaned by
tools/clean_milford.py. This script changes a few of them (open 6 and 9, longer tail of Q, foot on l), makes them narrower with
the right stroke thickness, adds accents, and writes the fonts. Arrows, @, padlocks and the other symbols are Vernier's own,
from design/own-signs.json. ORIGIN.md tells the whole story.

Copyright 2026 Stian Eklund (https://github.com/stianeklund)
This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org
"""
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

from fontTools.fontBuilder import FontBuilder
from fontTools.misc.roundTools import otRound
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otBase import ValueRecord

from clean_milford import path_area
from shapes import (backwards, box, columns, copy, heavier, merged, move, oval, parse, polygon, profile, rectangle, set_columns, shorten_end,
                    transform, with_extremes)

VERSION = "2.100"
CAPITAL, SMALL = 740, 560   # heights of the flat letters
UPM = 1000
ROOM = 46                   # the least room between two kerned letters: a pixel at 22 px

# narrow      horizontal scale of the letters, against Milford Bold
# stem        change of the thickness of upright strokes after that
# weight      more thickness on top of stem. Letters with little room inside get less of it (WEIGHT_SHARE)
# side        change of the room on each side: capitals, small letters
# pitch       distance between the left edges of the outer stems of H and n. None: as in Milford
# figures     width of a digit, scale and stem change of the digits (level: of level strokes)
# own         which set of Vernier's own signs
CUTS = {
    "bold": {"family": "Vernier", "file": "Vernier-Bold", "metrics": (800, -200), "own": "bold",
             "description": "Narrow bold digits for the frequency of a radio, and light letters for notes.",
             "narrow": 0.835, "stem": -8, "weight": 21, "side": (-2, 1), "pitch": (333, 250),
             "figures": {"width": 528, "narrow": 0.94, "stem": 7, "level": 8},
             "widths": {".": 333, ":": 278, " ": 250}},
    "text": {"family": "Vernier Text", "file": "VernierText-Bold", "metrics": (950, -250), "own": "text",
             "description": "Vernier for labels and small text.",
             "narrow": 0.855, "stem": 2, "weight": 20, "side": (1, 4), "pitch": (338, 258),
             "figures": {"width": 508, "narrow": 0.86, "stem": 20, "level": 0},
             "widths": {" ": 230}},
    "wide": {"family": "Vernier Wide", "file": "VernierWide-Bold", "metrics": (950, -250), "own": "wide",
             "description": "Vernier for labels with room around them.",
             "narrow": 1.0, "stem": 0, "weight": 0, "side": (0, 0), "pitch": (None, None),
             "figures": {"width": 584, "narrow": 1.0, "stem": 0, "level": 0},
             "widths": {" ": 262}},
    "keys": {"family": "Vernier Keys", "file": "VernierKeys-Bold", "metrics": (950, -250), "own": "wide",
             "description": "Vernier for large words and numbers on keys.",
             "narrow": 0.92, "stem": 13, "weight": 0, "side": (0, 0), "pitch": (None, None),
             "figures": {"width": 548, "narrow": 0.92, "stem": 13, "level": 0},
             "widths": {" ": 262}},
}

# Share of the weight for letters with little room inside, or with three strokes beside each other
WEIGHT_SHARE = {**dict.fromkeys("NKkxXSGQ", 0.9), **dict.fromkeys("egsBR&%$#@€8ø", 0.8), **dict.fromkeys("ÆŒ", 0.7),
                **dict.fromkeys("mwMW", 0.55), **dict.fromkeys("æœ", 0.4), "a": 0.35}
# These also become wider with the weight: share of their width for each unit
WEIGHT_WIDENS = {"a": 0.0016, **dict.fromkeys("æmMW", 0.0012), **dict.fromkeys("e&%ø", 0.0006)}

ACCENTED = "ÀÁÂÃÄÅÈÉÊËÌÍÎÏÑÒÓÔÕÖÙÚÛÜÝŠŽŸàáâãäåèéêëìíîïñòóôõöùúûüýÿšž"
ACCENTS = {"\u0300": "À", "\u0301": "Á", "\u0302": "Â", "\u0303": "Ã", "\u0308": "Ä", "\u030c": "Š"}
ACCENTS_SMALL = {"\u0300": "à", "\u0301": "á", "\u0302": "â", "\u0303": "ã", "\u0308": "ä", "\u030c": "š"}
SPECIAL_NARROW = {"%": 0.90, "&": 0.95, "#": 0.80, "W": 0.96, "—": 1, "™": 1}     # these are wide in Milford, for their share of a label
TALL = {"|": (-253, 753), "(": (-200, 773), ")": (-200, 773), "$": (-120, 803)}      # bottom and top. They decide the line height in the firmware
FIGURE_SIGNS = "+=×÷±<>¬"   # as wide as a digit
ONE_BY_ONE = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!\"#$%&'()*,-./:;?[\\]^`{|}~¡¢£¥§©«®°·»¿"
              "ÆÇÐØÞßæçðøþ‘’“”‚„•‹›™Œœªº¨¯´¸¦¶¤")

# Drawn again on Milford's points, with even handles: the curves of the scan have a corner there. It shows in large digits
SMOOTH = {
    "2": "M 216.2 114 L 524 114 L 524 0 L 50.4 0 C 35.2 322.1 372 374.7 372 534 C 372 612 344 649 288 649 C 232 649 207 606 207 526.5 L 207 498 "
         "L 54.7 498 C 60 676 138 752 304 752 C 446 752 535 676 535 536.5 C 535 367.1 305.3 298.4 216.2 114 Z",
    "3": "M 48 250 L 199 250 L 199 209.8 C 199 136 228 90 286 90 C 348 90 374 138 374 241.1 C 374 305 349.8 346 300 346 L 213 346 L 213 442 "
         "C 304.8 442 362 457.3 362 542.2 C 362 610 338 646 288 646 C 234 646 206 606 206 525 L 57 525 L 57 600 C 57 700 134 752 278 752 "
         "C 438 752 518 680 518 566.9 C 518 478.5 485.1 420.3 412.9 399.1 C 508 376 537 296 537 205.1 C 537 70 452 -12 304 -12 "
         "C 128 -12 48 72 48 235.5 Z",
    "5": "M 44.4 236 L 197.2 236 C 197.2 138 220 91 276 91 C 346 91 368 142 368 264 C 368 358 338 404 279 404 C 234 404 197 386 193.2 345 "
         "L 53.5 345 L 76.1 740 L 490 740 L 490 626 L 197.2 626 L 187.1 465.8 C 220 492 264 507 312 507 C 452 507 531 424 531 268 "
         "C 531 88 452 -12 284 -12 C 124 -12 44.4 76 44.4 236 Z",
    "6": "M 512.2 579 L 363.2 579 C 363.2 628 338 649 292 649 C 238 649 211 606 211 536 L 211 450 C 244 484 290 500 342 500 "
         "C 474 500 532 402 532 244 C 532 80 456 -12 308 -12 C 128 -12 51 88 51 292.4 L 51 416.3 C 51 670.3 113.5 752 308 752 "
         "C 436 752 512.2 700 512.2 579 Z M 369 286.8 C 369 360.8 333.5 390 290 390 C 246.5 390 211 360.8 211 286.8 L 211 199.2 "
         "C 211 125.2 246.5 96 290 96 C 333.5 96 369 125.2 369 199.2 Z",
    "a": "M 525.7 0 L 375 0 C 366 16 362 34 360.4 54 C 317.2 0.9 262.7 -12 192.1 -12 C 121.3 -12 52 40.6 52 161.5 C 52 346 356 321.8 356 423.5 "
         "C 356 469.1 323 480 279.3 480 C 223.6 480 208.3 442.9 206 390 L 60.3 390 C 60.3 549.4 171.2 572 298.4 572 C 465.8 572 500 532 500 380 "
         "L 500 184.5 C 500 110 502 38 525.7 0 Z M 356 292.7 C 316 270.9 207 240.7 207 154.4 C 207 107.4 233.4 84 283.3 84 "
         "C 341.1 84 356 164.3 356 221 L 356 292.7 Z",
    "u": "M 498 0 L 348 0 L 348 56 C 306 6 256 -12 194 -12 C 100 -12 67 48 67 190 L 67 560 L 211 560 L 211 173.4 C 211 122.3 232 97 280 97 "
         "C 332 97 345 136 345 226 L 345 560 L 498 560 Z",
}


def load_master():
    data = json.loads((ROOT / "design/milford-bold-clean.json").read_text(encoding="utf8"))
    return {c: (g["width"], parse(g["path"])) for c, g in data.items()}


def edit_master(m):
    """What is drawn differently from Milford, before the letters are made narrower"""
    for c, path in SMOOTH.items():
        m[c] = (m[c][0], parse(path))
    # 6: the end of the stroke stops earlier, so that the opening is larger. 9 is the 6 turned round
    width, six = m["6"]
    six = [shorten_end(six[0], 579, 612), six[1]]
    m["6"] = (width, six)
    m["9"] = (width, transform(transform(six, sx=-1, dx=width), sy=-1, dy=740))
    # Q: a tail that is still there at 16 px
    width, q = m["Q"]
    reach = lambda p: [p[0] + 34, p[1] - 30] if p[1] < 5 and p[0] > 560 else p
    m["Q"] = (width, [[[reach(p) for p in g] for g in c] for c in q])
    # l: the foot of t, to tell it from I
    width, (t,) = m["t"]
    left, right = 75, 219                       # the stem of l
    i = next(i for i, g in enumerate(t) if len(g) == 2 and g[0][1] == 468 and g[0][0] > 200)
    foot = t[i:] + t[:1]                        # from the bar of t down its right side to the tip and the bottom
    stem_right = foot[0][1][0] if len(foot[0]) == 2 else foot[0][-1][0]
    down = [g for g in t[i + 1:]]
    x_right = down[0][0][0]
    longer = 14                                 # the foot is a little longer than that of t
    tip = max(p[0] for g in down for p in g) + longer
    dx = right - x_right
    side = [[p[0] + dx, p[1]] for p in down[0]]
    side[0][1] = CAPITAL
    low = [[[p[0] + dx + (longer if p[0] > x_right + 20 else 0), p[1]] for p in g] for g in down[1:]]
    end = low[-1][-1]                           # where the foot meets the baseline
    r = 95
    m["l"] = (tip + dx + 22, [[side, *low, [end, [left + r, 0]],
                               [[left + r, 0], [left + r * 0.4, 0], [left, r * 0.42], [left, r]],
                               [[left, r], [left, CAPITAL]], [[left, CAPITAL], [right, CAPITAL]]]])
    return m


def small_figure(contours, size, narrow, stem, level):
    """A digit for ½, ² and ³: smaller, but the strokes (changed by stem and level) are not smaller by as much"""
    out = heavier(transform(contours, sx=size * narrow, sy=size), stem, level)
    x0, y0, x1, y1 = box(out)
    s = CAPITAL * size / (y1 - y0)
    return x1 - x0, transform(out, sy=s, dx=-x0, dy=-y0 * s)


class Cut:
    def __init__(self, name, master, own, kerning):
        self.p, self.m, self.own, self.pairs = CUTS[name], master, own[CUTS[name]["own"]], kerning
        self.glyphs = {}
        self.make()

    def put(self, char, width, contours):
        self.glyphs[char if isinstance(char, str) else chr(char)] = (otRound(width), with_extremes(contours))

    def centred(self, char, width, contours):
        x0, _, x1, _ = box(contours)
        self.put(char, width, transform(contours, dx=(width - x0 - x1) / 2))

    def scaled(self, char, contours=None, extra=1.0):
        width, shape = self.m[char] if contours is None else (0, contours)
        weight, narrow = self.p["weight"], self.p["narrow"]
        s = narrow * (1 + WEIGHT_WIDENS.get(char, 0) * weight) * (1 - (1 - extra) * (1 if narrow < 1 else 0.6))
        stem = self.p["stem"] + weight * WEIGHT_SHARE.get(char, 1.0)
        return width * s, heavier(transform(copy(shape), sx=s), stem + (6 if extra < 1 and narrow < 1 else 0), 0)

    def letter(self, char):
        width, shape = self.scaled(char, extra=SPECIAL_NARROW.get(char, 1.0))
        side = self.p["side"][0 if char.isupper() else 1] if char.isalpha() else 0
        if char.isalpha():
            x0, _, x1, _ = box(shape)
            shape, width = transform(shape, dx=side), width + 2 * side
            pitch = self.p["pitch"][0 if char.isupper() else 1]
            stems = columns(shape)
            if len(stems) > 1:
                first, last = stems[0], stems[-1]
                outer = first[0] < box(shape)[0] + 4 and last[1] > box(shape)[2] - 8
                here = last[0] - first[0]
                if pitch and outer and char not in "Mmæœ" and abs(here - pitch) < 14:
                    table = {a: a for a in first}
                    for e in last:
                        table[e] = e + pitch - here
                    shape = set_columns(shape, table)
                    width += pitch - here
        return width, shape

    def figure(self, char):
        f = self.p["figures"]
        width, shape = self.m[char]
        shape = heavier(transform(copy(shape), sx=f["narrow"]), f["stem"], f["level"])
        d = f["level"] / 2                                      # heights stay
        shape = move(shape, "y", {-12 - d: -12, 0 - d: 0, CAPITAL + d: CAPITAL, 752 + d: 752}) if d else shape
        x0, _, x1, _ = box(shape)
        shift = (f["width"] - width * f["narrow"]) / 2          # the place it has in Milford
        if char == "1":
            shift = (f["width"] - x0 - x1) / 2 - 6
        return f["width"], transform(shape, dx=shift)

    def make(self):
        p, figure = self.p, self.p["figures"]["width"]
        for c in "0123456789":
            self.put(c, *self.figure(c))
        for c in ONE_BY_ONE:
            width, shape = self.letter(c)
            if c in TALL:
                (low, high), (_, y0, _, y1) = TALL[c], box(shape)
                k = (high - low) / (y1 - y0)
                shape = transform(shape, sy=k, dy=low - y0 * k)
            if c in p["widths"]:
                self.centred(c, p["widths"][c], shape)
            else:
                self.put(c, width, shape)
        self.accented()
        self.figure_signs(figure)
        self.small_figures()
        self.greek(figure)
        # Vernier's own
        for code, g in self.own.items():
            self.put(int(code, 16), g["width"], parse(g["path"]))
        self.glyphs[chr(0x3A9)] = self.glyphs[chr(0x2126)]
        self.glyphs[chr(0x2206)] = self.glyphs[chr(0x394)]
        self.glyphs[chr(0x2219)] = self.glyphs["·"]
        # Spaces
        for code, w in ((0x20, p["widths"][" "]), (0xA0, p["widths"][" "]), (0x2007, figure), (0x2008, self.glyphs["."][0])):
            self.put(code, w, [])
        # Zero with a stroke, private code
        w, zero = self.glyphs["0"]
        a, b = columns([c for c in zero])[0][1], columns(zero)[-1][0]
        self.put(0xE030, w, copy(zero) + [polygon((a - 8, 250), (a - 8, 330), (b + 8, 490), (b + 8, 410))])
        for c in "\ue030µμ€½¼¾":
            w, shape = self.glyphs[c]
            self.put(c, w, merged(shape))

    def accent(self, mark, capital):
        source = (ACCENTS if capital else ACCENTS_SMALL)[mark]
        low = 745 if capital else 590
        parts = [c for c in self.m[source][1] if min(q[1] for g in c for q in g) > low]
        return self.scaled(None, parts)[1]

    def accented(self):
        dotless = [c for c in self.glyphs["i"][1] if min(q[1] for g in c for q in g) < 500]
        for c in ACCENTED:
            base, mark = unicodedata.normalize("NFD", c)
            capital = c.isupper()
            width, shape = self.glyphs[base]
            shape = copy(dotless if base == "i" else shape)
            x0, _, x1, _ = box(shape)
            middle = (x0 + x1) / 2
            if base in "Aa" or base == "y" or base == "Y":
                middle = width / 2
            if mark == "\u030a":
                half, wall, floor = (100, 45, 46) if self.p["narrow"] < 1 else (108, 54, 46)
                y0, y1 = (760, 956) if capital else (592, 788)
                parts = [oval(middle - half, y0, middle + half, y1), oval(middle - half + wall, y0 + floor, middle + half - wall, y1 - floor, hole=True)]
            else:
                parts = self.accent(mark, capital)
                a0, _, a1, _ = box(parts)
                lean = {"\u0300": -12, "\u0301": 12}.get(mark, 0)
                parts = transform(parts, dx=middle - (a0 + a1) / 2 + lean)
                a0, _, a1, _ = box(parts)
                if base in "iI" and (a0 < 2 or a1 > width - 2):      # room for wide accents
                    more = max(2 - a0, a1 - width + 2)
                    shape, parts, width = transform(shape, dx=more), transform(parts, dx=more), width + 2 * more
            self.put(c, width, shape + parts)

    def figure_signs(self, figure):
        plus = self.m["+"][1]
        x0, y0, x1, y1 = box(plus)
        for c in FIGURE_SIGNS:
            shape = self.m[c][1]
            a, _, b, _ = box(shape)
            s = min(self.p["narrow"], (figure - 56) / (b - a))
            self.centred(c, figure, heavier(transform(copy(shape), sx=s), (1 - s) * 40))
        a, _, b, _ = box(self.glyphs["+"][1])
        bar = sorted({q[1] for g in self.glyphs["="][1][0] for q in g})
        ys = sorted({round(q[1]) for c in plus for g in c for q in g})
        self.put(0x2212, figure, [rectangle(a, ys[1], b, ys[2])])
        _, y0, _, y1 = box(self.glyphs["-"][1])
        self.put("–", figure, [rectangle(24, y0, figure - 24, y1)])
        self.put("—", 1000, [rectangle(24, y0, 976, y1)])
        self.put("_", figure, [rectangle(0, -150, figure, -75)])
        # three periods in 690 to 780 units
        x0, y0, x1, y1 = box(self.glyphs["."][1])
        step = 230 if self.p["narrow"] < 1 else 260
        self.put("…", 3 * step, [rectangle(step * (i + 0.5) - (x1 - x0) / 2, y0, step * (i + 0.5) + (x1 - x0) / 2, y1) for i in range(3)])

    def small_figures(self):
        stem = 140 if self.p["narrow"] < 1 else 163
        raised = {c: small_figure(self.glyphs[c][1], 0.60, 0.98, stem * 0.24, 13) for c in "1234"}
        for c, d in zip("¹²³", "123"):
            w, shape = raised[d]
            self.put(c, w + 60, transform(shape, dx=30, dy=CAPITAL * 0.4))
        size, edge, lean, thick = 0.56, 22, 260, 60
        s = {c: small_figure(self.glyphs[c][1], size, 0.90, stem * 0.18, 8) for c in "1234"}
        for c, (a, b) in {"½": "12", "¼": "14", "¾": "34"}.items():
            width = otRound(raised[a][0] + raised[b][0] + (253 if a == "1" else 223))
            top = transform(s[a][1], dx=edge, dy=CAPITAL * (1 - size))
            low = transform(s[b][1], dx=width - edge - s[b][0])
            slash = [polygon((0, 0), (lean, CAPITAL), (lean + thick, CAPITAL), (thick, 0))]
            # The slash has the same room on both sides
            (_, end), (left, right), (start, _) = (profile(q, reach=0) for q in (top, slash, low))
            before, after = (left - end)[end > 0].min(), (start - right)[start < 5000].min()
            self.put(c, width, top + transform(slash, dx=float(after - before) / 2) + low)

    def greek(self, figure):
        # mu: u with its left stem down to the depth of p
        width, u = self.glyphs["u"]
        left, right = columns(u)[0]
        depth = box(self.glyphs["p"][1])[1]
        mu = copy(u) + [rectangle(left, depth, right, 200)]
        self.put(0xB5, width, mu)
        self.put(0x3BC, width, mu)
        # euro: C, narrow, with two bars
        width, c = self.glyphs["C"]
        x0, _, x1, _ = box(c)
        s = (figure - 76) / (x1 - x0)
        stem = columns(c)[0]
        c = heavier(transform(c, sx=s), (1 - s) * (stem[1] - stem[0]))
        x0, _, x1, _ = box(c)
        c = transform(c, dx=figure - 26 - x1)
        x0 = box(c)[0]
        self.put("€", figure, c + [rectangle(6, y, x0 + (x1 - x0) * 0.66, y + 76) for y in (272, 392)])

    def kerning(self):
        """Milford's own pairs, also for accented letters. Never a digit"""
        same = {}
        for c in self.glyphs:
            base = unicodedata.normalize("NFD", c)[0]
            left = {"Æ": "E", "Œ": "E", "Ø": "O", "Ð": "D", "ø": "o", "œ": "e", "æ": "e", "Ç": "C", "ç": "c"}.get(c, base)
            right = {"Æ": "", "Œ": "O", "Ø": "O", "ø": "o", "œ": "o", "æ": "a"}.get(c, base)
            same[c] = (left, right)
        # Milford's pairs are for print. On a screen some letters would touch, so a pair keeps ROOM between its outlines
        out, side, s = {}, {}, self.p["narrow"]
        for c in same:
            if self.glyphs[c][1] and not c.isdigit():
                side[c] = profile(self.glyphs[c][1])
        for a, (left, _) in same.items():
            row = {}
            for b, (_, right) in same.items():
                v = round(self.pairs.get((left, right), 0) * s)
                if v < 0:
                    gap = self.glyphs[a][0] + float((side[b][0] - side[a][1]).min())
                    v = min(0, max(v, round(ROOM - gap), -90))
                if abs(v) >= 5:
                    row[b] = v
            if row:
                out[a] = row
        return out


def load_kerning():
    font = TTFont(ROOT / "sources/milford/MilfordBold-Mp7P.ttf")
    char = {g: chr(c) for c, g in reversed(font.getBestCmap().items())}
    scale = 1000 / font["head"].unitsPerEm * CAPITAL / 752
    good = lambda c: c and len(c) == 1 and (c.isalpha() and ord(c) < 0x7F or c in ".,-'")
    return {(char.get(a), char.get(b)): v * scale for t in font["kern"].kernTables for (a, b), v in t.kernTable.items()
            if good(char.get(a)) and good(char.get(b))}


def kerning_table(order, name, kerning):
    """GPOS with one lookup and one table of pairs: the form that browsers, desktop programs and lv_font_conv all read"""
    index = {n: i for i, n in enumerate(order)}
    pos = ot.PairPos()
    pos.Format, pos.ValueFormat1, pos.ValueFormat2 = 1, 4, 0
    pos.Coverage = ot.Coverage()
    pos.Coverage.glyphs = sorted((name[c] for c in kerning), key=index.get)
    char = {n: c for c, n in name.items()}
    pos.PairSet = []
    for left in pos.Coverage.glyphs:
        s = ot.PairSet()
        s.PairValueRecord = []
        for right in sorted((name[c] for c in kerning[char[left]]), key=index.get):
            r = ot.PairValueRecord()
            r.SecondGlyph, r.Value1 = right, ValueRecord()
            r.Value1.XAdvance = kerning[char[left]][char[right]]
            s.PairValueRecord.append(r)
        s.PairValueCount = len(s.PairValueRecord)
        pos.PairSet.append(s)
    pos.PairSetCount = len(pos.PairSet)
    lookup = ot.Lookup()
    lookup.LookupType, lookup.LookupFlag, lookup.SubTable, lookup.SubTableCount = 2, 0, [pos], 1
    feature = ot.FeatureRecord()
    feature.FeatureTag, feature.Feature = "kern", ot.Feature()
    feature.Feature.FeatureParams, feature.Feature.LookupListIndex, feature.Feature.LookupCount = None, [0], 1
    scripts = []
    for tag in ("DFLT", "latn"):
        r = ot.ScriptRecord()
        r.ScriptTag, r.Script = tag, ot.Script()
        lang = r.Script.DefaultLangSys = ot.DefaultLangSys()
        lang.LookupOrder, lang.ReqFeatureIndex, lang.FeatureIndex, lang.FeatureCount = None, 0xFFFF, [0], 1
        r.Script.LangSysRecord, r.Script.LangSysCount = [], 0
        scripts.append(r)
    gpos = newTable("GPOS")
    gpos.table = ot.GPOS()
    gpos.table.Version = 0x00010000
    gpos.table.ScriptList, gpos.table.FeatureList, gpos.table.LookupList = ot.ScriptList(), ot.FeatureList(), ot.LookupList()
    gpos.table.ScriptList.ScriptRecord, gpos.table.ScriptList.ScriptCount = scripts, 2
    gpos.table.FeatureList.FeatureRecord, gpos.table.FeatureList.FeatureCount = [feature], 1
    gpos.table.LookupList.Lookup, gpos.table.LookupList.LookupCount = [lookup], 1
    return gpos


def draw(width, contours):
    pen, xs, ys = T2CharStringPen(width, None), [], []
    for c in contours:
        q = [[(otRound(p[0]), otRound(p[1])) for p in g] for g in reversed([g[::-1] for g in c])]     # outer lines counter-clockwise
        pen.moveTo(q[0][0])
        for i, g in enumerate(q):
            xs += [p[0] for p in g]
            ys += [p[1] for p in g]
            if len(g) == 4:
                pen.curveTo(*g[1:])
            elif i < len(q) - 1 and g[1] != g[0]:
                pen.lineTo(g[1])
        pen.closePath()
    return pen.getCharString(), (width, min(xs, default=0)), ys


def build_otf(cut, folder):
    p = cut.p
    name = {}
    for c in cut.glyphs:
        name[c] = f"uni{ord(c):04X}"
    order = [".notdef", *(name[c] for c in sorted(cut.glyphs))]
    shapes = {".notdef": draw(460, [rectangle(50, 0, 410, 740), backwards([rectangle(110, 60, 350, 680)])[0]])}
    for c, (width, contours) in cut.glyphs.items():
        own = f"{ord(c):04X}" in cut.own or c in "\u03a9\u2206"
        shapes[name[c]] = draw(width, backwards(contours) if own else contours)
    ys = [y for _, _, points in shapes.values() for y in points]
    ps_name, full_name = p["file"], p["family"] + " Bold"
    fb = FontBuilder(UPM, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({ord(c): n for c, n in name.items()})
    fb.setupCFF(ps_name, {"FullName": full_name, "FamilyName": p["family"], "Weight": "Bold", "version": VERSION}, {n: s[0] for n, s in shapes.items()}, {})
    fb.setupHorizontalMetrics({n: s[1] for n, s in shapes.items()})
    up, down = p["metrics"]
    fb.setupHorizontalHeader(ascent=up, descent=down)
    fb.setupNameTable({
        "copyright": "Copyright 2026 Stian Eklund (https://github.com/stianeklund). The letters and digits are based on Milford by Roger White, 1994, who declared it public domain.",
        "familyName": p["family"], "styleName": "Bold", "uniqueFontIdentifier": f"{VERSION};{ps_name}", "fullName": full_name,
        "psName": ps_name, "designer": "Roger White (Milford, 1994), Stian Eklund", "description": p["description"],
        "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org",
        "licenseInfoURL": "https://openfontlicense.org", "version": f"Version {VERSION}"})
    fb.setupOS2(sTypoAscender=up, sTypoDescender=down, usWinAscent=max(ys), usWinDescent=-min(ys), sxHeight=SMALL, sCapHeight=CAPITAL,
                usWeightClass=700, fsSelection=32, fsType=0)
    fb.setupPost()
    kerning = cut.kerning()
    fb.font["GPOS"] = kerning_table(order, name, kerning)
    head = fb.font["head"]
    head.macStyle, head.fontRevision, head.created, head.modified = 1, float(VERSION), 3881088000, 3881088000
    fb.font.recalcTimestamp = False
    target = Path(folder) / f"{ps_name}.otf"
    fb.save(target)
    print(f"{target.name}: {len(order)} glyphs, {sum(map(len, kerning.values()))} kerned pairs")


if __name__ == "__main__":
    master, own, kerning = edit_master(load_master()), json.loads((ROOT / "design/own-signs.json").read_text(encoding="utf8")), load_kerning()
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    folder.mkdir(exist_ok=True, parents=True)
    for cut in CUTS:
        build_otf(Cut(cut, master, own, kerning), folder)
