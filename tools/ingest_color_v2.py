#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يحوّل الصور المولّدة المعتمدة لـSVG ملوّن بـvtracer ويدخّلها المكتبة.

الإعدادات بتتحفظ في meta.trace مع كل أصل (المصدر: تعليمات محمد/الماين).
القياس من الملف نفسه: مسارات/بايت/ألوان/زمن التحويل.
"""
import json, os, re, sys, time
from PIL import Image
import vtracer, resvg_py

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import compose, gate

SVG_DIR = os.path.join(ROOT, "data", "svg")
IDX = os.path.join(ROOT, "data", "index.json")
SIZE = 1024

TRACE_CFG = {
    "tool": "vtracer", "version": "1.1.0",
    "mode": "spline", "hierarchical": "stacked", "clustering": "color-cluster",
    "filter_speckle": 6, "color_precision": 6, "layer_difference": 16,
    "corner_threshold": 60, "length_threshold": 4.0, "splice_threshold": 45,
    "path_precision": 2, "optimize": 1,
}

ASSETS = [
    {"id": "clr_student", "concept": "student", "src": "/downloads/gen-student-v2-f9c0c71b.png",
     "name_ar": "طالب", "name_en": "student in uniform with backpack",
     "tags_ar": ["طالب", "تلميذ", "حقيبة", "زي مدرسي", "صورة", "لون"],
     "tags_en": ["student", "pupil", "backpack", "uniform", "color", "generated"]},
    {"id": "clr_teacher-board", "concept": "teacher-board", "src": "/downloads/gen-teacher-board-v2-ff627c0b.png",
     "name_ar": "مدرّس عند السبورة", "name_en": "teacher standing at the blackboard",
     "tags_ar": ["مدرس", "سبورة", "فصل", "صورة", "لون"],
     "tags_en": ["teacher", "blackboard", "classroom", "color", "generated"]},
]


def cfg_obj(c):
    o = vtracer.Config()
    for k, v in c.items():
        if k in ("tool", "version"):
            continue
        setattr(o, k, v)
    return o


def main():
    idx = json.load(open(IDX, encoding="utf-8"))
    have = {a["id"]: a for a in idx["assets"]}
    for a in ASSETS:
        pre = "/tmp/src_%s_%d.png" % (a["id"], SIZE)
        Image.open(a["src"]).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS).save(pre)
        out = "/tmp/%s.svg" % a["id"]
        t0 = time.time()
        vtracer.convert_file(pre, out, cfg_obj(TRACE_CFG))
        dt = time.time() - t0
        txt = open(out, encoding="utf-8").read()
        txt = re.sub(r'width="\d+" height="\d+"',
                     'width="%d" height="%d" viewBox="0 0 %d %d"' % (SIZE, SIZE, SIZE, SIZE), txt, count=1)
        open(os.path.join(SVG_DIR, a["id"] + ".svg"), "w", encoding="utf-8").write(txt)
        txt = open(os.path.join(SVG_DIR, a["id"] + ".svg"), encoding="utf-8").read()
        g = gate.check(txt, "color")
        ent = dict(a)
        ent.pop("src")
        ent.update({
            "kind": "color", "animation": "fade", "usage": "background", "group": "color",
            "license": "generated-own", "source_url": None,
            "paths": len(re.findall(r"<path", txt)), "bytes": len(txt.encode()),
            "colors": len(set(re.findall(r'fill="(#[0-9A-Fa-f]{3,6})"', txt))),
            "bbox": [round(v, 1) for v in compose.part_bbox(txt)],
            "anchor_point": [256.0, 512.0], "real_size_cm": None,
            "note": "لون كامل — ترسيم صورة مولّدة بـvtracer، مش رسم بإيد",
            "meta": {"trace": dict(TRACE_CFG, seconds=round(dt, 2),
                                   source_image=os.path.basename(a["src"]),
                                   source_size="%dx%d" % Image.open(a["src"]).size,
                                   traced_at_size=SIZE, approved_by="محمد عبر الماين 2026-12-31")},
        })
        have[a["id"]] = ent
        print("%-16s %s · %.2fث · %d مسار · %d بايت · %d لون · gate=%s" % (
            a["id"], "اتضاف", dt, ent["paths"], ent["bytes"], ent["colors"],
            "ok" if g["ok"] else [p["name"] for p in g["points"] if not p["pass"]]))
    idx["assets"] = [have[k] for k in sorted(have)]
    json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
