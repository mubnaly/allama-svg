#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني كل الرسومات، يتحقق من العقد، ويعمل تقرير أرقام + صور PNG."""
import json, os, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contract import CONTRACT, FORBIDDEN
from prim import Canvas
from catalog import CATALOG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "svg")
PNG = os.path.join(ROOT, "out", "png")


def check(path):
    """يتحقق من العقد على الملف المكتوب. بيرجع (مشاكل، مقاسات)."""
    issues = []
    tree = ET.parse(path)
    root = tree.getroot()
    if root.get("viewBox") != "0 0 512 512":
        issues.append("viewBox")
    tags = [e.tag.split("}")[-1] for e in root.iter()]
    for t in FORBIDDEN:
        if t in tags:
            issues.append("forbidden:" + t)
    paths = [e for e in root.iter() if e.tag.split("}")[-1] == "path"]
    circles = [e for e in root.iter() if e.tag.split("}")[-1] == "circle"]
    n_paths = len(paths) + len(circles)
    if n_paths > CONTRACT["max_paths"]:
        issues.append("paths=%d" % n_paths)
    widths = set()
    colors = set()
    for e in paths:
        widths.add(e.get("stroke-width"))
        colors.add(e.get("stroke"))
        if e.get("fill") != "none":
            issues.append("fill")
        if e.get("stroke-linecap") != CONTRACT["cap"]:
            issues.append("cap")
        if e.get("stroke-linejoin") != CONTRACT["join"]:
            issues.append("join")
    for e in circles:
        colors.add(e.get("fill"))
    if widths - {str(CONTRACT["stroke"])}:
        issues.append("stroke=%s" % ",".join(sorted(widths)))
    if len(colors) > CONTRACT["max_colors"]:
        issues.append("colors=%d" % len(colors))
    # bbox من إحداثيات المسارات
    xs, ys = [], []
    import re
    for e in paths:
        d = e.get("d") or ""
        nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", d)]
        xs += nums[0::2]; ys += nums[1::2]
    for e in circles:
        cx, cy, r = float(e.get("cx")), float(e.get("cy")), float(e.get("r"))
        xs += [cx - r, cx + r]; ys += [cy - r, cy + r]
    bbox = (round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)) if xs else None
    if bbox and (bbox[0] < 24 or bbox[1] < 24 or bbox[2] > 488 or bbox[3] > 488):
        issues.append("bbox=%s" % (bbox,))
    return issues, {"paths": n_paths, "colors": len(colors), "bbox": bbox,
                    "widths": sorted(widths)}


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PNG, exist_ok=True)
    rows, bad = [], 0
    for i, (aid, ar, en, group, tags, fn) in enumerate(CATALOG):
        c = Canvas(seed=i + 1)
        fn(c)
        svg = c.svg()
        p = os.path.join(OUT, aid + ".svg")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(svg)
        issues, m = check(p)
        if issues:
            bad += 1
        rows.append({"id": aid, "name_ar": ar, "name_en": en, "group": group,
                     "tags_ar": tags, "kind": "line", "animation": "draw",
                     "bytes": os.path.getsize(p),
                     "paths": m["paths"], "colors": m["colors"], "bbox": m["bbox"],
                     "issues": issues})
    with open(os.path.join(ROOT, "out", "index.json"), "w", encoding="utf-8") as fh:
        json.dump({"contract": CONTRACT, "count": len(rows),
                   "by_kind": {"line": sum(1 for r in rows if r["kind"] == "line"),
                               "traced": sum(1 for r in rows if r["kind"] == "traced")},
                   "by_group": {g: sum(1 for r in rows if r["group"] == g)
                                for g in sorted({r["group"] for r in rows})},
                   "assets": rows}, fh, ensure_ascii=False, indent=1)
    print("%d drawings, %d with contract issues" % (len(rows), bad))
    for r in rows:
        if r["issues"]:
            print("  !", r["id"], r["issues"])
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
