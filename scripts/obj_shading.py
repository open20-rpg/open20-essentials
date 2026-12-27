"""Shading and edges: what goes over a finished map to paint it. Soft shade and
light washes, drifts, loose slabs, ivy, cracks and hatching that break up a
clean edge, and leafy canopies built out of clumps."""

import math

import numpy as np
import skia
from PIL import Image

from pen import DETAIL, FINE, INK, OUTLINE, Art, blob, chaikin, mix, periodic_noise, rgb, shade, tint, to_path

SHADE = rgb("#241c30")
SUN = rgb("#fff0c4")


# -- washes ----------------------------------------------------------------------------------------


def wash(seed, w, h, color, strength, lobes=7, soft=0.34):
    """A watercolor blotch: overlapping soft lobes, eaten by noise, denser in places."""

    def make():
        rng = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        m = np.zeros((h, w), np.float32)
        for i in range(lobes):
            t = rng.uniform(0, 6.28)
            d = 0 if i == 0 else rng.uniform(0.1, 0.24)
            cx, cy = w * (0.5 + d * math.cos(t)), h * (0.5 + d * math.sin(t))
            r = rng.uniform(0.2, 0.3)
            q = ((xx - cx) / (w * r)) ** 2 + ((yy - cy) / (h * r)) ** 2
            m = np.maximum(m, np.exp(-1.25 * q))
        big = periodic_noise(w, h, max(w, h) / 5, seed + 1)
        fine = periodic_noise(w, h, max(w, h) / 22, seed + 2)
        m = np.clip((m - soft * big - 0.10 * fine) * 1.5, 0, 1)
        # two flat tones with short soft steps between them, as brush strokes dry
        step = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
        al = 0.62 * step(m, 0.0, 0.95) + 0.16 * step(m, 0.16, 0.24) + 0.12 * step(m, 0.4, 0.48) + 0.1 * step(m, 0.62, 0.72)
        # nothing may reach the canvas edge
        edge = np.minimum(np.minimum(xx, w - 1 - xx) / (w * 0.08), np.minimum(yy, h - 1 - yy) / (h * 0.08))
        al *= np.clip(edge, 0, 1) * strength
        out = np.zeros((h, w, 4), np.uint8)
        out[..., :3] = color
        out[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(out, "RGBA")

    return make


# -- drifts ----------------------------------------------------------------------------------------

DUST = rgb("#c43c3c")        # recolorable: sand, snow, ash, dirt...


def drift(seed, w, h, color=DUST):
    """Loose ground blown against something: thick in the middle, thin at the rim, with a few ripples."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng
        dark, light = shade(color, 0.22), tint(color, 0.18)
        body = []
        for k in range(26):
            t = 2 * math.pi * k / 26
            r = rng.uniform(0.7, 1.0)
            body.append((w / 2 + w * 0.4 * r * math.cos(t), h / 2 + h * 0.36 * r * math.sin(t)))
        p = to_path(chaikin(body, True, 3))
        a.fill_path(p, dark, 0.3, blur=min(w, h) * 0.02)
        a.fill_path(p, color, 0.97, blur=min(w, h) * 0.007)
        with a.clip(p):
            for _ in range(5):
                x, y = rng.uniform(w * 0.25, w * 0.6), rng.uniform(h * 0.25, h * 0.5)
                a.fill_path(to_path(chaikin(blob(x, y, w * 0.13, rng, 10, 0.3, ry=h * 0.1), True, 2)), light, 0.5, blur=h * 0.03)
        for _ in range(int(w * h / 26000)):
            x, y = rng.uniform(w * 0.2, w * 0.66), rng.uniform(h * 0.26, h * 0.74)
            L = rng.uniform(40, 110)
            pts = [(x + L * i / 5, y + 5 * math.sin(i * 1.3 + x)) for i in range(6)]
            if all(p.contains(*q) for q in pts):
                a.ink(pts, FINE, color=shade(color, 0.42), alpha=0.6)
        for _ in range(int(w * h / 5200)):                       # grains that rolled past the rim
            t = rng.uniform(0, 6.28)
            r = rng.uniform(0.86, 1.12)
            x, y = w / 2 + w * 0.4 * r * math.cos(t), h / 2 + h * 0.36 * r * math.sin(t)
            q = skia.Path()
            q.addCircle(x, y, rng.uniform(1.2, 3))
            a.fill_path(q, dark, rng.uniform(0.4, 0.8))
        return a.image()

    return make


# -- loose slabs, cracks, hatching ----------------------------------------------------------------------

SLAB = rgb("#c85050")        # recolorable


def slabs(seed, w, h, n, size=(22, 58)):
    """Paving stones that came loose: big ones to one side (left), chips toward the other."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng
        placed = []
        for _ in range(n * 40):
            if len(placed) >= n:
                break
            u = rng.random() ** 1.4
            r = (size[1] + (size[0] - size[1]) * u) * rng.uniform(0.75, 1.1)
            x, y = r + 14 + u * (w - 2 * r - 28), rng.uniform(r + 12, h - r - 12)
            if any(math.hypot(x - px, y - py) < (r + pr) * 0.98 for px, py, pr in placed):
                continue
            placed.append((x, y, r))
        for x, y, r in placed:
            k = rng.randint(5, 7)
            t0 = rng.uniform(0, 6.28)
            pts = [(x + r * rng.uniform(0.76, 1.0) * math.cos(t0 + 2 * math.pi * i / k), y + r * rng.uniform(0.72, 0.96) * math.sin(t0 + 2 * math.pi * i / k)) for i in range(k)]
            f = to_path(pts)
            f.offset(r * 0.12, r * 0.14)
            a.fill_path(f, SHADE, 0.35, blur=r * 0.07)
            c = mix(SLAB, rng.choice([shade(SLAB, 0.25), tint(SLAB, 0.22)]), rng.uniform(0, 0.7))
            a.shape(pts, c, outline=DETAIL * (1.15 if r > 30 else 0.9), corner=r * 0.14, depth=r * 0.16, mottle=0.08)
            if r > 34 and rng.random() < 0.6:
                a.ink([(x - r * 0.4, y - r * 0.1), (x, y + r * 0.12), (x + r * 0.2, y + r * 0.4)], FINE, alpha=0.7)
        return a.image()

    return make


def cracks(seed, w, h, arms=4):
    """A break in the ground: a thick start that splits and thins out, with its shaded lip."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng

        def run(x, y, t, L, wd):
            pts = [(x, y)]
            n = max(3, int(L / 34))
            for i in range(n):
                t += rng.uniform(-0.55, 0.55)
                x, y = x + L / n * math.cos(t), y + L / n * math.sin(t)
                x, y = min(max(x, 14), w - 14), min(max(y, 14), h - 14)
                pts.append((x, y))
                if wd > 2.4 and rng.random() < 0.5:
                    run(x, y, t + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1), L * rng.uniform(0.25, 0.45), wd * 0.5)
            a.ink([(px + 2.4, py + 2.4) for px, py in pts], wd * 1.6, color=SHADE, alpha=0.25)
            a.ink(pts, wd, color=INK, alpha=0.92)

        for i in range(arms):
            run(w / 2, h / 2, 2 * math.pi * i / arms + rng.uniform(-0.5, 0.5), min(w, h) * rng.uniform(0.32, 0.5), rng.uniform(4, 6.5))
        return a.image()

    return make


def hatching(seed, w=360, h=260):
    """Two or three small groups of pen strokes, to fill an empty floor."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng
        for cx, cy in ((w * 0.36, h * 0.42), (w * 0.62, h * 0.6)):
            t = rng.uniform(0.3, 1.2) * rng.choice((-1, 1))
            for i in range(rng.randint(4, 6)):
                L = rng.uniform(34, 62)
                x, y = cx + i * 13 * math.cos(t + 1.57), cy + i * 13 * math.sin(t + 1.57)
                a.ink([(x - L / 2 * math.cos(t), y - L / 2 * math.sin(t)), (x + L / 2 * math.cos(t), y + L / 2 * math.sin(t))], DETAIL, alpha=0.5)
        return a.image()

    return make


# -- leaves ------------------------------------------------------------------------------------------

LEAF = ((rgb("#2f5230"), rgb("#4c7a3c"), rgb("#7fa650")), rgb("#1b2a18"))
DEEP = ((rgb("#1f3d33"), rgb("#33594a"), rgb("#5a8468")), rgb("#101f1a"))
OLIVE = ((rgb("#59602c"), rgb("#87893e"), rgb("#b9b45e")), rgb("#2a2b14"))
RUST = ((rgb("#7a3a20"), rgb("#ab5f2e"), rgb("#d99a4c")), rgb("#331a0e"))
FREE = ((rgb("#701c1c"), rgb("#a82c2c"), rgb("#dc5a5a")), rgb("#281c1c"))


def leaf_pts(x, y, t, L, k=0.36):
    c, s = math.cos(t), math.sin(t)
    out = []
    for u, v in ((0, 0), (0.35, k), (0.7, k * 0.72), (1, 0), (0.7, -k * 0.72), (0.35, -k)):
        out.append((x + L * (u * c - v * s), y + L * (u * s + v * c)))
    return out


def clump(a, x, y, r, pal, leaf):
    """One tuft of the canopy: pointed leaves fanning out from it, lit from the top-left."""
    rng = a.rng
    (dark, mid, light), ink = pal
    f = skia.Path()
    f.addCircle(x + r * 0.18, y + r * 0.22, r * 1.02)
    a.fill_path(f, shade(dark, 0.45), 0.55, blur=r * 0.14)
    for ring, k in ((1.0, 0), (0.7, 1), (0.38, 2)):
        n = max(5, int(2 * math.pi * r * ring / (leaf * 0.62)))
        t0 = rng.uniform(0, 6.28)
        for i in range(n):
            t = t0 + 2 * math.pi * i / n + rng.uniform(-0.12, 0.12)
            lit = 0.5 - 0.5 * math.cos(t - math.atan2(1, 1))         # 1 toward the light
            c = mix(dark, mid, min(1, 0.25 + 0.5 * lit + 0.25 * k))
            c = mix(c, light, max(0, lit - 0.35) * (0.35 + 0.3 * k))
            d = r * ring - leaf * 0.8
            L = leaf * rng.uniform(0.85, 1.25)
            pts = leaf_pts(x + d * math.cos(t), y + d * math.sin(t), t + rng.uniform(-0.35, 0.35), L)
            p = to_path(chaikin(pts, True, 2))
            a.fill_path(p, c)
            a.ink(chaikin(pts, True, 1), DETAIL * (0.95 if k == 0 else 0.62), closed=True, color=ink, alpha=0.95 if k == 0 else 0.55, wob=0.2)


def canopy(seed, pal, size=860, clumps=9, leaf=54, stretch=1.0):
    """A broadleaf crown seen from above, made of overlapping tufts."""

    def make(a=None):
        w, h = int(size * stretch), size
        a = a or Art(w, h, seed)
        rng = a.rng
        R = size * 0.42
        cs = []
        for i in range(clumps):
            t = 2 * math.pi * i / clumps + rng.uniform(-0.25, 0.25)
            r = R * rng.uniform(0.27, 0.47)
            d = (R - r) * rng.uniform(0.8, 1.0)
            cs.append((w / 2 + d * stretch * math.cos(t), h / 2 + d * math.sin(t), r))
        for i in range(max(3, clumps // 2)):
            t = 2 * math.pi * i / max(3, clumps // 2) + rng.uniform(-0.4, 0.4)
            d = R * 0.32
            cs.append((w / 2 + d * stretch * math.cos(t), h / 2 + d * math.sin(t), R * rng.uniform(0.34, 0.42)))
        (dark, _m, _l), ink = pal
        base = skia.Path()
        for x, y, r in cs:
            q = skia.Path()
            q.addCircle(x, y, r * 0.96)
            base = skia.Op(base, q, skia.kUnion_PathOp) if not base.isEmpty() else q
        a.fill_path(base, shade(dark, 0.35))
        # far from the light first, so the lit tufts sit on top
        for x, y, r in sorted(cs, key=lambda c: -(c[0] + c[1])):
            clump(a, x, y, r, pal, leaf)
        dim = skia.Path()
        dim.addCircle(w / 2 + R * 0.55, h / 2 + R * 0.55, R * 0.7)
        a.fill_path(dim, shade(dark, 0.5), 0.34, blur=R * 0.2, mode=skia.BlendMode.kSrcATop)
        return a.image()

    return make


def ivy(seed, w, h, n):
    """Ivy that took over a surface: leaves in uneven heaps along a few stems, open at the rim."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng
        pal = rng.choice((LEAF, DEEP))
        (dark, mid, light), ink = pal
        spots = []
        for _ in range(4):
            x, y = rng.uniform(w * 0.3, w * 0.7), rng.uniform(h * 0.3, h * 0.7)
            t = rng.uniform(0, 6.28)
            stem = [(x, y)]
            for _ in range(7):
                t += rng.uniform(-0.6, 0.6)
                x, y = min(max(x + 46 * math.cos(t), 46), w - 46), min(max(y + 46 * math.sin(t), 46), h - 46)
                stem.append((x, y))
            a.ink(stem, DETAIL * 1.3, color=rgb("#4a3826"))
            spots += stem
        for i in range(n):
            sx, sy = rng.choice(spots)
            x, y = sx + rng.gauss(0, 18), sy + rng.gauss(0, 18)
            t, L = rng.uniform(0, 6.28), rng.uniform(20, 36)
            ex, ey = x + L * math.cos(t), y + L * math.sin(t)
            if not (6 < x < w - 6 and 6 < y < h - 6 and 6 < ex < w - 6 and 6 < ey < h - 6):
                continue
            pts = leaf_pts(x, y, t, L, 0.44)
            f = to_path(chaikin(pts, True, 2))
            f.offset(3, 4)
            a.fill_path(f, SHADE, 0.3, blur=2)
            c = mix(mix(dark, mid, rng.random()), light, rng.uniform(0, 0.5))
            a.fill_path(to_path(chaikin(pts, True, 2)), c)
            a.ink(chaikin(pts, True, 1), FINE * 1.2, closed=True, color=ink, wob=0.2)
            a.ink([(x, y), (x + L * 0.8 * math.cos(t), y + L * 0.8 * math.sin(t))], FINE * 0.8, color=ink, alpha=0.5, wob=0.1)
        return a.image()

    return make


def rosebush(seed, pal, petal, size=520, roses=13):
    """A leafy bush in bloom: open roses, each a swirl of petals."""

    def make():
        a = Art(size, size, seed)
        base = canopy(seed + 1, pal, size, 7, 38)
        rng = a.rng
        # the bush itself, drawn on this same canvas
        base(a)
        m = size / 2
        spots = []
        for _ in range(900):
            if len(spots) == roses:
                break
            t, d = rng.uniform(0, 6.28), size * 0.33 * math.sqrt(rng.random())
            x, y, r = m + d * math.cos(t), m + d * math.sin(t), rng.uniform(0.062, 0.088) * size
            if all(math.hypot(x - p, y - q) > (r + s) * 0.95 for p, q, s in spots):
                spots.append((x, y, r))
        for x, y, r in spots:
            f = skia.Path()
            f.addCircle(x + r * 0.2, y + r * 0.3, r)
            a.fill_path(f, SHADE, 0.4, blur=r * 0.25)
            t0 = rng.uniform(0, 6.28)
            for k, n, rr, c in ((0.62, 6, 0.52, shade(petal, 0.1)), (0.34, 5, 0.44, petal), (0.12, 3, 0.32, tint(petal, 0.4))):
                for i in range(n):
                    t = t0 + 2 * math.pi * i / n + k
                    a.shape(blob(x + r * k * math.cos(t), y + r * k * math.sin(t), r * rr, rng, 8, 0.1), c, outline=DETAIL * 0.8, corner=3, depth=3, shade_k=0.35, mottle=0)
            swirl = [(x + r * 0.24 * (1 - i / 14) * math.cos(t0 + i * 0.75), y + r * 0.24 * (1 - i / 14) * math.sin(t0 + i * 0.75)) for i in range(13)]
            a.ink(swirl, DETAIL, color=shade(petal, 0.6), alpha=0.9)
        return a.image()

    return make


# -- angular rock ---------------------------------------------------------------------------------------

CRAG = rgb("#b45c5c")        # recolorable


def crag(a, x, y, rx, ry, color=CRAG, small=False):
    """One broken block of rock from above: a split top leaning to the light and a deep, streaked side in shadow."""
    rng = a.rng
    n = 6 if small else rng.randint(8, 11)
    turn_, t0 = rng.uniform(-0.5, 0.5), rng.uniform(0, 6.28)
    ts = sorted(t0 + 2 * math.pi * (i + rng.uniform(-0.38, 0.38)) / n for i in range(n))
    c_, s_ = math.cos(turn_), math.sin(turn_)

    def pt(t, k):
        # a boxy oval, so the block has long straight sides and hard corners
        u, v = math.cos(t), math.sin(t)
        q = (abs(u) ** 3.2 + abs(v) ** 3.2) ** (-1 / 3.2)
        u, v = u * q * rx * k * 0.86, v * q * ry * k * 0.86
        return x + u * c_ - v * s_, y + u * s_ + v * c_

    ks = [rng.uniform(0.74, 1.04) for _ in ts]
    rim = [pt(t, k) for t, k in zip(ts, ks)]
    drop = rng.uniform(0.24, 0.36)                                  # how tall it is: how much side shows
    top = []
    for px, py in rim:
        far = max(0.0, ((px - x) / rx + (py - y) / ry) / 1.7)        # 1 at the corner away from the light
        k = 1 - (0.07 + drop * far * 1.5) * rng.uniform(0.75, 1.25)
        top.append((x + (px - x) * k - rx * 0.03, y + (py - y) * k - ry * 0.03))
    f = to_path(rim)
    f.offset(rx * 0.12, ry * 0.15)
    a.fill_path(f, SHADE, 0.45, blur=min(rx, ry) * 0.09)
    a.fill_path(to_path(rim), shade(color, 0.42))
    for i in range(n):
        j = (i + 1) % n
        mx, my = (rim[i][0] + rim[j][0]) / 2 - x, (rim[i][1] + rim[j][1]) / 2 - y
        lit = -(mx / rx + my / ry) / (math.hypot(mx / rx, my / ry) or 1) / 1.414
        q = to_path([rim[i], rim[j], top[j], top[i]])
        a.fill_path(q, tint(color, 0.3 * lit) if lit > 0.1 else shade(color, 0.34 + 0.3 * -min(lit, 0)))
        if lit < 0.35 and not small:
            with a.clip(q):
                L = math.hypot(rim[j][0] - rim[i][0], rim[j][1] - rim[i][1])
                for _ in range(max(1, int(L / 26))):
                    u = rng.uniform(0.08, 0.92)
                    p0 = (top[i][0] + (top[j][0] - top[i][0]) * u, top[i][1] + (top[j][1] - top[i][1]) * u)
                    v = min(max(u + rng.uniform(-0.12, 0.12), 0), 1)
                    p1 = (rim[i][0] + (rim[j][0] - rim[i][0]) * v, rim[i][1] + (rim[j][1] - rim[i][1]) * v)
                    e = rng.uniform(0.5, 1.0)
                    a.ink([p0, (p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e)], DETAIL * rng.uniform(0.7, 1.3), alpha=0.85, wob=1.2)
    p = to_path(top)
    a.fill_path(p, tint(color, 0.1))
    with a.clip(p):
        a.mottle(p.getBounds(), color, 0.1)
        if not small:                                               # the top breaks in two or three planes
            i = rng.randrange(n)
            j = (i + n // 2 + rng.choice((-1, 0, 1))) % n
            A, B = top[i], top[j]
            crease = [A]
            for u in (0.28, 0.52, 0.76):
                crease.append((A[0] + (B[0] - A[0]) * u + rng.uniform(-0.15, 0.15) * rx, A[1] + (B[1] - A[1]) * u + rng.uniform(-0.15, 0.15) * ry))
            crease.append(B)
            run = [top[(i + k) % n] for k in range((j - i) % n + 1)]
            other = [top[(j + k) % n] for k in range((i - j) % n + 1)]
            low = max((run + crease[::-1][1:-1], other + crease[1:-1]), key=lambda q: sum(px + py for px, py in q) / len(q))
            a.fill_path(to_path(low), shade(color, 0.2), 0.75)
            a.ink(crease, DETAIL * 1.3, alpha=0.9)
            m = rng.choice(crease[1:-1])
            k = rng.choice(top)
            a.ink([m, ((m[0] + k[0]) / 2 + rng.uniform(-8, 8), (m[1] + k[1]) / 2 + rng.uniform(-8, 8)), k], DETAIL, alpha=0.75)
        g = skia.Path()
        g.addOval(skia.Rect.MakeXYWH(x - rx * 0.95, y - ry * 0.95, rx * 1.0, ry * 1.0))
        a.fill_path(g, tint(color, 0.45), 0.38, blur=min(rx, ry) * 0.2)
    a.ink(top, DETAIL, closed=True, wob=1.2, alpha=0.8)
    a.ink(rim, OUTLINE * (0.75 if small else 1), closed=True, wob=1.0)


def crags(seed, w, h, line, big=(90, 150), chips=14):
    """An outcrop: big blocks along a line, smaller ones wedged against them, chips at the foot."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng
        rocks = []
        for u, v in line:
            r = rng.uniform(*big)
            rocks.append((u * w, v * h, r * rng.uniform(1.05, 1.5), r * rng.uniform(0.72, 0.95)))
        for x, y, rx, ry in list(rocks):
            for _ in range(3):
                t, r = rng.uniform(0, 6.28), rng.uniform(0.3, 0.55) * rx
                rocks.append((x + rx * 0.95 * math.cos(t), y + ry * 0.95 * math.sin(t), r, r * 0.85))
        for _ in range(chips):
            x, y, rx, ry = rng.choice(rocks)
            t, r = rng.uniform(0, 6.28), rng.uniform(9, 24)
            rocks.append((x + (rx + r) * 1.05 * math.cos(t), y + (ry + r) * 1.05 * math.sin(t), r, r * 0.85))
        rocks.sort(key=lambda q: q[2] * 0.6 - q[1] * 0.25)
        for x, y, rx, ry in rocks:
            x, y = min(max(x, rx + 10), w - rx * 1.15 - 10), min(max(y, ry + 10), h - ry * 1.18 - 10)
            crag(a, x, y, rx, ry, small=rx < 30)
        return a.image()

    return make


# -- a hole in the ground -------------------------------------------------------------------------------


def sinkhole(seed=9966, s=2400, stone=rgb("#a3a196"), deep=rgb("#101c22")):
    """The ground fell in: a jagged rim, ledges of layered rock going down, darkness at the bottom."""

    def make():
        a = Art(s, s, seed)
        rng = a.rng
        m = s / 2
        N = 64
        ph = [rng.uniform(0, 6.28) for _ in range(4)]
        base = [0.455 * s * (1 + 0.05 * math.sin(2 * t + ph[0]) + 0.05 * math.sin(3 * t + ph[1]) + 0.03 * math.sin(5 * t + ph[2])) for t in [2 * math.pi * i / N for i in range(N)]]

        def ring(k, dy, jag):
            out = []
            for i in range(N):
                t = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / N
                r = base[i] * k * (1 + rng.uniform(-jag, jag))
                out.append((m + r * math.cos(t), m + r * 0.96 * math.sin(t) + dy))
            return out

        # each step: a cliff (dark, streaked) and the ledge at its foot (lighter), sinking into the dark
        ks = [(1.0, 0, 0.022), (0.915, 26, 0.03), (0.875, 32, 0.035), (0.77, 62, 0.04), (0.725, 70, 0.045), (0.59, 100, 0.05), (0.54, 108, 0.06), (0.38, 136, 0.07)]
        rings = [ring(*q) for q in ks]
        a.fill_path(to_path(rings[0]), shade(stone, 0.5))
        for q in range(len(rings) - 1):
            A, B = rings[q], rings[q + 1]
            sink = q / (len(rings) - 1)
            cliff = q % 2 == 0
            for i in range(N):
                j = (i + 1) % N
                t = 2 * math.pi * (i + 0.5) / N
                lit = (math.cos(t) + math.sin(t)) / 1.414               # the wall facing the light is the far side
                c = shade(stone, 0.5 - 0.24 * lit) if cliff else shade(stone, 0.2 - 0.14 * lit)
                c = mix(c, deep, min(1, sink * 1.12))
                quad = to_path([A[i], A[j], B[j], B[i]])
                a.fill_path(quad, c)
                a.stroke_path(quad, c, 2)
                if cliff:
                    for _ in range(3):
                        u = rng.random()
                        p0 = (A[i][0] + (A[j][0] - A[i][0]) * u, A[i][1] + (A[j][1] - A[i][1]) * u)
                        p1 = (B[i][0] + (B[j][0] - B[i][0]) * u, B[i][1] + (B[j][1] - B[i][1]) * u)
                        e = rng.uniform(0.45, 1.0)
                        a.ink([p0, (p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e)], DETAIL * rng.uniform(0.8, 1.7), alpha=0.75 * (1 - sink * 0.6), wob=1.5)
                elif rng.random() < 0.3 and sink < 0.6:                 # rubble left on the ledge
                    u, v = rng.random(), rng.uniform(0.3, 0.7)
                    x = (A[i][0] * (1 - u) + A[j][0] * u) * (1 - v) + (B[i][0] * (1 - u) + B[j][0] * u) * v
                    y = (A[i][1] * (1 - u) + A[j][1] * u) * (1 - v) + (B[i][1] * (1 - u) + B[j][1] * u) * v
                    r = rng.uniform(12, 30)
                    crag(a, x, y, r, r * 0.8, mix(stone, deep, min(1, sink * 1.1)), small=True)
            if cliff:                                                   # strata across the face
                for v in (0.35, 0.68):
                    run = [(A[i][0] + (B[i][0] - A[i][0]) * (v + rng.uniform(-0.12, 0.12)), A[i][1] + (B[i][1] - A[i][1]) * (v + rng.uniform(-0.12, 0.12))) for i in range(N)]
                    i = 0
                    while i < N:
                        L = rng.randint(3, 9)
                        a.ink([run[z % N] for z in range(i, i + L)], DETAIL, alpha=0.6 * (1 - sink * 0.6), wob=1.2)
                        i += L + rng.randint(0, 3)
            a.ink(A, OUTLINE * (1.25 if q == 0 else 0.62 - 0.06 * q + 0.1), closed=True, wob=1.0, alpha=1 if q == 0 else 0.9 - 0.5 * sink)
        a.fill_path(to_path(rings[-1]), deep)
        a.ink(rings[-1], DETAIL, closed=True, alpha=0.5)
        rim = to_path(rings[0])
        with a.clip(rim):                                               # the edge throws its shadow in, from the light
            sh = skia.Path(rim)
            sh.offset(s * 0.05, s * 0.06)
            sh.toggleInverseFillType()
            a.fill_path(sh, deep, 0.62, blur=s * 0.022)
            g = skia.Path()
            g.addOval(skia.Rect.MakeXYWH(m - s * 0.24, m - s * 0.18, s * 0.48, s * 0.5))
            a.fill_path(g, deep, 0.75, blur=s * 0.05)
        return a.image()

    return make


def falling_water(seed=9988, w=560, h=1240, water=rgb("#3f86a8")):
    """Water going over an edge at the top and coming apart on the way down. From above, falling away."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng
        layer = Art(w, h, seed + 1)
        m = w / 2
        half = lambda y: 118 + 46 * (y / h) + 8 * math.sin(y / 60)
        ys = [24 + (h - 60) * k / 20 for k in range(21)]
        body = to_path([(m - half(y), y) for y in ys] + [(m + half(y), y) for y in reversed(ys)])
        layer.fill_path(body, water)
        layer.fill_path(body, shade(water, 0.2), 0.3, blur=30)
        for i in range(120):
            u = rng.uniform(-0.98, 0.98)
            y0 = 24 + rng.uniform(0, 0.6) * h * rng.random()
            y1 = min(h - 50, y0 + rng.uniform(0.25, 0.75) * h)
            pts = [(m + u * half(y) + 5 * math.sin(y / 70 + i), y) for y in [y0 + (y1 - y0) * k / 8 for k in range(9)]]
            c = rng.choice([shade(water, 0.3), tint(water, 0.3), tint(water, 0.55), tint(water, 0.85)])
            layer.ink(pts, rng.uniform(12, 26) if i < 40 else rng.uniform(3, 9), color=c, alpha=0.55 if i < 40 else 0.9, wob=0.3)
        for i in range(260):                                            # spray where it breaks up
            q = rng.random() ** 0.5
            y = h * (0.2 + 0.72 * q)
            u = rng.gauss(0, 0.62)
            r = rng.uniform(2, 7) if i > 60 else rng.uniform(16, 40) * q
            o = skia.Path()
            o.addCircle(m + u * half(y), y, r)
            layer.fill_path(o, tint(water, 0.9), 0.9 if i > 60 else 0.4, blur=0 if i > 60 else r * 0.5)
        a.c.drawImageRect(layer.surface.makeImageSnapshot(), skia.Rect.MakeWH(w, h), skia.SamplingOptions(skia.FilterMode.kLinear))
        for side in (-1, 1):
            a.ink([(m + side * half(y), y) for y in range(26, int(h * 0.6), 30)], OUTLINE * 0.8, wob=0.8, alpha=0.9)
        lip = [(m - half(0) - 10, 30), (m - 60, 20), (m + 30, 32), (m + half(0) + 10, 22)]
        a.ink(lip, 9, color=tint(water, 0.9), alpha=0.95, wob=1.2)
        fade = skia.Paint(BlendMode=skia.BlendMode.kDstIn, Shader=skia.GradientShader.MakeLinear([(0, h * 0.5), (0, h - 30)], [skia.ColorBLACK, skia.ColorTRANSPARENT]))
        a.c.drawPaint(fade)
        return a.image()

    return make


# -- a sail on the ground -------------------------------------------------------------------------------


def fallen_sail(seed=9901, w=1500, h=820, cloth=rgb("#e4d6b8")):
    """A torn square sail still tied to its broken yard, lying in folds."""

    def make():
        a = Art(w, h, seed)
        rng = a.rng
        x0, x1, y0 = 170, w - 190, 150
        top = [(x0 + (x1 - x0) * i / 12, y0 + (16 if i % 2 else 0) + 26 * math.sin(i * 0.5)) for i in range(13)]
        right = [(x1 + 22, 300), (x1 - 26, 420), (x1 + 30, 530)]
        hem = [(x1 - 60, 640), (x1 - 170, 560), (x1 - 230, 690), (x1 - 380, 720), (x1 - 450, 610), (x1 - 560, 730), (x1 - 700, 700), (x1 - 800, 745), (x0 + 210, 660), (x0 + 90, 700), (x0 + 20, 600)]
        left = [(x0 + 44, 450), (x0 - 26, 320)]
        pts = top + right + hem + left

        def inside(art, path):
            for i in range(11):                                        # the folds hang from the ties
                x = x0 + (x1 - x0) * (i + rng.uniform(0.3, 0.7)) / 11
                d = rng.uniform(-70, 70)
                L = rng.uniform(300, 560)
                fold = [(x, y0), (x + d * 0.3, y0 + L * 0.35), (x + d * 0.7, y0 + L * 0.7), (x + d, y0 + L)]
                k = rng.uniform(16, 34)
                band = to_path(chaikin(fold + [(px + k * (1 - i2 * 0.12), py) for i2, (px, py) in enumerate(reversed(fold))], True, 2))
                art.fill_path(band, shade(cloth, 0.36), 0.62, blur=7)
                lit = to_path(chaikin([(px - k * 0.9, py) for px, py in fold] + [(px - k * 0.2, py) for px, py in reversed(fold)], True, 2))
                art.fill_path(lit, tint(cloth, 0.6), 0.7, blur=6)
                art.ink(chaikin(fold, False, 2), DETAIL, color=shade(cloth, 0.62), alpha=0.85)
            for y in (300, 470):                                       # seams
                art.ink([(x, y + 14 * math.sin(x / 90)) for x in range(60, w - 40, 60)], FINE, color=shade(cloth, 0.5), alpha=0.7)

        f = to_path(chaikin(pts, True, 1))
        f.offset(14, 18)
        a.fill_path(f, SHADE, 0.4, blur=10)
        a.shape(pts, cloth, outline=OUTLINE, corner=10, depth=16, mottle=0.1, detail=inside)
        for x, y in ((x0 + 330, 420), (x1 - 300, 470)):                 # holes
            a.shape(blob(x, y, 34, rng, 8, 0.4), rgb("#7d6448"), outline=DETAIL, corner=2, depth=8, shade_k=0.8, light_k=0)
        wood = rgb("#8a6242")
        yard = [(60, 128), (420, 116), (900, 124), (w - 150, 138), (w - 96, 126), (w - 112, 150), (w - 66, 158), (w - 130, 172), (900, 168), (420, 162), (62, 160)]

        def grain(art, path):
            for _ in range(16):
                x, y = rng.uniform(70, w - 260), rng.uniform(126, 160)
                art.ink([(x, y), (x + 60, y + 1), (x + rng.uniform(100, 180), y + 2)], FINE, alpha=0.5)

        a.shape(yard, wood, outline=OUTLINE, corner=5, depth=10, detail=grain)
        for i in range(1, 12, 2):                                      # the ties
            x = x0 + (x1 - x0) * i / 12
            a.shape([(x - 8, 108), (x + 8, 108), (x + 10, 184), (x - 6, 184)], rgb("#cdb88e"), outline=DETAIL, corner=3, depth=3)
        rope = [(w - 180, 160), (w - 110, 240), (w - 60, 330), (w - 120, 400), (w - 70, 470)]
        a.ink(chaikin(rope, False, 3), 7, taper=False)
        a.ink(chaikin(rope, False, 3), 4, color=rgb("#cdb88e"), taper=False)
        return a.image()

    return make


# -- giant trees ---------------------------------------------------------------------------------------

BARK = rgb("#7c5a40")
PITH = rgb("#d2a873")


def curve_pts(ctrl, n=14):
    """Catmull-Rom through the control points."""
    p = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            u = k / n
            out.append(tuple(0.5 * (2 * p[i][c] + (p[i + 1][c] - p[i - 1][c]) * u + (2 * p[i - 1][c] - 5 * p[i][c] + 4 * p[i + 1][c] - p[i + 2][c]) * u * u
                                    + (3 * p[i][c] - p[i - 1][c] - 3 * p[i + 1][c] + p[i + 2][c]) * u ** 3) for c in (0, 1)))
    return out + [ctrl[-1]]


def limb(a, ctrl, w0, w1, color, knots=2, open_start=True):
    """A thick branch or root: tapered, rounded by its shading, with the bark running along it."""
    rng = a.rng
    c = curve_pts(ctrl)
    n = len(c)
    nor = []
    for i in range(n):
        p, q = c[max(0, i - 1)], c[min(n - 1, i + 1)]
        d = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        nor.append((-(q[1] - p[1]) / d, (q[0] - p[0]) / d))
    ph = rng.uniform(0, 6)
    wid = [((w0 + (w1 - w0) * (i / (n - 1)) ** 0.8) * (1 + 0.07 * math.sin(i * 0.55 + ph) + 0.05 * math.sin(i * 1.3))) / 2 for i in range(n)]
    side = lambda k: [(c[i][0] + nor[i][0] * wid[i] * k, c[i][1] + nor[i][1] * wid[i] * k) for i in range(n)]
    L, R = side(1), side(-1)
    rim = L + R[::-1]
    path = to_path(rim)
    f = skia.Path(path)
    f.offset(w0 * 0.1, w0 * 0.14)
    a.fill_path(f, SHADE, 0.42, blur=w0 * 0.07)
    a.fill_path(path, color)
    with a.clip(path):
        a.mottle(path.getBounds(), color, 0.09)
        for k0, k1, col, al in ((0.35, 1.05, None, 0.0), (-1.05, -0.35, None, 0.0)):
            band = to_path(side(k0) + side(k1)[::-1])
            m = n // 2
            s = (nor[m][0] + nor[m][1]) * (1 if k0 > 0 else -1)         # > 0: this side looks away from the light
            a.fill_path(band, shade(color, 0.5) if s > 0 else tint(color, 0.34), 0.62 if s > 0 else 0.5, blur=w0 * 0.09)
        for k in range(max(3, int(w0 / 17))):                         # bark: long broken ridges
            u = -0.86 + 1.72 * (k + rng.uniform(0.2, 0.8)) / max(3, int(w0 / 17))
            i = rng.randint(0, 6)
            while i < n - 4:
                j = min(n - 1, i + rng.randint(5, 16))
                seg = [(c[q][0] + nor[q][0] * wid[q] * (u + 0.05 * math.sin(q * 0.8 + k)), c[q][1] + nor[q][1] * wid[q] * (u + 0.05 * math.sin(q * 0.8 + k))) for q in range(i, j + 1)]
                a.ink(seg, DETAIL * rng.uniform(0.8, 1.5), color=shade(color, 0.72), alpha=0.85, wob=1.2)
                i = j + rng.randint(1, 4)
        for _ in range(knots):
            q = rng.randint(int(n * 0.12), int(n * 0.6))
            u = rng.uniform(-0.4, 0.4)
            x, y = c[q][0] + nor[q][0] * wid[q] * u, c[q][1] + nor[q][1] * wid[q] * u
            r = wid[q] * 0.34
            t = math.atan2(nor[q][0], -nor[q][1])
            for s, al in ((1.0, 0.9), (0.55, 0.9)):
                e = [(x + r * s * 1.5 * math.cos(v) * math.cos(t) - r * s * 0.8 * math.sin(v) * math.sin(t), y + r * s * 1.5 * math.cos(v) * math.sin(t) + r * s * 0.8 * math.sin(v) * math.cos(t)) for v in [2 * math.pi * z / 14 for z in range(14)]]
                if s < 1:
                    a.fill_path(to_path(e), shade(color, 0.62))
                a.ink(e, DETAIL, closed=True, color=shade(color, 0.75), alpha=al)
    a.ink((R[::-1] + L)[: 2 * n] if open_start else rim, OUTLINE, closed=not open_start, taper=False, wob=0.6)
    return c


def giant_limb(seed, w, h, main, forks, w0=230, w1=46, color=BARK):
    """The limb of a giant tree. It starts at the left edge of the canvas, to tuck it under the trunk."""

    def make():
        a = Art(w, h, seed)
        P = lambda q: (q[0] * w, q[1] * h)
        c = curve_pts([P(q) for q in main])
        for k, tip, f0 in forks:
            s = c[int(k * (len(c) - 1))]
            e = P(tip)
            mid = ((s[0] + e[0]) / 2 + a.rng.uniform(-30, 30), (s[1] + e[1]) / 2 + a.rng.uniform(-30, 30))
            limb(a, [s, mid, e], f0, f0 * 0.22, color, 0)
        limb(a, [P(q) for q in main], w0, w1, color)
        return a.image()

    return make


def giant_trunk(seed=9971, s=1720):
    """A giant tree cut across, seen from above: thick furrowed bark, uneven rings, a few radial splits."""

    def make():
        a = Art(s, s, seed)
        rng = a.rng
        m = s / 2
        R = s * 0.45
        ph = [rng.uniform(0, 6.28) for _ in range(5)]
        lob = lambda t: 1 + 0.035 * math.sin(3 * t + ph[0]) + 0.028 * math.sin(5 * t + ph[1]) + 0.016 * math.sin(9 * t + ph[2])
        N = 220
        rim = []
        for i in range(N):
            t = 2 * math.pi * i / N
            k = lob(t) * (1 + (0.022 if i % 5 < 2 else -0.018) * rng.uniform(0.5, 1.5))
            rim.append((m + R * k * math.cos(t), m + R * k * math.sin(t)))
        f = to_path(rim)
        f.offset(26, 32)
        a.fill_path(f, SHADE, 0.5, blur=26)

        def bark(art, path):
            for i in range(150):                                       # furrows running down the side
                t = 2 * math.pi * i / 150 + rng.uniform(-0.01, 0.01)
                r0, r1 = R * lob(t) * rng.uniform(0.83, 0.88), R * lob(t) * rng.uniform(0.94, 1.02)
                art.ink([(m + r0 * math.cos(t), m + r0 * math.sin(t)), (m + r1 * math.cos(t + 0.012), m + r1 * math.sin(t + 0.012))], DETAIL * rng.uniform(1, 2), color=shade(BARK, 0.72), alpha=0.9)

        a.shape(rim, BARK, outline=OUTLINE * 1.3, corner=8, depth=46, shade_k=0.6, detail=bark)
        wood = [(m + R * 0.84 * lob(t) * math.cos(t), m + R * 0.84 * lob(t) * math.sin(t)) for t in [2 * math.pi * i / 120 for i in range(120)]]

        def rings(art, path):
            q = 0.8
            k = 0
            while q > 0.05:
                col = shade(PITH, 0.42)
                cx, cy = m - R * 0.05 * (0.84 - q), m - R * 0.07 * (0.84 - q)
                pts = [(cx + R * q * (1 + (lob(t) - 1) * (0.4 + q * 0.7) + 0.007 * math.sin(11 * t + k)) * math.cos(t), cy + R * q * (1 + (lob(t) - 1) * (0.4 + q * 0.7) + 0.007 * math.sin(11 * t + k)) * math.sin(t)) for t in [2 * math.pi * i / 96 for i in range(96)]]
                if k % 4 == 1:
                    p = to_path(pts)
                    art.stroke_path(p, shade(PITH, 0.3), R * 0.035, 0.3, blur=6)
                gap = rng.randint(0, 95)
                run = pts[gap:] + pts[:gap]
                art.ink(run[: rng.randint(66, 95)], DETAIL * rng.uniform(0.7, 1.5), color=col, alpha=rng.uniform(0.55, 0.9), wob=0.6)
                q -= rng.uniform(0.028, 0.052)
                k += 1
            for _ in range(7):                                         # splits from the heart
                t = rng.uniform(0, 6.28)
                r0, r1 = rng.uniform(0.05, 0.3) * R, rng.uniform(0.5, 0.8) * R
                art.ink([(m + (r0 + (r1 - r0) * z / 5) * math.cos(t + 0.02 * math.sin(z)), m + (r0 + (r1 - r0) * z / 5) * math.sin(t + 0.02 * math.sin(z))) for z in range(6)], rng.uniform(3, 7), color=shade(PITH, 0.7), alpha=0.9)

        a.shape(wood, PITH, outline=DETAIL * 1.6, corner=4, depth=22, shade_k=0.35, light_k=0.4, mottle=0.1, detail=rings)
        return a.image()

    return make


# -- shadows along a line ----------------------------------------------------------------------------


def shadow_strip(seed, one_sided, strength=0.62, w=512, h=256):
    """A shadow to lay along a wall or a cliff: dense on the line and fading out, either to both sides or only to one."""

    def make():
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None].repeat(w, 1)
        n = periodic_noise(w, w, 128, seed)[:: w // h][:h]
        if one_sided:
            d = (yy - 0.04) / 0.92 + 0.16 * (n - 0.5)
            v = np.clip(1 - d, 0, 1) ** 1.25 * np.clip((yy - 0.02) / 0.03, 0, 1)
        else:
            v = np.clip(1 - np.abs(yy - 0.5) / 0.46 - 0.22 * (n - 0.5) * (np.abs(yy - 0.5) > 0.1), 0, 1) ** 1.2
        v *= np.clip(np.minimum(yy, 1 - yy) / 0.03, 0, 1)
        out = np.zeros((h, w, 4), np.uint8)
        out[..., :3] = SHADE
        out[..., 3] = (np.clip(v, 0, 1) * strength * 255).astype(np.uint8)
        return Image.fromarray(out, "RGBA")

    return make


SHADE_PATHS = {
    "Cast Shadow": shadow_strip(9801, True),
    "Soft Shadow": shadow_strip(9812, False, 0.55),
}

SHADING = {
    "Shade Wash": wash(9001, 1280, 1024, SHADE, 0.27),
    "Shade Wash 2": wash(9012, 1400, 860, SHADE, 0.27, 8),
    "Shade Wash 3": wash(9023, 960, 960, SHADE, 0.27, 6),
    "Light Wash": wash(9101, 1280, 1024, SUN, 0.26),
    "Light Wash 2": wash(9112, 1000, 860, SUN, 0.26, 6),
    "Drift": drift(9201, 1000, 460),
    "Drift 2": drift(9212, 760, 520),
    "Drift 3": drift(9223, 520, 340),
    "Loose Slabs": slabs(9301, 620, 420, 26),
    "Loose Slabs 2": slabs(9312, 460, 640, 30),
    "Loose Slabs 3": slabs(9323, 360, 300, 12),
    "Ground Cracks": cracks(9401, 720, 640, 4),
    "Ground Cracks 2": cracks(9412, 900, 420, 2),
    "Ground Cracks 3": cracks(9423, 480, 480, 3),
    "Ink Hatching": hatching(9501),
    "Ink Hatching 2": hatching(9512),
    "Crag": crags(9851, 900, 620, ((0.36, 0.42), (0.64, 0.58)), (120, 165)),
    "Crag 2": crags(9862, 1240, 660, ((0.2, 0.5), (0.44, 0.42), (0.66, 0.56), (0.84, 0.46)), (100, 150), 20),
    "Crag 3": crags(9873, 1240, 700, ((0.2, 0.42), (0.42, 0.58), (0.64, 0.44), (0.82, 0.6)), (110, 160), 20),
    "Crag 4": crags(9884, 560, 460, ((0.5, 0.48),), (110, 130), 10),
    "Crag (Small)": crags(9895, 340, 280, ((0.48, 0.48),), (56, 66), 5),
    "Sinkhole": sinkhole(),
    "Falling Water": falling_water(),
    "Fallen Sail": fallen_sail(),
    "Giant Branch": giant_limb(9911, 2000, 900, ((-0.02, 0.52), (0.2, 0.47), (0.45, 0.56), (0.7, 0.44), (0.95, 0.5)), ((0.4, (0.66, 0.9), 96), (0.62, (0.86, 0.12), 84), (0.8, (0.96, 0.78), 54))),
    "Giant Branch 2": giant_limb(9922, 1800, 900, ((-0.02, 0.46), (0.24, 0.54), (0.5, 0.44), (0.74, 0.56), (0.95, 0.42)), ((0.34, (0.56, 0.08), 100), (0.6, (0.82, 0.92), 90)), 210, 40),
    "Giant Root": giant_limb(9933, 2000, 1000, ((-0.02, 0.4), (0.16, 0.52), (0.36, 0.36), (0.56, 0.58), (0.76, 0.42), (0.95, 0.56)), ((0.22, (0.42, 0.92), 110), (0.45, (0.68, 0.1), 90), (0.62, (0.88, 0.92), 80)), 200, 22, rgb("#5e4a44")),
    "Giant Root 2": giant_limb(9944, 1500, 900, ((-0.02, 0.6), (0.22, 0.42), (0.46, 0.62), (0.7, 0.36), (0.94, 0.4)), ((0.3, (0.46, 0.1), 80), (0.55, (0.8, 0.88), 80)), 150, 18, rgb("#5e4a44")),
    "Giant Trunk": giant_trunk(),
    "Creeping Ivy": ivy(9601, 640, 420, 150),
    "Creeping Ivy 2": ivy(9612, 420, 420, 100),
    "Creeping Ivy 3": ivy(9623, 760, 320, 160),
    "Leafy Canopy": canopy(9701, LEAF),
    "Leafy Canopy 2": canopy(9712, LEAF, 760, 8, 50, 1.2),
    "Leafy Canopy (Deep)": canopy(9723, DEEP, 900, 10),
    "Leafy Canopy (Olive)": canopy(9734, OLIVE, 720, 8, 48),
    "Leafy Canopy (Rust)": canopy(9745, RUST, 820, 9),
    "Leafy Canopy (Colorable)": canopy(9756, FREE, 860, 9),
    "Leafy Bush": canopy(9767, LEAF, 360, 6, 40),
    "Leafy Bush (Deep)": canopy(9778, DEEP, 400, 6, 42, 1.25),
    "White Rosebush": rosebush(9791, LEAF, rgb("#f1ece0")),
    "Red Rosebush": rosebush(9793, DEEP, rgb("#b3202c")),
    "Leafy Bush (Colorable)": canopy(9789, FREE, 380, 6, 40),
}
SHADING_COLORABLE = {n for n in SHADING if n.startswith(("Drift", "Loose Slabs", "Crag")) or "Colorable" in n}
