"""Widths and pictures of texts, worked out as the firmware does it: letters on whole pixels, widths in 1/16 pixel."""
import functools
import math

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

FILES = {"Vernier": "Vernier-Bold.otf", "Vernier Text": "VernierText-Bold.otf", "Vernier Wide": "VernierWide-Bold.otf",
         "Vernier Keys": "VernierKeys-Bold.otf"}
CAPITALS = 0.74  # Their height, as a share of the size


def px(value):
    return math.floor(value + 0.501)


class Letters:
    def __init__(self, root):
        self.root = root
        self.fonts = {name: TTFont(root / file) for name, file in FILES.items()}
        self.names = {name: font.getBestCmap() for name, font in self.fonts.items()}
        self.kerning = {name: kerning(font) for name, font in self.fonts.items()}

    @functools.lru_cache(None)
    def face(self, cut, pixels):
        return ImageFont.truetype(str(self.root / FILES[cut]), pixels, layout_engine=ImageFont.Layout.BASIC)

    def steps(self, text, cut, pixels):
        """From every letter to the next one, in pixels"""
        names, font = [self.names[cut][ord(c)] for c in text], self.fonts[cut]
        clock = cut == "Vernier" and pixels >= 40  # Its letters are a whole number of pixels apart, without kerning
        for name, after in zip(names, [*names[1:], None]):
            advance = round(font["hmtx"][name][0] * pixels / 1000 * 16) / 16
            pair = round(self.kerning[cut](name, after) * pixels / 1000 * 16) / 16 if after else 0
            yield math.floor(advance + 0.5) if clock else advance + pair

    def width(self, text, cut, size, scale):
        return sum(self.steps(text, cut, round(size * scale))) / scale


def kerning(font):
    tables = [t.ExtSubTable if t.LookupType == 9 else t for lookup in font["GPOS"].table.LookupList.Lookup for t in lookup.SubTable]
    tables = [t for t in tables if t.LookupType == 2]

    @functools.lru_cache(None)
    def pair(left, right):
        for t in tables:
            if left not in t.Coverage.glyphs:
                continue
            if t.Format == 1:
                for record in t.PairSet[t.Coverage.glyphs.index(left)].PairValueRecord:
                    if record.SecondGlyph == right:
                        return record.Value1.XAdvance
                continue
            value = t.Class1Record[t.ClassDef1.classDefs.get(left, 0)].Class2Record[t.ClassDef2.classDefs.get(right, 0)].Value1
            return getattr(value, "XAdvance", 0) if value else 0
        return 0

    return pair


class Picture:
    def __init__(self, letters, scale):
        self.letters, self.scale = letters, scale

    def mask(self, item, cut, size, screen):
        """How much of every pixel a text covers, 0 to 255, and the box around it"""
        scale, pixels = self.scale, round(size * self.scale)
        image = Image.new("L", screen)
        pen, face = ImageDraw.Draw(image), self.letters.face(cut, pixels)
        if "cells" in item:
            digit, point = item["cells"]
            left = item["x"] - sum(point if c == "." else digit for c in item["text"])
            for c in item["text"]:
                pen.text((left, px(item["y"] * scale)), c, 255, face, anchor="ls")
                left += point if c == "." else digit
        else:
            width = self.letters.width(item["text"], cut, size, scale)
            whole = width + (item["triangle"] + 11 if "triangle" in item else 0)
            at = (item["x"] - {"left": 0, "centre": whole / 2, "right": whole}[item["align"]]) * scale
            baseline = px((item["y"] + size * CAPITALS / 2) * scale)
            for c, step in zip(item["text"], self.letters.steps(item["text"], cut, pixels)):
                pen.text((math.floor(at + 0.5), baseline), c, 255, face, anchor="ls")
                at += step
        return np.asarray(image), image.getbbox() or (0, 0, 0, 0)
