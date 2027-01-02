#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يعيد ترسيم الـ٢٩ المترسّمين بـvtracer ويقارن، ويستبدل اللي أحسن بس.

القاعدة (بالأرقام، مش بالعين):
  - الصورة الأصلية من assets.allama.online/asset/<pho_id> (مصدر المانيفست).
  - بنجرّب layer_difference 16 و32 (الصور فوتوغرافية = تدرّجات).
  - المقياس: PSNR بين الرندر والأصل، على نفس المقاس.
  - الاستبدال لو الجديد أعلى بـ0.5 dB أو أكتر، وبعدد مسارات ≤2000.
  - بين 16 و32: الأعلى PSNR، ولو الفرق ≤0.3 dB نختار 32 (مسارات أقل).
"""
import json, os, re, sys, time, math, subprocess, io
from PIL import Image, ImageChops
import vtracer, resvg_py

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import compose, gate

MAN = os.path.join(ROOT, "tools", "manifest-traced-pilot.fixed.jsonl")
SVG_DIR = os.path.join(ROOT, "data", "svg")
IDX = os.path.join(ROOT, "data", "index.json")
TMP = "/tmp/pho29"
BASE = "https://assets.allama.online/asset/"
BASE_CFG = dict(mode="spline", hierarchical="stacked", clustering="color-cluster",
                filter_speckle=6, color_precision=6, corner_threshold=60,
                length_threshold=4.0, splice_threshold=45, path_precision=2, optimize=1)


def cfg(ld):
    c = vtracer.Config()
    for k, v in BASE_CFG.items():
        setattr(c, k, v)
    c.layer_difference = ld
    return c


def psnr(a, b):
    d = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    mse = sum((r * r + g * g + bb * bb) / 3.0 for r, g, bb in d.getdata()) / (d.size[0] * d.size[1])
    return 10 * math.log10(255 * 255 / mse) if mse > 0 else 99.0


def render(path, W, H):
    im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_path=path, width=W, height=H)))).convert("RGBA")
    b = Image.new("RGB", (W, H), (255, 255, 255))
    b.paste(im, mask=im.split()[3])
    return b


def main(apply=False):
    os.makedirs(TMP, exist_ok=True)
    idx = json.load(open(IDX, encoding="utf-8"))
    have = {a["id"]: a for a in idx["assets"]}
    rows = []
    for m in (json.loads(l) for l in open(MAN, encoding="utf-8")):
        pid = (m.get("meta") or {}).get("source_asset")
        ph = os.path.join(TMP, pid + ".png")
        if not os.path.exists(ph):
            r = subprocess.run(["curl", "-s", "-m", "30", "-o", ph, "-w", "%{http_code}", BASE + pid],
                               capture_output=True, text=True)
            if r.stdout.strip() != "200":
                rows.append({"id": m["id"], "err": "تحميل " + r.stdout})
                continue
        im = Image.open(ph).convert("RGB")
        w, h = im.size
        s = 512.0 / max(w, h)
        W, H = max(1, int(w * s)), max(1, int(h * s))
        pre = os.path.join(TMP, pid + "_512.png")
        sm = im.resize((W, H), Image.LANCZOS)
        sm.save(pre)
        old = os.path.join(SVG_DIR, m["id"] + ".svg")
        rec = {"id": m["id"], "W": W, "H": H, "old_psnr": round(psnr(render(old, W, H), sm), 1),
               "old_paths": len(re.findall(r"<path", open(old, encoding="utf-8").read()))}
        best = None
        for ld in (16, 32):
            out = os.path.join(TMP, "%s_ld%d.svg" % (m["id"], ld))
            t0 = time.time()
            vtracer.convert_file(pre, out, cfg(ld))
            dt = time.time() - t0
            txt = open(out, encoding="utf-8").read()
            txt = re.sub(r'width="\d+" height="\d+"',
                         'width="%d" height="%d" viewBox="0 0 %d %d"' % (W, H, W, H), txt, count=1)
            open(out, "w", encoding="utf-8").write(txt)
            p = round(psnr(render(out, W, H), sm), 1)
            rec["ld%d" % ld] = {"psnr": p, "paths": len(re.findall(r"<path", txt)),
                                "bytes": len(txt.encode()), "sec": round(dt, 2), "file": out}
        c16, c32 = rec["ld16"], rec["ld32"]
        pick = c16 if c16["psnr"] > c32["psnr"] + 0.3 else c32
        rec["pick_ld"] = 16 if pick is c16 else 32
        rec["pick_psnr"], rec["pick_paths"] = pick["psnr"], pick["paths"]
        rec["better"] = pick["psnr"] >= rec["old_psnr"] + 0.5 and pick["paths"] <= 2000
        rows.append(rec)
        print("%-28s قديم %.1f/%d · 16 %.1f/%d · 32 %.1f/%d → %s" % (
            m["id"], rec["old_psnr"], rec["old_paths"], c16["psnr"], c16["paths"],
            c32["psnr"], c32["paths"], "استبدال" if rec["better"] else "نسيبه"))
        if apply and rec["better"]:
            pick_file = os.path.join(TMP, "%s_ld%d.svg" % (m["id"], rec["pick_ld"]))
            txt = open(pick_file, encoding="utf-8").read()
            open(old, "w", encoding="utf-8").write(txt)
            a = have[m["id"]]
            a.update({"kind": "color", "paths": pick["paths"], "bytes": len(txt.encode()),
                      "colors": len(set(re.findall(r'fill="(#[0-9A-Fa-f]{3,6})"', txt))),
                      "bbox": [round(v, 1) for v in compose.part_bbox(txt)],
                      "note": "لون كامل — إعادة ترسيم vtracer بدل posterized (أعلى PSNR)",
                      "meta": dict(a.get("meta") or {}, trace=dict(
                          BASE_CFG, layer_difference=rec["pick_ld"], tool="vtracer", version="1.1.0",
                          seconds=pick["sec"], source_asset=pid, traced_at_size=max(W, H),
                          psnr=rec["pick_psnr"], replaced_psnr=rec["old_psnr"]))})
    json.dump(rows, open("/tmp/cmp29.json", "w"), ensure_ascii=False, indent=1)
    if apply:
        idx["assets"] = [have[k] for k in sorted(have)]
        json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = [r for r in rows if "pick_psnr" in r]
    print("استبدال %d من %d · متوسط PSNR قديم %.1f · جديد %.1f" % (
        sum(1 for r in ok if r["better"]), len(ok),
        sum(r["old_psnr"] for r in ok) / len(ok), sum(r["pick_psnr"] for r in ok) / len(ok)))


if __name__ == "__main__":
    main(apply="--apply" in sys.argv)
