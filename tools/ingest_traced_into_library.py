#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يدخّل أصول traced-pilot (٢٩) في مكتبة الـSVG: data/svg + data/index.json.

المانيفست هو المصدر: kind/animation/usage/license/source_url جواه.
الأرقام (مسارات/بايت/bbox) بتتحسب من الملف نفسه، مش من المانيفست.
"""
import json, os, re, shutil, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import compose, gate
try:
    from arabic_name import arabic_for
except Exception:
    def arabic_for(x):
        return None

MAN = os.path.join(ROOT, "tools", "manifest-traced-pilot.fixed.jsonl")
SVG_DIR = os.path.join(ROOT, "data", "svg")
IDX = os.path.join(ROOT, "data", "index.json")
SRC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/tp"


def main():
    lines = [json.loads(l) for l in open(MAN, encoding="utf-8")]
    files = {os.path.basename(p): p for p in glob.glob(os.path.join(SRC, "**", "*.svg"), recursive=True)}
    idx = json.load(open(IDX, encoding="utf-8"))
    have = {a["id"]: a for a in idx["assets"]}
    added, skipped, bad = [], [], []
    for m in lines:
        base = os.path.basename(m["path"])
        src = files.get(base)
        if not src:
            bad.append((m["id"], "ملف مش موجود"))
            continue
        dst = os.path.join(SVG_DIR, m["id"] + ".svg")
        shutil.copyfile(src, dst)
        txt = open(dst, encoding="utf-8").read()
        g = gate.check(txt, m.get("kind", "traced"))
        if not g["ok"]:
            bad.append((m["id"], [p["name"] for p in g["points"] if not p["pass"]]))
        ent = {
            "id": m["id"], "concept": m["id"].replace("trc_", ""),
            "kind": m.get("kind", "traced"), "animation": m.get("animation", "fade"),
            "usage": m.get("usage", "background"),
            "name_ar": arabic_for(m.get("name_en")) or m.get("name_ar") or m["id"],
            "name_en": m.get("name_en") or m["id"],
            "group": "traced",
            "tags_ar": m.get("tags_ar", []), "tags_en": m.get("tags_en", []),
            "license": m.get("license"), "source_url": m.get("source_url"),
            "paths": len(re.findall(r"<path", txt)), "bytes": len(txt.encode()),
            "colors": (m.get("meta") or {}).get("colors"),
            "bbox": [round(v, 1) for v in compose.part_bbox(txt)],
            "anchor_point": [256.0, 512.0], "real_size_cm": None,
            "note": "traced-pilot — مش رسم بإيد",
        }
        if m["id"] in have:
            skipped.append(m["id"])
        else:
            added.append(m["id"])
        have[m["id"]] = ent
    idx["assets"] = [have[k] for k in sorted(have)]
    json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("اتضاف %d · كان موجود %d · مشاكل %d" % (len(added), len(skipped), len(bad)))
    if bad:
        print(bad[:5])


if __name__ == "__main__":
    main()
