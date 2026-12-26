#!/usr/bin/env python3
"""Makes demo/screens.json and the pictures in demo/screens/ for the design page, from the firmware's own screens.

    uv run --with fonttools --with pillow --with numpy tools/screens/make_screens.py SIM BUILD

SIM is a copy of the firmware changed by patch_firmware.py, BUILD its simulator. README.md in this folder has the steps.
The simulator draws every screen twice, with and without texts, and tells each text with its place in the code.
demo/roles.json says which kind of text that is. Here each text also gets the room around it, and what it follows.
"""
import collections
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from letters import Letters, Picture

ROOT = Path(__file__).resolve().parents[2]
SCALES = {"800x480": 1.0, "1280x720": 1.5}
WEIGHTS = ("Vernier Text", "Vernier", "Vernier Wide")  # ui::Weight
ALIGN = ("left", "centre", "right")
TRIANGLE = 11  # The width of the triangle after a word that opens something
TRIANGLE_GAPS = {"function-words": 4, "field-names": 4, "line-values": 7, "f-keys": 6, "filter-name": 7}
TRIANGLE_FILES = ("function_word.cpp", "bottom_field.cpp", "filter_box.cpp", "line_field.cpp", "macros_key.cpp")
CENTRED = ("function-words", "field-names", "field-values", "macro-names", "press-names", "hold-names")  # The firmware works out their left side
FOLLOWS = {"line-values": ("line-names", 8), "offsets": ("split-words", 10), "choose-title": ("place-names", 14),
           "choose-note": ("place-names", 14), "transmits": ("box-names", 14)}  # The text before it, and the gap
OWN_WIDTH = ("f-keys", "meter-figures")  # The area of these parts is made for the text, so it says nothing about the room


class Roles:
    def __init__(self, sim):
        self.table = json.loads((ROOT / "demo/roles.json").read_text(encoding="utf-8"))
        self.all = {role["id"]: role for _, group in self.table["groups"] for role in group}
        self.sources = {path.name: path.read_text(encoding="utf-8").splitlines() for path in (sim / "main/ui").rglob("*.cpp")}

    def screens(self):
        return [state for _, group in self.table["screens"] for state, _ in group]

    def find(self, place, size, text, state):
        file, line = place.split(":")
        code = self.sources[file][int(line) - 1]
        rows = "two" if state.startswith("Names_held") else "one"
        found = [role for role in self.all.values() if any(part in code for part in role["from"].get(file, ()))
                 and size in role.get("sizes", (size,)) and text in role.get("text", (text,)) and role.get("rows", rows) == rows]
        if len(found) != 1:
            sys.exit(f"{state}: {place} {text!r} size {size} belongs to {[r['id'] for r in found]}: {code.strip()}")
        return found[0]


def default(role, display):
    size = role["size"]
    return size[display] if isinstance(size, dict) else size


def read_log(text):
    """Everything that was drawn, once. LVGL draws a screen in stripes, so most of it is there several times"""
    records = {}
    for line in text.splitlines():
        kind, *fields = line.split("\t")
        if kind not in ("T", "D", "M", "R"):
            continue
        clip = [int(edge) for edge in fields.pop(7).split(",")] if kind == "T" else None
        records.setdefault((kind, *fields), []).append(clip)
    return [(key, (min(c[0] for c in clips), max(c[2] for c in clips)) if clips[0] else None) for key, clips in records.items()]


def frequencies(records, roles, scale):
    fonts = collections.defaultdict(dict)
    for (kind, _, *rest), _ in records:
        if kind == "D":
            x, _, bottom, font, color, digit = rest
            fonts[font][float(x)] = (digit, float(bottom), color)
    for font, cells in fonts.items():
        role = next(r for r in roles.all.values() if f"digit {font}" in r["from"].get("frequency.cpp", ()))
        lefts = sorted(cells)
        text = "".join(cells[x][0] for x in lefts)
        steps = {text[i]: round((b - a) * scale) for i, (a, b) in enumerate(zip(lefts, lefts[1:]))}
        digit = next(width for c, width in steps.items() if c != ".")
        yield {"role": role["id"], "text": text, "align": "right", "x": round(lefts[-1] * scale) + digit, "y": cells[lefts[0]][1],
               "color": cells[lefts[0]][2], "cells": [digit, steps["."]]}


def texts(records, roles, letters, display, state):
    scale = SCALES[display]
    triangles = [(*map(int, rest[:4]), rest[4]) for (kind, place, *rest), _ in records if kind == "M" and place.split(":")[0] in TRIANGLE_FILES]
    rects = [(place, *map(float, rest[:4]), rest[4]) for (kind, place, *rest), _ in records if kind == "R"]
    for (kind, place, *rest), clip in records:
        if kind != "T":
            continue
        x, y, align, size, weight, color, text = rest
        x, y, size, cut = float(x), float(y), int(size), WEIGHTS[int(weight)]
        if cut == "Vernier Wide" and size == 32:
            cut = "Vernier Keys"
        role = roles.find(place, size, text, state)
        name = role["id"]
        item = {"role": name, "text": text, "align": ALIGN[int(align)], "x": x, "y": y, "color": color, "clip": clip}
        if (cut, size) != (role["cut"], default(role, display)):
            if f"{cut} {size}" not in role.get("fallback", ()):
                sys.exit(f"{state}: {name} {text!r} is {cut} {size}, not in roles.json")
            item["cut"], item["size"] = cut, size
        width = letters.width(text, cut, size, scale)
        gap = TRIANGLE_GAPS.get(name, 0)
        end = (x + width + gap) * scale
        for left, top, _, bottom, triangle_color in triangles:
            if gap and abs(left - end) < 1.6 and top <= y * scale <= bottom:
                item["triangle"] = gap
                if triangle_color != color:
                    item["triangle_color"] = triangle_color
        whole = width + (gap + TRIANGLE if "triangle" in item else 0)
        if name in CENTRED:
            item.update(align="centre", x=x + whole / 2)
        if name == "f-keys":
            item.update(align="right", x=x + width + gap + TRIANGLE)
        if name == "meter-figures" and text in "01" and abs(x - width / 2 - round(x - width / 2, 1)) < 0.02:
            item.update(align="left", x=x - width / 2)
        for rect_place, left, top, wide, high, rect_color in rects:
            if name in ("split-words", "data-word") and rect_place.startswith("lamp_word") and abs(left - x) < 0.01:
                item["bar"] = [top, high, rect_color]
            if name == "box-texts" and rect_place.startswith("text_field") and wide == 3 and abs(top + 13 - y) < 0.5:
                at = min(range(len(text) + 1), key=lambda n: abs(x + letters.width(text[:n], cut, size, scale) - left))
                if abs(x + letters.width(text[:at], cut, size, scale) - left) < 0.2:
                    item["caret"] = [at, top, high, rect_color]
        yield item


def follow(items, roles, letters, display):
    """A text that starts after another one moves with it"""
    for item in items:
        before, gap = FOLLOWS.get(item["role"], (None, 0))
        for i, other in enumerate(items):
            if other["role"] != before or abs(item["y"] - other["y"]) > 14:
                continue
            role = roles.all[before]
            end = other["x"] + letters.width(other["text"], role["cut"], default(role, display), SCALES[display])
            if abs(end + gap - item["x"]) < 0.1:
                item["after"] = [i, round(item["x"] - end, 5)]


def room(empty, box):
    """How far a text can grow before it meets something in the picture: left, top, right, bottom, in pixels"""
    left, top, right, bottom = box
    height, width = empty.shape
    inside = empty[top:bottom, left:right]
    ground = np.bincount(inside.ravel()).argmax()
    if (inside != ground).any():
        return [left, top, right, bottom]
    rows, columns = (empty[top:bottom] == ground).all(axis=0), (empty[:, left:right] == ground).all(axis=1)
    while left > 0 and rows[left - 1]:
        left -= 1
    while right < width and rows[right]:
        right += 1
    while top > 0 and columns[top - 1]:
        top -= 1
    while bottom < height and columns[bottom]:
        bottom += 1
    return [left, top, right, bottom]


def colours(image):
    """A number for every colour"""
    values = np.asarray(image).astype(np.int32)
    whole = values[..., 0] << 16 | values[..., 1] << 8 | values[..., 2]
    return np.unique(whole, return_inverse=True)[1].reshape(whole.shape)


def draw(build, state, display, empty):
    picture = build / "screens" / f"{state}_{display}{'_empty' if empty else ''}.png"
    environment = {**os.environ, **({"NO_TEXT": "1"} if empty else {})}
    log = subprocess.run([build / f"render_{display}.exe", state, picture], env=environment, stdin=subprocess.DEVNULL, capture_output=True,
                         check=True)
    return Image.open(picture).convert("RGB"), log.stdout.decode("utf-8")


def widest(role, x, width):
    """The widest text the firmware allows, where nothing in the picture shows the limit. Most are in nine columns"""
    if role in ("macro-names", "press-names", "hold-names"):
        return round(width * 148 / 905 - 12, 2)
    pitch = (width - 2 * 16 - 16 + 6) / 9
    column = int((x - 13 - (16 if x > width * 2 / 3 else 0)) // pitch)
    if role == "function-words":  # A little past the bar, with room for a triangle on four of them
        return round(pitch - 6 + 2 - (15 if column in (2, 6, 7, 8) else 0), 2)
    centre = 13 + pitch * (column + 0.5) + (16 if column > 5 else 0)
    return round(pitch - 6, 2) if role == "field-values" and abs(x - centre) < 1 else None


def screen(state, display, roles, letters, full, empty, log):
    scale = SCALES[display]
    records, picture = read_log(log), Picture(letters, scale)
    changed, ground = (np.asarray(full).astype(int) != np.asarray(empty)).any(axis=2), colours(empty)
    items = []
    for item in [*texts(records, roles, letters, display, state), *frequencies(records, roles, scale)]:
        role = roles.all[item["role"]]
        mask, box = picture.mask(item, item.get("cut", role["cut"]), item.get("size", default(role, display)), full.size)
        ink = mask > 200
        if ink.sum() == 0 or (changed & ink).sum() < 0.9 * ink.sum():  # Behind an open page
            continue
        seen, count = np.unique(np.asarray(full)[ink], axis=0, return_counts=True)
        if bytes(seen[count.argmax()]).hex() != item["color"]:  # From before a key or box got its last colour
            continue
        around, clip = room(ground, box), item.pop("clip", None)
        if clip and item["role"] not in OWN_WIDTH:  # A part of the firmware draws nothing outside its area
            around[0], around[2] = max(around[0], min(clip[0], box[0])), min(around[2], max(clip[1] + 1, box[2]))
        item["room"] = around
        limit = widest(item["role"], item["x"], full.width / scale)
        if limit:
            item["widest"] = limit
        items.append(item)
    follow(items, roles, letters, display)
    for item in items:
        item["x"], item["y"] = round(item["x"], 5), round(item["y"], 5)
    folder = ROOT / "demo/screens" / display
    folder.mkdir(parents=True, exist_ok=True)
    few = empty.getcolors(256)
    small = empty.quantize(len(few), dither=Image.Dither.NONE) if few else empty
    if (np.asarray(small.convert("RGB")) != np.asarray(empty)).any():
        small = empty
    small.save(folder / f"{state}.png", optimize=True)
    return items


def lines(value, depth=0):
    """JSON with one text on a line"""
    if isinstance(value, dict) and depth < 2:
        return "{\n" + ",\n".join(f"{json.dumps(key)}: {lines(inner, depth + 1)}" for key, inner in value.items()) + "\n}"
    return "[\n" + ",\n".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) for item in value) + "\n]"


def main():
    sim, build = map(Path, sys.argv[1:3])
    (build / "screens").mkdir(exist_ok=True)
    roles, letters = Roles(sim), Letters(ROOT)
    data = {state: {} for state in roles.screens()}
    jobs = [(state, display) for state in data for display in SCALES]
    with ThreadPoolExecutor(6) as pool:
        full = pool.map(lambda job: draw(build, *job, False), jobs)
        empty = pool.map(lambda job: draw(build, *job, True), jobs)
        for (state, display), (picture, log), (without, _) in zip(jobs, full, empty):
            data[state][display] = screen(state, display, roles, letters, picture, without, log)
    (ROOT / "demo/screens.json").write_text(lines(data) + "\n", encoding="utf-8", newline="\n")
    items = [item for both in data.values() for one in both.values() for item in one]
    missing = [name for name in roles.all if name not in {item["role"] for item in items}]
    print(f"{len(jobs)} screens, {len(items)} texts. Roles on no screen: {missing or 'none'}")


if __name__ == "__main__":
    main()
