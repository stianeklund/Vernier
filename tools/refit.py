"""Redraws a scanned outline with few points: corners, extremes and straight parts first, then one cubic between them.

The curves are found by least squares against the original outline, so the shape stays the original's. Lengths are in
units of the em (1000).
"""
import math

import numpy as np

CORNER = math.radians(18)        # a turn in a single point that is a corner
CORNER_NEAR = math.radians(34)   # a turn within REACH on both sides that is a corner
REACH = 14
STRAIGHT = 1.3                   # how far a straight part may bend
STRAIGHT_MIN = 135               # the shortest straight part between two curves
STRAIGHT_END = 62                # and next to a corner, when it is level or upright
STRAIGHT_SLANTED = 110           # the same when it is slanted
SPLIT = 4.5                      # a curve that is further off gets one more point


def flatten(contour, steps=10):
    """contour: [(x, y), ...segments as recorded by a pen] -> a dense polygon"""
    points = []
    current = None
    for op, args in contour:
        if op == "moveTo":
            points.append(args[0])
        elif op == "lineTo":
            points.append(args[0])
        elif op == "qCurveTo":
            off, end = list(args[:-1]), args[-1]
            for i, c in enumerate(off):
                e = end if i == len(off) - 1 else ((c[0] + off[i + 1][0]) / 2, (c[1] + off[i + 1][1]) / 2)
                for t in np.linspace(0, 1, steps + 1)[1:]:
                    points.append(tuple((1 - t) ** 2 * current[k] + 2 * t * (1 - t) * c[k] + t * t * e[k] for k in (0, 1)))
                current = e
        elif op == "curveTo":
            a, b, e = args
            for t in np.linspace(0, 1, steps + 1)[1:]:
                points.append(tuple((1 - t) ** 3 * current[k] + 3 * t * (1 - t) ** 2 * a[k] + 3 * t * t * (1 - t) * b[k]
                                    + t ** 3 * e[k] for k in (0, 1)))
        if args:
            current = args[-1]
    clean = [points[0]]
    for p in points[1:]:
        if math.dist(p, clean[-1]) > 0.05:
            clean.append(p)
    if math.dist(clean[0], clean[-1]) < 0.05:
        clean.pop()
    return np.array(clean, float)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Line:
    """A closed polygon that can be asked for the point at a length along it"""

    def __init__(self, p):
        self.p = p
        self.d = np.hypot(*(np.roll(p, -1, 0) - p).T)
        self.s = np.concatenate([[0], np.cumsum(self.d)])
        self.total = self.s[-1]
        self.q = np.vstack([p, p[:1]])

    def at(self, s):
        s = np.mod(s, self.total)
        return np.stack([np.interp(s, self.s, self.q[:, k]) for k in (0, 1)], -1)

    def direction(self, a, b):
        v = self.at(b) - self.at(a)
        return math.atan2(v[1], v[0])


def find_corners(line):
    p, n, found = line.p, len(line.p), []
    e = np.roll(p, -1, 0) - p
    ang = np.arctan2(e[:, 1], e[:, 0])
    for i in range(n):
        s = line.s[i]
        turn = abs(wrap(ang[i] - ang[i - 1]))
        near = abs(wrap(line.direction(s, s + REACH) - line.direction(s - REACH, s)))
        if turn > CORNER or (near > CORNER_NEAR and turn > math.radians(6)):
            found.append((s, max(turn, near)))
    # Two corners close to each other are one corner that was cut off by the scan
    merged = []
    for s, t in found:
        if merged and s - merged[-1][-1][0] < 11:
            merged[-1].append((s, t))
        else:
            merged.append([(s, t)])
    if len(merged) > 1 and merged[0][0][0] + line.total - merged[-1][-1][0] < 11:
        merged[0] = [(s - line.total, t) for s, t in merged.pop()] + merged[0]
    out = []
    for group in merged:
        a, b = group[0][0], group[-1][0]
        q = line.at((a + b) / 2) if b > a else line.at(a)
        if b > a:
            u, v = line.at(a) - line.at(a - 12), line.at(b + 12) - line.at(b)
            m = np.array([u, -v]).T
            if abs(np.linalg.det(m)) > 1e-3:
                t = np.linalg.solve(m, line.at(b) - line.at(a))
                x = line.at(a) + t[0] * u
                if math.dist(x, q) < 14:
                    q = x
        out.append((a, b, q))
    return out


def find_straight(line, a, b):
    """The straight parts between two corners, as (from, to)"""
    n = max(4, int((b - a) / 3))
    s = np.linspace(a, b, n + 1)
    p = line.at(s)
    runs, i = [], 0
    while i < n:
        j = i + 1
        while j < n:
            u = p[j + 1] - p[i]
            off = np.abs((p[i:j + 2] - p[i]) @ np.array([-u[1], u[0]])) / max(1e-6, np.hypot(*u))
            if off.max() > STRAIGHT:
                break
            j += 1
        runs.append((i, j))
        i = i + 1
    out, used = [], np.zeros(n + 1, bool)
    for i, j in sorted(runs, key=lambda r: r[0] - r[1]):
        whole = i == 0 and j == n
        ends = (i == 0) + (j == n)
        u = p[j] - p[i]
        level = min(abs(u[0]), abs(u[1])) < 0.045 * max(abs(u[0]), abs(u[1]))
        if not whole and s[j] - s[i] < ((STRAIGHT_MIN if level else 2 * STRAIGHT_MIN) if not ends else STRAIGHT_END if level else STRAIGHT_SLANTED):
            continue
        if used[i:j + 1].any():
            continue
        used[i:j + 1] = True
        out.append((s[i], s[j]))
    return sorted(out)


def extremes(line, a, b):
    """Smooth points between a and b where the outline is level or upright: (length, 'H' or 'V')"""
    n = max(8, int((b - a) / 2))
    s = np.linspace(a, b, n + 1)
    p = line.at(s)
    k = np.array([1, 2, 3, 2, 1]) / 9
    if n > 12:
        pad = np.vstack([2 * p[0] - p[1:3][::-1], p, 2 * p[-1] - p[-3:-1][::-1]])
        p = np.stack([np.convolve(pad[:, c], k, "valid") for c in (0, 1)], -1)
    out = []
    for axis, name in ((0, "V"), (1, "H")):
        v = p[:, axis]
        for sign in (1, -1):
            w = v * sign
            i = 0
            while i <= n:
                j = i
                while j < n and abs(w[j + 1] - w[i]) < 0.35:
                    j += 1
                lo, hi = i, j
                # it must fall away by a unit on both sides
                l = lo
                while l > 0 and w[l] > w[lo] - 1.0 and w[l - 1] <= w[l] + 0.2:
                    l -= 1
                h = hi
                while h < n and w[h] > w[hi] - 1.0 and w[h + 1] <= w[h] + 0.2:
                    h += 1
                if w[l] <= w[lo] - 1.0 and w[h] <= w[hi] - 1.0:
                    top = [q for q in range(l, h + 1) if w[q] > w[l:h + 1].max() - 0.6]
                    out.append(((s[top[0]] + s[top[-1]]) / 2, name))
                i = max(j, i + 1)
    out.sort()
    merged = []
    for s0, name in out:
        # two of a kind in a row, at the same level, are one with a bump of the scan in it
        if merged and name == merged[-1][1] and abs((line.at(s0) - line.at(merged[-1][0]))[0 if name == "V" else 1]) < 9:
            merged[-1] = ((s0 + merged[-1][0]) / 2, name)
        else:
            merged.append((s0, name))
    # an extreme right at a corner is not one
    return [(s0, name) for s0, name in merged if s0 - a > 7 and b - s0 > 7]


def cubic(a, b, c, d, n=18):
    t = np.linspace(0, 1, n + 1)[:, None]
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d


def distances(q, poly):
    """Distance from every point of q to an open polygon, with a sign"""
    a, b = poly[:-1], poly[1:]
    u = b - a
    l2 = np.maximum((u ** 2).sum(1), 1e-9)
    t = np.clip(((q[:, None] - a) * u).sum(2) / l2, 0, 1)
    r = q[:, None] - (a + t[..., None] * u)
    d2 = (r ** 2).sum(2)
    k = d2.argmin(1)
    i = np.arange(len(q))
    side = np.sign(u[k, 0] * r[i, k, 1] - u[k, 1] * r[i, k, 0])
    return side * np.sqrt(d2[i, k])


class Node:
    def __init__(self, kind, s, at, angle=None):
        self.kind, self.s, self.at, self.angle = kind, s, np.array(at, float), angle


def fit_chain(line, nodes, links, closed):
    """nodes in order, links[i] = 'L' or 'C' from node i to the next. Returns nodes and handles after least squares"""
    count = len(links)
    x0, setters = [], []

    # parameters of the nodes
    for i, nd in enumerate(nodes):
        if nd.kind == "corner":
            continue
        before = links[i - 1] if (i or closed) else None
        after = links[i] if i < count else None
        tied = [j for j, k in ((i - 1, before), (i + 1, after)) if k == "L"]
        nd.tied = tied[0] % len(nodes) if tied else None
        setters.append((i, len(x0)))
        x0 += [nd.at[0], nd.at[1]] if nd.kind != "S" else [nd.at[0], nd.at[1], nd.angle * 60]
    offset = {i: k for i, k in setters}
    handle = {}
    for i, l in enumerate(links):
        if l == "C":
            a, b = nodes[i], nodes[(i + 1) % len(nodes)]
            chord = math.dist(a.at, b.at)
            handle[i] = len(x0)
            x0 += [chord * 0.38, chord * 0.38]
            for nd, sgn in ((a, 0), (b, 1)):
                if nd.kind == "corner":
                    x0.append(0.0)
    x0 = np.array(x0, float)
    start = x0.copy()

    def place(x):
        pos, ang = [], []
        for i, nd in enumerate(nodes):
            if nd.kind == "corner":
                pos.append(nd.at)
                ang.append(None)
                continue
            k = offset[i]
            p = np.array([x[k], x[k + 1]])
            pos.append(p)
            ang.append(x[k + 2] / 60 if nd.kind == "S" else nd.angle)
        # points at the two ends of a straight part share its line
        free = [p.copy() for p in pos]
        for i, nd in enumerate(nodes):
            if nd.kind in "HVD" and nd.tied is not None:
                o = nodes[nd.tied]
                base = free[nd.tied] if o.kind == "corner" else (nd.at if nd.kind == "D" else (free[i] + free[nd.tied]) / 2)
                u = np.array([math.cos(nd.angle), math.sin(nd.angle)])
                pos[i] = base + u * ((free[i] - base) @ u)
        return pos, ang

    def curves(x):
        pos, ang = place(x)
        out = []
        for i, l in enumerate(links):
            a, b = pos[i], pos[(i + 1) % len(nodes)]
            if l == "L":
                out.append((a, b))
                continue
            k = handle[i]
            ha, hb = x[k], x[k + 1]
            k += 2
            na, nb = nodes[i], nodes[(i + 1) % len(nodes)]
            if na.kind == "corner":
                aa = na.out + x[k] / 60
                k += 1
            else:
                aa = ang[i]
            if nb.kind == "corner":
                ab = nb.into + x[k] / 60
            else:
                ab = ang[(i + 1) % len(nodes)]
            out.append((a, a + ha * np.array([math.cos(aa), math.sin(aa)]), b - hb * np.array([math.cos(ab), math.sin(ab)]), b))
        return out

    s0, s1 = nodes[0].s, nodes[-1].s if not closed else nodes[0].s + line.total
    q = line.at(np.linspace(s0, s1, max(24, int((s1 - s0) / 4)))) if s1 > s0 else line.p

    def residual(x):
        cs = curves(x)
        poly = np.vstack([cubic(*c)[:-1] if len(c) == 4 else np.array([c[0]]) for c in cs] + [cs[-1][-1][None]])
        r = distances(q, poly)
        reg = []
        for i, k in handle.items():
            a, b = nodes[i], nodes[(i + 1) % len(nodes)]
            chord = max(20.0, math.dist(a.at, b.at))
            for j in (0, 1):
                h = x[k + j] / chord
                reg.append(1.2 * (h - 0.40))
                reg.append(80 * max(0.0, 0.10 - h))
                reg.append(60 * max(0.0, h - 0.80))
            reg.append(1.0 * (x[k] - x[k + 1]) / chord)
        for i, k in offset.items():
            reg.append(0.02 * (x[k] - start[k]))
            reg.append(0.02 * (x[k + 1] - start[k + 1]))
        return np.concatenate([r, np.array(reg) * math.sqrt(len(q)) / 6])

    x, lam = x0, 1e-2
    r = residual(x)
    cost = r @ r
    for _ in range(25):
        J = np.empty((len(r), len(x)))
        for k in range(len(x)):
            y = x.copy()
            y[k] += 0.3
            J[:, k] = (residual(y) - r) / 0.3
        A, g = J.T @ J, J.T @ r
        done = False
        for _ in range(6):
            step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-6), -g)
            step = np.clip(step, -25, 25)
            rn = residual(x + step)
            if rn @ rn < cost:
                done = cost - rn @ rn < 1e-3 * cost
                x, r, cost, lam = x + step, rn, rn @ rn, lam * 0.4
                break
            lam *= 5
        else:
            done = True
        if done:
            break
    cs = curves(x)
    poly = np.vstack([cubic(*c)[:-1] if len(c) == 4 else np.array([c[0]]) for c in cs] + [cs[-1][-1][None]])
    return cs, np.abs(distances(q, poly)), q


def axis_of(angle):
    """'V', 'H' or None, and the exact angle"""
    for name, a in (("H", 0), ("V", math.pi / 2), ("H", math.pi), ("V", -math.pi / 2)):
        if abs(wrap(angle - a)) < math.radians(2.6):
            return name, a
    return None, angle


def refit(contour):
    """One contour -> list of (start, end) lines and (start, c1, c2, end) curves, and the largest distance"""
    line = Line(flatten(contour))
    corners = find_corners(line)
    chains = []
    if corners:
        for i, (a, b, q) in enumerate(corners):
            a2, b2, q2 = corners[(i + 1) % len(corners)]
            chains.append((b, a2 + (line.total if i == len(corners) - 1 else 0), q, q2, False))
    else:
        start = max((e for e in extremes(line, 0, line.total * 1.2)), key=lambda e: line.at(e[0])[1])[0] % line.total
        chains.append((start, start + line.total, None, None, True))
    segments, worst = [], 0
    for a, b, qa, qb, closed in chains:
        runs = find_straight(line, a, b)
        if not closed and len(runs) == 1 and runs[0][0] <= a + 1e-6 and runs[0][1] >= b - 1e-6:
            segments.append((np.array(qa), np.array(qb)))
            continue
        marks = []
        for s0, s1 in runs:
            marks.append((s0, s1))
        nodes, links = [], []
        ext = extremes(line, a - 0.0, b)
        inside = lambda s: any(r0 - 6 <= s <= r1 + 6 for r0, r1 in runs)
        events = [(s, name) for s, name in ext if not inside(s)] + [(r, "run") for r in runs]
        events.sort(key=lambda e: e[0] if isinstance(e[0], (int, float, np.floating)) else e[0][0])
        if not closed:
            nd = Node("corner", a, qa)
            nd.out = line.direction(a + 0.5, a + 9)
            nodes.append(nd)
        for ev, kind in events:
            if kind == "run":
                r0, r1 = ev
                name, ang = axis_of(line.direction(r0, r1))
                k = name or "D"
                first = not closed and r0 <= a + 1e-6
                last = not closed and r1 >= b - 1e-6
                if first:
                    links.append("L")
                    nodes.append(Node(k, r1, line.at(r1), ang))
                elif last:
                    links.append("C")
                    nodes.append(Node(k, r0, line.at(r0), ang))
                    links.append("L")
                    nd = Node("corner", b, qb)
                    nodes.append(nd)
                else:
                    if nodes:
                        links.append("C")
                    m = (line.at(r0) + line.at(r1)) / 2
                    p0, p1 = line.at(r0), line.at(r1)
                    if name == "V":
                        p0[0] = p1[0] = m[0]
                    if name == "H":
                        p0[1] = p1[1] = m[1]
                    nodes.append(Node(k, r0, p0, ang))
                    links.append("L")
                    nodes.append(Node(k, r1, p1, ang))
            else:
                if nodes:
                    links.append("C")
                d = line.direction(ev - 8, ev + 8)
                ang = min((0, math.pi) if kind == "H" else (math.pi / 2, -math.pi / 2), key=lambda t: abs(wrap(t - d)))
                nodes.append(Node(kind, ev, line.at(ev), ang))
        if closed:
            links.append("C")
        elif len(nodes) == len(links) + 1 and nodes[-1].kind != "corner" or len(nodes) == 1:
            links.append("C")
            nd = Node("corner", b, qb)
            nd.into = line.direction(b - 9, b - 0.5)
            nodes.append(nd)
        # a corner after a run was made without its direction
        for tries in range(4):
            cs, off, q = fit_chain(line, nodes, links, closed)
            if off.max() <= SPLIT:
                break
            # one more point where it is furthest off: in the middle of that curve
            i = off.argmax()
            s0 = nodes[0].s
            s = s0 + (nodes[-1].s - s0 if not closed else line.total) * i / (len(off) - 1)
            order = [n.s for n in nodes] + ([nodes[0].s + line.total] if closed else [])
            k = max(j for j in range(len(links)) if order[j] <= s + 1e-6)
            if links[k] != "C" or order[k + 1] - order[k] < 60:
                break
            mid = (order[k] + order[k + 1]) / 2
            nd = Node("S", mid, line.at(mid), line.direction(mid - 9, mid + 9))
            nodes.insert(k + 1, nd)
            links.insert(k, "C")
        worst = max(worst, off.max())
        segments += cs
    return segments, worst
