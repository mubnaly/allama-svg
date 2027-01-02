#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صورة مولّدة → SVG ملوّن (vtracer) → بوابة → المكتبة، بأرقامها.

الاستعمال:
  python3 tools/ingest_image.py --id clr_hand --image /downloads/gen-hand-v1.png \
      --ar "إيد بتشاور" --en "pointing hand" --tags-ar "إيد,كف,سيبابة" --tags-en "hand,pointing"
"""
import argparse, json, os, re, sys, time
from PIL import Image
import vtracer, resvg_py

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import compose, gate

SVG_DIR = os.path.join(ROOT, "data", "svg")
IDX = os.path.join(ROOT, "data", "index.json")
SIZE = 1024
CFG = {"mode": "spline", "hierarchical": "stacked", "clustering": "color-cluster",
       "filter_speckle": 6, "color_precision": 6, "layer_difference": 16,
       "corner_threshold": 60, "length_threshold": 4.0, "splice_threshold": 45,
       "path_precision": 2, "optimize": 1}


def trace(src, out, size=SIZE):
    pre = "/tmp/src_%s_%d.png" % (os.path.basename(src).rsplit(".", 1)[0], size)
    im = Image.open(src)
    if im.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[-1])
        im = bg
    im.convert("RGB").resize((size, size), Image.LANCZOS).save(pre)
    c = vtracer.Config()
    for k, v in CFG.items():
        setattr(c, k, v)
    t0 = time.time()
    vtracer.convert_file(pre, out, c)
    dt = time.time() - t0
    txt = open(out, encoding="utf-8").read()
    txt = re.sub(r'width="\d+" height="\d+"',
                 'width="%d" height="%d" viewBox="0 0 %d %d"' % (size, size, size, size), txt, count=1)
    open(out, "w", encoding="utf-8").write(txt)
    return txt, dt, pre


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--image", required=True)
    ap.add_argument("--ar", required=True)
    ap.add_argument("--en", required=True)
    ap.add_argument("--tags-ar", default="")
    ap.add_argument("--tags-en", default="")
    ap.add_argument("--size", type=int, default=SIZE)
    a = ap.parse_args()

    out = os.path.join(SVG_DIR, a.id + ".svg")
    txt, dt, pre = trace(a.image, out, a.size)
    g = gate.check(txt, "color")
    idx = json.load(open(IDX, encoding="utf-8"))
    have = {x["id"]: x for x in idx["assets"]}
    ent = {"id": a.id, "concept": a.id.replace("clr_", ""), "kind": "color",
           "animation": "fade", "usage": "background", "group": "color",
           "name_ar": a.ar, "name_en": a.en,
           "tags_ar": [x for x in a.tags_ar.split(",") if x] + ["صورة", "لون"],
           "tags_en": [x for x in a.tags_en.split(",") if x] + ["color", "generated"],
           "license": "generated-own", "source_url": None,
           "paths": len(re.findall(r"<path", txt)), "bytes": len(txt.encode()),
           "colors": len(set(re.findall(r'fill="(#[0-9A-Fa-f]{3,6})"', txt))),
           "bbox": [round(v, 1) for v in compose.part_bbox(txt)],
           "anchor_point": [256.0, 512.0], "real_size_cm": None,
           "note": "لون كامل — ترسيم صورة مولّدة بـvtracer، مش رسم بإيد",
           "meta": {"trace": dict(CFG, tool="vtracer", version="1.1.0", seconds=round(dt, 2),
                                  source_image=os.path.basename(a.image),
                                  source_size="%dx%d" % Image.open(a.image).size,
                                  traced_at_size=a.size)}}
    have[a.id] = ent
    idx["assets"] = [have[k] for k in sorted(have)]
    json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%-14s %s · %.2fث · %d مسار · %d بايت · %d لون · بوابة %s" % (
        a.id, "اتضاف" if g["ok"] else "رسب", dt, ent["paths"], ent["bytes"], ent["colors"],
        "٧/٧" if g["ok"] else [p["name"] for p in g["points"] if not p["pass"]]))


if __name__ == "__main__":
    main()
