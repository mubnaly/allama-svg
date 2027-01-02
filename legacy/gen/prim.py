# -*- coding: utf-8 -*-
"""أدوات الرسم: كل خط بيتحسب هنا، والاهتزاز بيتم على نفس النقاط."""
import math, random
from contract import CONTRACT, INK

W = CONTRACT["stroke"]
AMP = CONTRACT["wobble"]
MINF = CONTRACT["min_feature"]


def densify(pts, step=9.0):
    out = []
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        d = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(d / step))
        for k in range(n):
            t = k / n
            out.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
    out.append(pts[-1])
    return out


def smooth_path(pts, closed=False):
    n = len(pts)
    if n < 3:
        return "M%.1f %.1f" % pts[0] + "".join(" L%.1f %.1f" % p for p in pts[1:])
    if closed:
        pts = list(pts) + [pts[0]]
        n = len(pts)
    d = "M%.1f %.1f" % pts[0]
    for i in range(n - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
        d += " C%.1f %.1f %.1f %.1f %.1f %.1f" % (c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        d += " Z"
    return d


class Canvas(object):
    def __init__(self, seed=1):
        self.paths = []
        self.colors = set()
        self.seed = seed
        self._n = 0

    def _seed(self):
        self._n += 1
        return self.seed * 1000 + self._n

    def stroke(self, pts, color=INK, closed=False, amp=AMP, smooth=True):
        rng = random.Random(self._seed())
        dense = densify(pts)
        wob = []
        for i, (x, y) in enumerate(dense):
            if i in (0, len(dense) - 1):
                wob.append((x, y))
            else:
                wob.append((x + rng.uniform(-amp, amp), y + rng.uniform(-amp, amp)))
        if smooth:
            d = smooth_path(wob, closed)
        else:
            d = "M%.1f %.1f" % wob[0] + "".join(" L%.1f %.1f" % p for p in wob[1:])
            d += " Z" if closed else ""
        self.colors.add(color)
        self.paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="%d" '
                          'stroke-linecap="%s" stroke-linejoin="%s"/>'
                          % (d, color, W, CONTRACT["cap"], CONTRACT["join"]))

    # ---- أدوات مركبة
    def line(self, x1, y1, x2, y2, color=INK, amp=AMP):
        self.stroke([(x1, y1), (x2, y2)], color, amp=amp)

    def poly(self, pts, color=INK, closed=False, smooth=False, amp=AMP):
        self.stroke(pts, color, closed=closed, smooth=smooth, amp=amp)

    def quad(self, p0, p1, ctrl, color=INK, n=28, amp=0.5):
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t * t * p1[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t * t * p1[1]))
        self.stroke(pts, color, amp=amp)

    def circle(self, cx, cy, r, color=INK, squash=1.0, rot=0.0, n=44, amp=None):
        amp = min(1.2, r * 0.025) if amp is None else amp
        pts = []
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            rr = r + random.Random(self._seed()).uniform(-amp, amp)
            x, y = rr * math.cos(a), rr * math.sin(a) * squash
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                        cy + x * math.sin(rot) + y * math.cos(rot)))
        self.stroke(pts, color, amp=0.3)

    def ellipse(self, cx, cy, rx, ry, rot=0.0, color=INK, n=48, amp=None):
        amp = min(0.9, min(rx, ry) * 0.03) if amp is None else amp
        pts = []
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                        cy + x * math.sin(rot) + y * math.cos(rot)))
        self.stroke(pts, color, amp=amp)

    def arc(self, cx, cy, r, a0, a1, color=INK, squash=1.0, amp=0.8):
        n = max(10, int(abs(a1 - a0) / (2 * math.pi) * 40))
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
                cy + r * math.sin(a0 + (a1 - a0) * i / n) * squash) for i in range(n + 1)]
        self.stroke(pts, color, amp=amp)

    def dot(self, cx, cy, r, color=INK):
        self.colors.add(color)
        self.paths.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (cx, cy, r, color))

    def arrow(self, x1, y1, x2, y2, color=INK, head=18):
        self.line(x1, y1, x2, y2, color)
        a = math.atan2(y2 - y1, x2 - x1)
        self.poly([(x2 - head * math.cos(a - 0.45), y2 - head * math.sin(a - 0.45)),
                   (x2, y2),
                   (x2 - head * math.cos(a + 0.45), y2 - head * math.sin(a + 0.45))], color)

    def wave(self, x0, x1, y, amp, cycles, color=INK, n=None):
        n = n or max(24, int(cycles * 16))
        pts = [(x0 + (x1 - x0) * i / n, y - amp * math.sin(2 * math.pi * cycles * i / n))
               for i in range(n + 1)]
        self.stroke(pts, color, amp=0.3)

    def regular(self, cx, cy, r, sides, rot=0.0, color=INK):
        pts = [(cx + r * math.cos(rot + 2 * math.pi * i / sides),
                cy + r * math.sin(rot + 2 * math.pi * i / sides)) for i in range(sides)]
        self.poly(pts, color, closed=True)

    def svg(self):
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" '
                'width="512" height="512">\n' + "\n".join(self.paths) + "\n</svg>\n")
