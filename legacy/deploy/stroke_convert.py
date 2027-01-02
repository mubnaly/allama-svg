#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skeleton -> stroke: تحويل صورة لخط مركزي، وقياس نسبة اللي بيطلع خط نظيف.

مش بنقيس "حلو/وحش": بنقيس تلات حاجات قبل ما نشوف النتيجة:
  coverage  = نسبة نقاط الهيكل اللي الخط المرسوم بيغطيها (مش مقطّع)   >= 0.85
  spur      = نسبة المسارات الأقصر من 25 وحدة (أطراف ميتة/زغللة)      <= 0.15
  ink_iou   = تطابق الخط مع الحبر الأصلي                              >= 0.60
الصورة بتتحسب "خط نظيف" لو التلاتة عدّوا.
"""
import io, json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, binary_closing, disk, remove_small_objects
from skimage.measure import approximate_polygon
from skimage.filters import threshold_otsu
import resvg_py

SIZE = 512


def ink_mask(img, kind="line"):
    g = np.asarray(img.convert("L").resize((SIZE, SIZE), Image.LANCZOS), np.float32)
    if kind == "photo":
        # حواف + عتبة محلية: الصور مش خطوط، فبناخد الحواف
        gx = ndi.sobel(g, axis=1); gy = ndi.sobel(g, axis=0)
        m = np.hypot(gx, gy) > np.percentile(np.hypot(gx, gy), 88)
    else:
        # عتبة أوتسو على المستوى الكامل — الحبر عادةً الأقلية
        t = threshold_otsu(g)
        dark = g < t
        m = dark if dark.mean() <= 0.5 else ~dark
    m = binary_closing(m, disk(1))
    m = remove_small_objects(m, 40)
    return m


def _nbrs(p, pts):
    y, x = p
    return [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
            if (dy or dx) and (y + dy, x + dx) in pts]


def prune_spurs(sk, max_len=12, rounds=6):
    """يقص الأطراف الميتة القصيرة (شعر الهيكل) قبل التتبع."""
    sk = sk.copy()
    for _ in range(rounds):
        pts = set(map(tuple, np.argwhere(sk)))
        deg = {p: len(_nbrs(p, pts)) for p in pts}
        ends = [p for p in pts if deg[p] == 1]
        remove = set()
        for e in ends:
            path = [e]; prev = None; cur = e
            for _ in range(max_len):
                nb = [q for q in _nbrs(cur, pts) if q != prev]
                if not nb:
                    break
                prev, cur = cur, nb[0]
                path.append(cur)
                if deg.get(cur, 0) >= 3:
                    remove.update(path[:-1])
                    break
        if not remove:
            break
        for y, x in remove:
            sk[y, x] = False
    return sk


def trace_skeleton(sk):
    """يمشي على الهيكل ويفضل مكمّل في اتجاهه عند التقاطعات (أقل تقطيع)."""
    pts = set(map(tuple, np.argwhere(sk)))
    deg = {p: len(_nbrs(p, pts)) for p in pts}
    used = set()
    lines = []

    def step_dir(prev, cur):
        return (cur[0] - prev[0], cur[1] - prev[1])

    def walk(start, first):
        line = [start, first]
        used.add((start, first)); used.add((first, start))
        prev, cur = start, first
        while True:
            cand = [q for q in _nbrs(cur, pts) if (cur, q) not in used]
            if not cand:
                break
            if deg.get(cur, 0) == 2:
                q = cand[0]
            else:
                d = step_dir(prev, cur)
                nd = math.hypot(*d) or 1.0
                def score(q):
                    e = step_dir(cur, q); ne = math.hypot(*e) or 1.0
                    return (d[0] * e[0] + d[1] * e[1]) / (nd * ne)
                q = max(cand, key=score)
                if score(q) < 0.2:      # مش مكمّل للاتجاه: اقفل الخط هنا
                    break
            used.add((cur, q)); used.add((q, cur))
            line.append(q)
            prev, cur = cur, q
        return line

    for p in sorted(pts):
        if deg.get(p, 0) == 1:
            for q in _nbrs(p, pts):
                if (p, q) not in used:
                    lines.append(walk(p, q))
    for p in sorted(pts):
        for q in _nbrs(p, pts):
            if (p, q) not in used:
                lines.append(walk(p, q))
    out = []
    for ln in lines:
        if len(ln) < 3:
            continue
        arr = np.array([(x, y) for y, x in ln], float)
        simp = approximate_polygon(arr, tolerance=1.6)
        if len(simp) >= 2:
            out.append(simp)
    return out


def plen(pts):
    return float(np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1])).sum())


def to_svg(lines, width):
    d = []
    for pts in lines:
        s = "M%.1f %.1f" % (pts[0][0], pts[0][1])
        s += "".join(" L%.1f %.1f" % (x, y) for x, y in pts[1:])
        d.append('<path d="%s" fill="none" stroke="#1F2937" stroke-width="%s" '
                 'stroke-linecap="round" stroke-linejoin="round"/>' % (s, width))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" '
            'height="512">\n' + "\n".join(d) + "\n</svg>\n")


def raster(svg_path):
    b = resvg_py.svg_to_bytes(svg_path=svg_path, width=SIZE, height=SIZE)
    im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
    bg = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    bg.paste(im, mask=im.split()[3])
    return np.asarray(bg.convert("L")) < 200


def run(img, kind, outdir, tag, widths=(2, 2.5, 3, 3.5, 4, 5, 6, 7)):
    os.makedirs(outdir, exist_ok=True)
    mask = ink_mask(img, kind)
    sk = skeletonize(ndi.median_filter(mask.astype(np.uint8), size=3).astype(bool))
    sk = prune_spurs(sk)
    lines = trace_skeleton(sk)
    if not lines:
        return None
    best = None
    for w in widths:
        p = os.path.join(outdir, "%s-w%s.svg" % (tag, w))
        open(p, "w").write(to_svg(lines, w))
        r = raster(p)
        inter = np.logical_and(r, mask).sum(); union = np.logical_or(r, mask).sum()
        iou = float(inter) / union if union else 0.0
        if best is None or iou > best[1]:
            best = (w, iou, p, r)
    w, iou, p, r = best
    rd = ndi.binary_dilation(r, np.ones((3, 3)))
    coverage = float(np.logical_and(rd, sk).sum()) / max(1, sk.sum())
    lengths = np.array([plen(l) for l in lines])
    spur = float((lengths < 25).sum()) / len(lengths)
    return dict(tag=tag, kind=kind, paths=len(lines), stroke=w,
                coverage=round(coverage, 3), spur=round(spur, 3),
                ink_iou=round(iou, 3), ink_len=int(lengths.sum()),
                svg=p, clean=bool(coverage >= 0.85 and spur <= 0.15 and iou >= 0.60))


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "vtest10")
    out = os.path.join(root, "vtest10", "out")
    rows = []
    for f in sorted(os.listdir(src_dir)):
        if not f.endswith(".img"):
            continue
        img = Image.open(os.path.join(src_dir, f)).convert("RGB")
        kind = "line"
        r = run(img, kind, out, f[:-4])
        if r:
            rows.append(r)
            print("%-8s paths=%-5d w=%-4s cov=%-6s spur=%-6s iou=%-6s clean=%s"
                  % (r["tag"], r["paths"], r["stroke"], r["coverage"], r["spur"], r["ink_iou"], r["clean"]))
    json.dump(rows, open(os.path.join(out, "report.json"), "w"), ensure_ascii=False, indent=1)
    n = len(rows); c = sum(1 for r in rows if r["clean"])
    print("\nCLEAN %d/%d = %.0f%%" % (c, n, 100.0 * c / max(1, n)))
