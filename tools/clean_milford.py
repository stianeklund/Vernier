#!/usr/bin/env python3
"""Cleans the outlines of Milford Bold (Roger White, 1994, public domain) and writes design/milford-bold-clean.json.

    python tools/clean_milford.py

Needs fonttools and numpy. What it does with each glyph:
1. scales it so that the capitals are 740 high (from 752)
2. finds corners, extremes and straight parts, and fits one curve between them (refit.py)
3. makes edges level or upright that are meant to be, and gives bars, stems and heights the same few values
4. makes both halves of symmetrical letters equal
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

import refit

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "sources/milford/MilfordBold-Mp7P.ttf"
TARGET = ROOT / "design/milford-bold-clean.json"
SCALE = 740 / 752

CHARS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
         "!\"#$%&'()*+,-./:;<=>?[\\]^_`{|}~"
         "¡¢£¥§©«®°±·»¿×÷ÀÁÂÃÄÅÆÇÐØÞßàáâãäåæçìðøþ–—‘’“”‚„•…‹›™ŒœŠšªº¨¯´¸¦¬¶¤")

# Heights that are meant to be the same: (from, to, value), after scaling. In between nothing is forced.
HEIGHTS = [(-19.5, -10, -12), (-3.5, 3.5, 0), (550, 559, 560), (565, 575.5, 572), (727, 733, 740), (736, 744, 740), (744.5, 762, 752)]
BARS = (92, 97, 103, 108, 114, 121)
STEMS = {"capital": (150, 161, 165), "small": (144, 150, 155), "digit": (151, 156, 163), "other": ()}
MIRRORED = "AHIMOTUVWXYovwx08!\"'*+-.:=^_|±·÷×•–—"
ROUND = "Oo0689•°%"   # their closed ovals are equal left and right, and above and below


def path_area(contour):
    a = 0
    for g in contour:
        for s, t in zip(g, g[1:]):
            a += s[0] * t[1] - t[0] * s[1]
    return a / 2


def edges(contours):
    """Level and upright edges: (axis, value, side, from, to). Side 1: the ink is below, or to the left"""
    cw = path_area(max(contours, key=lambda k: abs(path_area(k)))) < 0
    out = []
    for k in contours:
        for i, g in enumerate(k):
            a, b = g[0], g[-1]
            if len(g) == 2:
                dx, dy = b[0] - a[0], b[1] - a[1]
                if abs(dy) <= max(1, 0.022 * abs(dx)):
                    out.append(("y", (a[1] + b[1]) / 2, (1 if dx > 0 else -1) * (1 if cw else -1), *sorted((a[0], b[0])), a[1], b[1]))
                elif abs(dx) <= max(1, 0.022 * abs(dy)):
                    out.append(("x", (a[0] + b[0]) / 2, (-1 if dy > 0 else 1) * (1 if cw else -1), *sorted((a[1], b[1])), a[0], b[0]))
            else:
                n = k[(i + 1) % len(k)]
                if len(n) != 4:
                    continue
                u, w = np.subtract(b, g[2]), np.subtract(n[1], b)
                if abs(u[1]) < 0.02 * abs(u[0]) and abs(w[1]) < 0.02 * abs(w[0]) and u[0] * w[0] > 0:
                    out.append(("y", b[1], (1 if u[0] > 0 else -1) * (1 if cw else -1), b[0] - 20, b[0] + 20, b[1], b[1]))
                if abs(u[0]) < 0.02 * abs(u[1]) and abs(w[0]) < 0.02 * abs(w[1]) and u[1] * w[1] > 0:
                    out.append(("x", b[0], (-1 if u[1] > 0 else 1) * (1 if cw else -1), b[1] - 20, b[1] + 20, b[0], b[0]))
    return out


def pairs(es, axis, most=230):
    """Bars (axis y) or stems (axis x): (lower edge, upper edge)"""
    out = set()
    for e in es:
        if e[0] == axis and e[2] == 1:
            c = [f for f in es if f[0] == axis and f[2] == -1 and f[1] < e[1] - 20 and min(e[4], f[4]) > max(e[3], f[3])]
            if c:
                f = max(c, key=lambda f: f[1])
                if e[1] - f[1] < most:
                    out.add((f[1], e[1]))
    return sorted(out)


def nearest(value, wanted, within):
    best = min(wanted, key=lambda w: abs(w - value), default=None)
    return best if best is not None and abs(best - value) <= within else value


def move(contours, axis, table):
    """Moves points along one axis. table: {old: new}; what lies between moves in proportion"""
    if not table:
        return contours
    old = sorted(table)
    new = [table[o] for o in old]
    for i in range(1, len(new)):
        new[i] = max(new[i], new[i - 1])
    k = 0 if axis == "x" else 1

    def f(v):
        if v <= old[0]:
            return v + new[0] - old[0]
        if v >= old[-1]:
            return v + new[-1] - old[-1]
        return float(np.interp(v, old, new))
    return [[[[f(p[0]), p[1]] if k == 0 else [p[0], f(p[1])] for p in g] for g in c] for c in contours]


def cluster(values, gap):
    out = []
    for v in sorted(values):
        if out and v - out[-1][-1] <= gap:
            out[-1].append(v)
        else:
            out.append([v])
    return out


def snap(char, contours):
    kind = "digit" if char.isdigit() else "small" if char.islower() else "capital" if char.isupper() else "other"
    es = edges(contours)
    # Heights
    ys = {}
    for e in es:
        if e[0] == "y":
            for lo, hi, v in HEIGHTS:
                if any(lo <= q <= hi for q in (e[1],)):
                    for q in (e[1], e[5], e[6]):
                        ys[q] = v
    done = dict(ys)
    for lo, hi in pairs(es, "y", 150):
        t = nearest(hi - lo, BARS, 6) if kind != "other" else hi - lo
        if lo in done and hi in done:
            continue
        if lo in done:
            a, b = done[lo], done[lo] + t
        elif hi in done:
            a, b = done[hi] - t, done[hi]
        else:
            m = (lo + hi) / 2
            a = round(m - t / 2)
            b = a + t
        for old, new in ((lo, a), (hi, b)):
            ys.setdefault(old, new)
    for e in es:            # both ends of a level edge
        if e[0] == "y" and e[1] in ys:
            ys.setdefault(e[5], ys[e[1]])
            ys.setdefault(e[6], ys[e[1]])
    for e in es:
        if e[0] == "y" and e[1] not in ys:
            for q in (e[1], e[5], e[6]):
                ys.setdefault(q, round(e[1]))
    contours = move(contours, "y", even(ys))
    # Stems
    es, xs = edges(contours), {}
    ps = pairs(es, "x")
    for group in cluster({p[0] for p in ps}, 6):
        same = [p for p in ps if p[0] in group]
        w = max(b - a for a, b in same)
        t = nearest(w, STEMS[kind], 7)
        a = sum(group) / len(group)
        a = round(a + (w - t) / 2)
        for p in same:
            xs[p[0]] = a
            if abs(p[1] - p[0] - t) < 16:
                xs[p[1]] = a + t
    for e in es:
        if e[0] == "x":
            v = xs.get(e[1])
            if v is None:
                near = [q for q in xs if abs(q - e[1]) < 3]
                v = xs[near[0]] if near else round(e[1])
            for q in (e[1], e[5], e[6]):
                xs.setdefault(q, v)
    return move(contours, "x", even(xs))


def even(table):
    """Edges that are nearly at the same place get the same value"""
    out = {}
    for group in cluster(table, 2.5):
        v = table[min(group, key=lambda g: abs(g - sum(group) / len(group)))]
        for g in group:
            out[g] = v
    return out


def level(contours):
    """Lines and handles that are nearly level or upright become so exactly"""
    for c in contours:
        for g in c:
            for i, j in ((0, 1), (len(g) - 1, len(g) - 2)) if len(g) == 4 else ((0, 1),):
                a, b = g[i], g[j]
                dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
                if len(g) == 4:
                    if dy < 0.03 * dx:
                        b[1] = a[1]
                    if dx < 0.03 * dy:
                        b[0] = a[0]
    return contours


def tidy(contours):
    """Removes parts of a few units, which are bumps of the scan"""
    for c in contours:
        for g in [g for g in c if math.dist(g[0], g[-1]) < 7]:
            i = next(i for i, h in enumerate(c) if h is g)
            c[i - 1][-1] = g[-1]
            c.pop(i)
    return contours


def nodes(contour):
    """A closed contour as [(handle before, point, handle after)]"""
    out = []
    for i, g in enumerate(contour):
        p = contour[i - 1]
        out.append([p[2] if len(p) == 4 else None, g[0], g[1] if len(g) == 4 else None])
    return out


def from_nodes(ns):
    out = []
    for i, (_, p, h) in enumerate(ns):
        q = ns[(i + 1) % len(ns)]
        out.append([p, q[1]] if h is None or q[0] is None else [p, h, q[0], q[1]])
    return out


def mirror(contours, axis, middle):
    k = 0 if axis == "x" else 1
    flip = lambda p: None if p is None else [2 * middle - p[0], p[1]] if k == 0 else [p[0], 2 * middle - p[1]]
    return [[[flip(b), flip(p), flip(a)] for a, p, b in reversed(c)] for c in contours]


def symmetrical(char, contours, axis):
    """The mean of the outline and its mirror image"""
    k = 0 if axis == "x" else 1
    v = [p[k] for c in contours for g in c for p in (g[0], g[-1])]
    middle = (min(v) + max(v)) / 2
    own = [nodes(c) for c in contours]
    other = mirror(own, axis, middle)
    out = []
    for a in own:
        best = None
        for b in other:
            if len(a) != len(b):
                continue
            for s in range(len(b)):
                r = b[s:] + b[:s]
                if any((p[0] is None) != (q[0] is None) or (p[2] is None) != (q[2] is None) for p, q in zip(a, r)):
                    continue
                d = max(math.dist(p[1], q[1]) for p, q in zip(a, r))
                if best is None or d < best[0]:
                    best = (d, r)
        if best is None or best[0] > 45:
            print(f"  {char}: not symmetrical ({axis}): {None if best is None else round(best[0])}")
            out.append(from_nodes(a))
            continue
        half = lambda p, q: None if p is None else [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]
        out.append(from_nodes([[half(x, y) for x, y in zip(p, q)] for p, q in zip(a, best[1])]))
    return out


def average_contour(points, axis):
    """A smooth polygon, moved halfway to its mirror image"""
    k = 0 if axis == "x" else 1
    middle = (points[:, k].min() + points[:, k].max()) / 2
    other = points.copy()
    other[:, k] = 2 * middle - other[:, k]
    other = np.vstack([other, other[:1]])
    a, u = other[:-1], np.diff(other, axis=0)
    t = np.clip(((points[:, None] - a) * u).sum(2) / np.maximum((u ** 2).sum(1), 1e-9), 0, 1)
    r = a + t[..., None] * u
    d = ((points[:, None] - r) ** 2).sum(2)
    return (points + r[np.arange(len(points)), d.argmin(1)]) / 2


def fit_round(points):
    """A closed smooth outline as a symmetrical oval: top, bottom, and two upright sides with a straight part"""
    cx, cy = ((points[:, k].min() + points[:, k].max()) / 2 for k in (0, 1))
    w, h = ((points[:, k].max() - points[:, k].min()) / 2 for k in (0, 1))
    quarter = np.abs(points - [cx, cy])

    def curve(v):
        s, a, b = v
        return np.array([w, s]), np.array([w, s + a]), np.array([b, h]), np.array([0, h])

    def error(v):
        poly = np.vstack([[w, 0], refit.cubic(*curve(v), 24)])
        d = refit.distances(quarter, poly)
        return float((d ** 2).mean()) + 1e4 * sum(max(0, lo - x) + max(0, x - hi) for x, lo, hi in
                                                  zip(v, (0, 10, 5), (h * 0.8, h - v[0], w)))
    best, step = np.array([h * 0.2, h * 0.45, w * 0.5]), np.array([h, h, w]) * 0.15
    score = error(best)
    while step.max() > 0.2:
        for k in range(3):
            for sign in (1, -1):
                t = best.copy()
                t[k] += sign * step[k]
                e = error(t)
                while e < score:
                    best, score = t.copy(), e
                    t[k] += sign * step[k]
                    e = error(t)
        step *= 0.6
    p, a, b, q = (tuple(x) for x in curve(best))
    corner = lambda sx, sy: [[cx + sx * x, cy + sy * y] for x, y in (p, a, b, q)]
    ne, nw, sw, se = corner(1, 1), corner(-1, 1), corner(-1, -1), corner(1, -1)
    out = [ne, nw[::-1], [nw[0], sw[0]], sw, se[::-1], [se[0], ne[0]]]      # counter-clockwise
    turn = sum(s[0] * t[1] - t[0] * s[1] for s, t in zip(points, np.roll(points, -1, 0)))
    if turn < 0:
        out = [g[::-1] for g in reversed(out)]
    return [[[float(v) for v in x] for x in g] for g in out], math.sqrt(score)


def record(font, char):
    glyphs, pen = font.getGlyphSet(), DecomposingRecordingPen(font.getGlyphSet())
    glyphs[font.getBestCmap()[ord(char)]].draw(pen)
    f = 1000 / font["head"].unitsPerEm * SCALE
    out = []
    for op, args in pen.value:
        if op == "moveTo":
            out.append([])
        out[-1].append((op, tuple((x * f, y * f) for x, y in args)))
    return out


def clean(char):
    font = TTFont(SOURCE)
    width = font["hmtx"][font.getBestCmap()[ord(char)]][0] * 1000 / font["head"].unitsPerEm * SCALE
    contours, worst = [], 0
    for raw in record(font, char):
        poly = refit.flatten(raw)
        if len(poly) < 3:
            continue
        if char in ROUND and not refit.find_corners(refit.Line(poly)):
            segments, off = fit_round(refit.Line(poly).at(np.linspace(0, refit.Line(poly).total, 400)[:-1]))
            worst = max(worst, off)
            contours.append(segments)
            continue
        raw = [("moveTo", (tuple(poly[0]),))] + [("lineTo", (tuple(p),)) for p in poly[1:]]
        segments, off = refit.refit(raw)
        worst = max(worst, off)
        contours.append([[[float(v) for v in p] for p in g] for g in segments])
    contours = level(tidy(snap(char, contours)))
    if char in MIRRORED:
        contours = symmetrical(char, contours, "x")
    return char, width, contours, worst


def to_path(contours):
    n = lambda p: f"{round(p[0], 1):g} {round(p[1], 1):g}"
    out = []
    for c in contours:
        out.append("M " + n(c[0][0]) + "".join((" L " if len(g) == 2 else " C ") + " ".join(n(p) for p in g[1:]) for g in c[:-1])
                   + ("" if len(c[-1]) == 2 else " C " + " ".join(n(p) for p in c[-1][1:])) + " Z")
    return " ".join(out)


if __name__ == "__main__":
    chars = sys.argv[1] if len(sys.argv) > 1 else CHARS
    result = json.loads(TARGET.read_text(encoding="utf8")) if len(sys.argv) > 1 and TARGET.exists() else {}
    with ProcessPoolExecutor(6) as pool:
        for char, width, contours, worst in pool.map(clean, chars, chunksize=6):
            result[char] = {"width": round(width, 1), "path": to_path(contours)}
            if worst > 3.6:
                print(f"  {char}: {worst:.1f} units from the original")
    TARGET.write_text("{\n" + ",\n".join(f"{json.dumps(c, ensure_ascii=False)}: {json.dumps(g)}" for c, g in result.items()) + "\n}\n", encoding="utf8", newline="\n")
    print(len(result), "glyphs")
