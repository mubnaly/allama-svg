# -*- coding: utf-8 -*-
"""hatchlib.py — هندسة مساعدة: مسار ناعم من نقاط + تظليل مقصوص جوه الشكل.

التظليل هنا محسوب مش مرسوم بالعين: بنلفّ الشكل بزاوية، بنقطع خطوط متوازية
مع حدوده، ونرجّع المقاطع اللي جوه. كده الخطوط مستحيل تخرج بره الجسم.
"""
import math


def smooth_path(pts, closed=True, tension=1.0):
    """Catmull-Rom → cubic Bezier. مسار ناعم يعدّي على كل نقطة."""
    n = len(pts)
    if n < 2:
        return ""
    out = ["M%.1f %.1f" % pts[0]]
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)]
        p3 = pts[(i + 2) % n] if closed else pts[min(i + 2, n - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6.0 * tension, p1[1] + (p2[1] - p0[1]) / 6.0 * tension)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6.0 * tension, p2[1] - (p3[1] - p1[1]) / 6.0 * tension)
        out.append("C%.1f %.1f %.1f %.1f %.1f %.1f" % (c1[0], c1[1], c2[0], c2[1], p2[0], p2[1]))
    if closed:
        out.append("Z")
    return " ".join(out)


def _rot(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def hatch_poly(poly, angle=40.0, spacing=11.0, back_only=True, min_len=6.0, frac=1.0,
               max_len=13.0, gap=6.0):
    """مقاطع تظليل جوه مضلّع، بزاوية `angle` درجة، كل `spacing` بكسل."""
    a = math.radians(angle)
    rp = [_rot(p, -a) for p in poly]
    ys = [p[1] for p in rp]
    # حدود الشكل في الإحداثيات الأصلية — «الضهر» هو النص اليسار منها
    xo = [p[0] for p in poly]
    x_lo, x_hi = min(xo), max(xo)
    edge = x_lo + frac * (x_hi - x_lo)
    segs = []
    y = min(ys) + spacing * 0.5
    while y < max(ys):
        xs = []
        for i in range(len(rp)):
            x1, y1 = rp[i]
            x2, y2 = rp[(i + 1) % len(rp)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                t = (y - y1) / (y2 - y1)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa, xb = xs[i], xs[i + 1]
            if xb - xa < min_len:
                continue
            if back_only:
                m = _rot(((xa + xb) / 2.0, y), a)   # منتصف المقطع في الأصل
                if m[0] > edge:
                    continue
            # نقطّع المقطع لشرطات قصيرة — التظليل بيتقري كخطوط مش كخط قطري
            t = xa
            while t + min_len <= xb:
                e = min(t + max_len, xb)
                p1 = _rot((t, y), a)
                p2 = _rot((e, y), a)
                segs.append("M%.1f %.1f L%.1f %.1f" % (p1[0], p1[1], p2[0], p2[1]))
                t = e + gap
        y += spacing
    return segs
