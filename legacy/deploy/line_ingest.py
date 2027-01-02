#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""line_ingest.py — صورة → أصل `line` بالعقد، بالسقف.

بيقبل الصورة بس لو طلعت رسم خطي نضيف: تغطية >= 0.85 · IoU >= 0.60 ·
مسارات أقصر من 25 وحدة <= 15%. وبيطبّق سقف الطول (2200 وحدة) وسقف المسارات (100)
عن طريق تبسيط المسارات وقص الأقصر. اللي مابيعديش بيرجع rejected بسبب واضح،
واللي بيعدي بيرجع SVG + سطر فهرس فيه kind="line" و animation="draw".
"""
import json, math, os, sys
import numpy as np
from PIL import Image
import resvg_py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stroke_convert import ink_mask, prune_spurs, trace_skeleton, to_svg, raster, plen
from skimage.morphology import skeletonize
from skimage.measure import approximate_polygon
from scipy import ndimage as ndi

CAP_LEN = 2200      # ضعف وسيط رسماتنا (1122) = سقف ٨ ثواني بنفس سرعة القلم
CAP_PATHS = 100
MIN_COVER = 0.85
MIN_IOU = 0.60
MAX_SPUR = 0.15


def _fit_cap(lines, tol=1.6):
    """يقلل المسارات والطول لحد ما يدخل السقف: تبسيط أشد، وبعدين قص الأقصر."""
    lines = list(lines)
    for t in (1.6, 2.4, 3.4, 5.0, 7.0, 10.0):
        simp = []
        for l in lines:
            a = approximate_polygon(l, tolerance=t)
            if len(a) >= 2 and plen(a) >= 12:
                simp.append(a)
        total = sum(plen(l) for l in simp)
        if total <= CAP_LEN and len(simp) <= CAP_PATHS:
            return simp, t
        lines = simp
    # قص الأقصر لحد ما الطول يدخل
    lines.sort(key=lambda l: -plen(l))
    keep, total = [], 0.0
    for l in lines:
        L = plen(l)
        if len(keep) >= CAP_PATHS or total + L > CAP_LEN:
            continue
        keep.append(l); total += L
    return keep, 99.0


def ingest(img_path, out_dir, asset_id, tol=1.6):
    os.makedirs(out_dir, exist_ok=True)
    img = Image.open(img_path).convert("RGB")
    mask = ink_mask(img, "line")
    sk = skeletonize(ndi.median_filter(mask.astype(np.uint8), size=3).astype(bool))
    sk = prune_spurs(sk)
    lines = trace_skeleton(sk)
    if not lines:
        return dict(id=asset_id, status="rejected", reason="no_skeleton")
    # قياس الجودة قبل السقف
    p0 = os.path.join(out_dir, asset_id + "-raw.svg")
    open(p0, "w").write(to_svg(lines, 7))
    r0 = raster(p0)
    rd = ndi.binary_dilation(r0, np.ones((3, 3)))
    cover = float(np.logical_and(rd, sk).sum()) / max(1, sk.sum())
    iou = float(np.logical_and(r0, mask).sum()) / max(1, np.logical_or(r0, mask).sum())
    lens = np.array([plen(l) for l in lines])
    spur = float((lens < 25).sum()) / len(lens)
    rec = dict(id=asset_id, raw_paths=len(lines), raw_len=int(lens.sum()),
               coverage=round(cover, 3), ink_iou=round(iou, 3), spur=round(spur, 3))
    if cover < MIN_COVER or iou < MIN_IOU or spur > MAX_SPUR:
        rec.update(status="rejected",
                   reason="not_clean_line_art (cover>=%.2f, iou>=%.2f, spur<=%.2f)"
                          % (MIN_COVER, MIN_IOU, MAX_SPUR))
        return rec
    fitted, t = _fit_cap(lines, tol)
    svg = os.path.join(out_dir, asset_id + ".svg")
    open(svg, "w").write(to_svg(fitted, 7))
    r1 = raster(svg)
    rd1 = ndi.binary_dilation(r1, np.ones((3, 3)))
    rec.update(status="accepted", svg=svg, tol=t, paths=len(fitted),
               length=int(sum(plen(l) for l in fitted)),
               coverage_after=round(float(np.logical_and(rd1, sk).sum()) / max(1, sk.sum()), 3),
               kind="line", animation="draw", stroke=7, fill="none",
               catalog=dict(id=asset_id, kind="line", animation="draw", stroke=7,
                            paths=len(fitted), length=int(sum(plen(l) for l in fitted))))
    return rec


if __name__ == "__main__":
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "/workspace/svgproj/out/ingested"
    rows = []
    for f in sorted(os.listdir(src)):
        if f.endswith(".img"):
            r = ingest(os.path.join(src, f), out, f[:-4])
            rows.append(r)
            print("%-42s %-9s %s" % (f[:-4][:42], r["status"], r.get("reason", "")
                                     + (" paths=%s len=%s" % (r.get("paths"), r.get("length")) if r["status"] == "accepted" else "")))
    acc = sum(1 for r in rows if r["status"] == "accepted")
    print("\nACCEPTED %d/%d" % (acc, len(rows)))
    json.dump(rows, open(os.path.join(out, "ingest-report.json"), "w"), ensure_ascii=False, indent=1)
