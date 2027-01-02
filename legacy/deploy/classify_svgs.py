#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""classify_svgs.py — يصنّف شجرة SVG: يعدّي بوابة `line` ولا لأ.

بوابة `line` (نفس عقد المكتبة):
  كل الأشكال ليها stroke · fill="none" · <= 12 مسار · <= 3 ألوان ·
  مفيش text/image/filter/gradient/transform · الـviewBox مربّع تقريبًا.

المخرج: عدّاد لكل سبب رفض + JSON بالملفات اللي عدّت (لو المطلوب بناء مكتبة منهم)
وCSV بكل ملف وأسبابه. بيشتغل على أي شجرة، stdlib بس.
"""
import argparse, csv, json, os, sys
import xml.etree.ElementTree as ET

SHAPES = ("path", "circle", "ellipse", "rect", "line", "polyline", "polygon")
FORBIDDEN = ("text", "tspan", "image", "filter", "linearGradient", "radialGradient",
             "mask", "use", "pattern", "foreignObject")


def local(t):
    return t.split("}", 1)[1] if "}" in t else t


def check(path):
    reasons = []
    try:
        root = ET.parse(path).getroot()
    except Exception:
        return ["malformed"], {}
    vb = root.get("viewBox")
    if vb:
        p = [float(x) for x in vb.replace(",", " ").split()]
        if len(p) == 4 and p[2] and p[3] and abs(p[2] / p[3] - 1) > 0.05:
            reasons.append("not_square")
    n_paths = 0
    colors = set()
    stroked = filled = 0
    filled_paths = filled_dots = 0
    for el in root.iter():
        t = local(el.tag)
        if t in FORBIDDEN:
            reasons.append("has_" + t)
        if t in SHAPES:
            n_paths += 1
            st = el.get("stroke") or ""
            fl = el.get("fill") or ""
            if st and st.lower() not in ("none", "transparent"):
                stroked += 1
                colors.add(st.lower())
            if fl and fl.lower() not in ("none", "transparent"):
                filled += 1
                colors.add(fl.lower())
                if t == "circle" and float(el.get("r") or 0) <= 16:
                    filled_dots += 1
                else:
                    filled_paths += 1
    if n_paths == 0:
        reasons.append("no_shapes")
    if n_paths > 12:
        reasons.append("paths_gt_12")
    if filled_paths and not stroked:
        reasons.append("filled_only")
    elif filled_paths:
        reasons.append("has_fill")
    if len(colors) > 3:
        reasons.append("colors_gt_3")
    return sorted(set(reasons)), {"paths": n_paths, "colors": len(colors),
                                  "stroked": stroked, "filled": filled,
                                  "dots": filled_dots}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", action="append", required=True)
    ap.add_argument("--json")
    ap.add_argument("--csv")
    a = ap.parse_args()
    files = []
    for r in a.root:
        for dp, _, fn in os.walk(r):
            for f in fn:
                if f.lower().endswith(".svg"):
                    files.append(os.path.join(dp, f))
    files.sort()
    counts = {}
    passed, rows = [], []
    for f in files:
        res = check(f)
        reasons, m = res if isinstance(res, tuple) else (res, {})
        rows.append(dict(path=f, ok=not reasons, reasons="|".join(reasons), **m))
        for r in reasons:
            counts[r] = counts.get(r, 0) + 1
        if not reasons:
            passed.append(f)
    out = dict(files=len(files), passed=len(passed), failed=len(files) - len(passed),
               pass_rate=round(len(passed) / max(1, len(files)), 4),
               reasons=dict(sorted(counts.items(), key=lambda kv: -kv[1])),
               passed_files=passed[:2000])
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else [])
            w.writeheader()
            for r in rows:
                w.writerow(r)
    if a.json:
        json.dump({"summary": out, "files": rows}, open(a.json, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
