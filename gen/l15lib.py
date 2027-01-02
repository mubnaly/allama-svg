# -*- coding: utf-8 -*-
"""أدوات المستوى ١.٥: هيكل + أطراف + راس، عشان الخمس أوضاع تطلع من نفس النسب.

القاعدة: ٣٠–٣٥ مسار، مفيش تظليل، الوش خط فك + خط أنف بس،
الهدوم ياقة + كسرة كوع + كسرة ركبة.
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "app"))
import hatchlib as H
import chalkstyle

STROKE = 4


def f(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def smooth(pts, t=0.1):
    return H.smooth_path(pts, tension=t)


def cubic(pts):
    return "M%s %s C%s %s %s %s %s %s" % tuple(f(c) for p in pts for c in p)


def limb(pts, widths, tension=0.1):
    """طرف متدرّج العرض حوالين خط المفاصل."""
    left, right = [], []
    n = len(pts)
    for i, (p, w) in enumerate(zip(pts, widths)):
        if i == 0:
            d = (pts[1][0] - p[0], pts[1][1] - p[1])
        elif i == n - 1:
            d = (p[0] - pts[-2][0], p[1] - pts[-2][1])
        else:
            d = (pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1])
        L = math.hypot(*d) or 1.0
        nx, ny = -d[1] / L, d[0] / L
        left.append((p[0] + nx * w, p[1] + ny * w))
        right.append((p[0] - nx * w, p[1] - ny * w))
    return smooth(left + right[::-1], tension)


def capsule(a, b, w, t=0.12):
    return limb([a, b], [w, w], t)


# ── الراس ─────────────────────────────────────────────────────────────
_HEAD = [(256, 66), (271, 69), (279, 79), (281, 91), (284, 99), (279, 103),
         (281, 108), (277, 114), (271, 121), (262, 126), (250, 126),
         (239, 121), (232, 111), (231, 97), (234, 82), (243, 70)]
_NOSE = [(281, 100), (278, 99), (276, 102), (277, 105)]
_JAW = [(262, 122), (266, 119), (269, 119), (271, 121)]
_HAIR1 = [(236, 84), (243, 74), (254, 70), (265, 72)]
_HAIR2 = [(232, 92), (233, 84), (238, 77), (246, 73)]
_EAR = [(233, 97), (237, 94), (241, 95), (241, 100)]


def head(cx=256.0, cy=96.0, s=1.0, flip=1):
    def T(p):
        return (cx + (p[0] - 256) * s * flip, cy + (p[1] - 96) * s)
    return [smooth([T(p) for p in _HEAD], 0.55),
            cubic([T(p) for p in _NOSE]),
            cubic([T(p) for p in _JAW]),
            cubic([T(p) for p in _HAIR1]),
            cubic([T(p) for p in _HAIR2]),
            cubic([T(p) for p in _EAR])]


# ── الجسم ─────────────────────────────────────────────────────────────
def torso(neck_l, neck_r, sh_l, sh_r, wa_l, wa_r, hi_l, hi_r, crotch,
          tension=0.1):
    pts = [neck_l, sh_l, wa_l, hi_l, crotch, hi_r, wa_r, sh_r, neck_r]
    return smooth(pts, tension)


def collar(neck_l, neck_r, dip):
    return "M%s %s L%s %s L%s %s" % (f(neck_l[0]), f(neck_l[1]),
                                     f(dip[0]), f(dip[1]),
                                     f(neck_r[0]), f(neck_r[1]))


def hem(a, b):
    return "M%s %s L%s %s" % (f(a[0]), f(a[1]), f(b[0]), f(b[1]))


def hand(x, y, dx=0, dy=14, w=7):
    """كف مبسّطة: كبسولة + إبهام."""
    return [capsule((x, y), (x + dx, y + dy), w),
            "M%s %s L%s %s" % (f(x - w), f(y + 5), f(x - w - 6), f(y + 9))]


def shoe(ax, ay, w=13, dx=0, sole=True):
    out = ["M%s %s L%s %s L%s %s L%s %s Z" % (
        f(ax - w + 2), f(ay), f(ax + w - 2), f(ay),
        f(ax + w + dx), f(ay + 16), f(ax - w - 2 + dx), f(ay + 16))]
    if sole:
        out.append("M%s %s L%s %s" % (f(ax - w + 1 + dx), f(ay + 9),
                                      f(ax + w - 1 + dx), f(ay + 9)))
    return out


def doc(paths):
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in paths]
    return chalkstyle.document(shapes)


def write(out_dir, name, paths):
    path = os.path.join(out_dir, name + ".svg")
    open(path, "w", encoding="utf-8").write(doc(paths))
    return path, len(paths)
