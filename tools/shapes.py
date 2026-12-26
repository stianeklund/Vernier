"""Outlines as lists of contours; a contour is a list of segments: (start, end) or (start, handle, handle, end)."""
import math

import numpy as np
import pathops

from clean_milford import cluster, edges, move, pairs, path_area


def profile(contours, low=-240, high=1000, step=10, reach=2):
    """How far the shape goes to the left and to the right at each height, also just above and below it"""
    n = (high - low) // step + 1
    left, right = np.full(n, 1e4), np.full(n, -1e4)
    t = np.linspace(0, 1, 41)[:, None]
    for c in contours:
        for g in c:
            p = [np.array(q) for q in g]
            v = p[0] + (p[1] - p[0]) * t if len(g) == 2 else (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]
            for x, y in v:
                i = int(round((y - low) / step))
                if 0 <= i < n:
                    left[i], right[i] = min(left[i], x), max(right[i], x)
    near = lambda a, f: f.reduce([np.roll(a, k) for k in range(-reach, reach + 1)])
    return near(left, np.minimum), near(right, np.maximum)


def parse(text):
    words, i, out, start, here = text.split(), 0, [], None, None
    while i < len(words):
        op = words[i]
        i += 1
        if op == "Z":
            if math.dist(here, start) > 0.01:
                out[-1].append([here, start])
            continue
        n = 3 if op == "C" else 1
        p = [[float(words[i + 2 * k]), float(words[i + 2 * k + 1])] for k in range(n)]
        i += 2 * n
        if op == "M":
            start = p[0]
            out.append([])
        else:
            out[-1].append([here, *p])
        here = p[-1]
    return out


def copy(contours):
    return [[[list(p) for p in g] for g in c] for c in contours]


def box(contours):
    p = np.array([q for c in contours for g in c for q in g])
    return p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()


def transform(contours, sx=1.0, sy=1.0, dx=0.0, dy=0.0, slant=0.0):
    out = [[[[p[0] * sx + p[1] * slant + dx, p[1] * sy + dy] for p in g] for g in c] for c in contours]
    return backwards(out) if sx * sy < 0 else out


def backwards(contours):
    return [[g[::-1] for g in reversed(c)] for c in contours]


def polygon(*points):
    p = [list(map(float, q)) for q in points]
    c = [[a, b] for a, b in zip(p, p[1:] + p[:1])]
    return c if path_area(c) < 0 else backwards([c])[0]


def rectangle(x0, y0, x1, y1):
    return polygon((x0, y0), (x0, y1), (x1, y1), (x1, y0))


def oval(x0, y0, x1, y1, hole=False, k=0.58):
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    at = lambda x, y: [cx + x * a, cy + y * b]
    c = [[at(-1, 0), at(-1, k), at(-k, 1), at(0, 1)], [at(0, 1), at(k, 1), at(1, k), at(1, 0)],
         [at(1, 0), at(1, -k), at(k, -1), at(0, -1)], [at(0, -1), at(-k, -1), at(-1, -k), at(-1, 0)]]
    return backwards([c])[0] if hole else c


def heavier(contours, x, y=0.0):
    """Moves every edge outwards, so that upright strokes get x wider and level strokes y higher. Negative: lighter.

    Slanted edges move in between, so diagonals change like the stems do."""
    if not x and not y:
        return contours
    cw = path_area(max(contours, key=lambda c: abs(path_area(c)))) < 0
    out = []
    for c in contours:
        poly, where = [], []
        for g in c:
            for p in g[:-1]:
                if not poly or math.dist(poly[-1], p) > 0.05:
                    poly.append(p)
                where.append(len(poly) - 1)
        if math.dist(poly[0], poly[-1]) < 0.05 and len(poly) > 1:
            poly.pop()
            where = [w if w < len(poly) else 0 for w in where]
        n, lines = len(poly), []
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            l = math.dist(a, b)
            u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
            m = (-u[1], u[0]) if cw else (u[1], -u[0])      # outwards
            # the support function of an ellipse with half axes |x|/2 and |y|/2
            h = math.hypot(m[0] * x / 2, m[1] * y / 2) * (1 if (x + y) > 0 else -1)
            lines.append((u, m, h))
        moved = []
        for i in range(n):
            (u, m, h), (v, k, j) = lines[i - 1], lines[i]
            cross = u[0] * v[1] - u[1] * v[0]
            p = poly[i]
            if abs(cross) < 0.05:
                s = ((m[0] * h + k[0] * j) / 2, (m[1] * h + k[1] * j) / 2)
            else:
                # the point on both moved lines
                det = m[0] * k[1] - m[1] * k[0]
                s = ((h * k[1] - j * m[1]) / det, (j * m[0] - h * k[0]) / det)
            moved.append([p[0] + s[0], p[1] + s[1]])
        q, i, d = [moved[w] for w in where], 0, []
        for g in c:
            seg = [list(q[(i + k) % len(q)]) for k in range(len(g))]
            i += len(g) - 1
            d.append(seg)
        out.append(d)
    return out


def split(g, t):
    p = [np.array(v) for v in g]
    a, b, c = p[0] + (p[1] - p[0]) * t, p[1] + (p[2] - p[1]) * t, p[2] + (p[3] - p[2]) * t
    d, e = a + (b - a) * t, b + (c - b) * t
    f = d + (e - d) * t
    return [list(map(float, v)) for v in (p[0], a, d, f)], [list(map(float, v)) for v in (f, e, c, p[3])]


def with_extremes(contours, least=1.5):
    """Curves are split where they turn round, if a control point is outside there: the box of the points is then that of the shape"""
    out = []
    for c in contours:
        d = []
        for g in c:
            todo = [g]
            for axis in (0, 1) if len(g) == 4 else ():
                parts = []
                for q in todo:
                    a, b, e, f = (p[axis] for p in q)
                    outside = max(max(b, e) - max(a, f), min(a, f) - min(b, e))
                    turns = np.roots([-a + 3 * b - 3 * e + f, 2 * (a - 2 * b + e), b - a]) if outside > least else []
                    turns = sorted(float(t.real) for t in turns if abs(t.imag) < 1e-9 and 0.02 < t.real < 0.98)
                    done = 0.0
                    for t in turns:
                        first, q = split(q, (t - done) / (1 - done))
                        first[2][axis] = q[1][axis] = q[0][axis]
                        parts.append(first)
                        done = t
                    parts.append(q)
                todo = parts
            d += todo
        out.append(d)
    return out


def merged(contours):
    """One outline instead of overlapping ones: some programs draw a hole where the parts of a font overlap"""
    path = pathops.Path()
    pen = path.getPen()
    for c in contours:
        pen.moveTo(c[0][0])
        for g in c:
            pen.lineTo(g[1]) if len(g) == 2 else pen.curveTo(*g[1:])
        pen.closePath()
    path.simplify(fix_winding=True, clockwise=True)
    out, at = [], None
    for kind, points in path.segments:
        if kind == "moveTo":
            out.append([])
            at = start = points[0]
        elif kind in ("lineTo", "curveTo", "qCurveTo"):
            if kind == "qCurveTo":
                (q, end) = points
                points = [[at[i] + (q[i] - at[i]) * 2 / 3 for i in (0, 1)], [end[i] + (q[i] - end[i]) * 2 / 3 for i in (0, 1)], end]
            out[-1].append([list(at), *map(list, points)])
            at = points[-1]
        elif at != start:
            out[-1].append([list(at), list(start)])
    return out if path_area(out[0]) < 0 else backwards(out)


def time_at(g, y):
    t = np.linspace(0, 1, 2001)
    v = (1 - t) ** 3 * g[0][1] + 3 * t * (1 - t) ** 2 * g[1][1] + 3 * t * t * (1 - t) * g[2][1] + t ** 3 * g[3][1]
    return float(t[np.abs(v - y).argmin()])


def shorten_end(contour, old, new):
    """The level end of a stroke at height old goes to height new, along the stroke"""
    c = [[list(p) for p in g] for g in contour]
    i = next(i for i, g in enumerate(c) if len(g) == 2 and abs(g[0][1] - old) < 3 and abs(g[1][1] - old) < 3)
    before, after = c[i - 1], c[(i + 1) % len(c)]
    for g, first in ((before, False), (after, True)):
        if len(g) == 2:
            g[0 if first else 1][1] = new
        elif first:
            g[:] = split(g, time_at(g, new))[1]
        else:
            g[:] = split(g, time_at(g, new))[0]
    c[i] = [list(before[-1]), list(after[0])]
    return c


def columns(contours):
    """The upright stems from left to right: (left edge, right edge)"""
    return [(min(p[0] for p in ps if p[0] in g), max(p[1] for p in ps if p[0] in g))
            for ps in [pairs(edges(contours), "x", 330)] for g in cluster({p[0] for p in ps}, 8)]


def set_columns(contours, table):
    return move(contours, "x", table)


def to_path(contours, digits=0):
    f = lambda p: f"{round(p[0], digits):g} {round(p[1], digits):g}"
    out = []
    for c in contours:
        out.append("M " + f(c[0][0]) + "".join((" L " if len(g) == 2 else " C ") + " ".join(f(p) for p in g[1:]) for g in c) + " Z")
    return " ".join(out)
