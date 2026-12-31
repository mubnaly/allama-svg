# -*- coding: utf-8 -*-
"""convert.py — صورة → SVG بالعقدين المعتمدين (line / traced).

بيجرّب `line` الأول (رسم خطي نضيف): الهيكل → مسارات خط، والبوابة:
تغطية ≥0.85 · IoU ≥0.60 · spur ≤15% · طول ≤2200 · مسارات ≤100.
لو ماعدّتش، بيروح `traced`: vtracer (p7 d20 s16 · max_colors=32):
≤400 مسار وPSNR ≥24.5 → illustration، أو ≤2000 مسار → background + مراجعة.
"""
import io, json, os

CAP_LEN, CAP_PATHS = 2200, 100
MIN_COVER, MIN_IOU, MAX_SPUR = 0.85, 0.60, 0.15
A_PATHS, A_PSNR = 400, 24.5
ENG_MAX = 2000


def _missing():
    need = ["numpy", "PIL", "vtracer", "resvg_py", "skimage", "scipy"]
    miss = []
    for m in need:
        try:
            __import__(m)
        except Exception:
            miss.append(m)
    return miss


def convert(data, workdir, job_id):
    miss = _missing()
    if miss:
        return {"ok": False, "error": "missing_deps", "missing": miss,
                "hint": "شغّل deploy/install.sh — بيعمل venv ويثبّت الحاجات دي"}
    import numpy as np
    from PIL import Image
    import vtracer, resvg_py
    from skimage.morphology import skeletonize
    from scipy import ndimage as ndi
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from strokepath import ink_mask, prune_spurs, trace_skeleton, to_svg, plen

    os.makedirs(workdir, exist_ok=True)
    src = os.path.join(workdir, job_id + "-src.png")
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((1024, 1024))
    img.save(src)
    small = img.resize((512, max(1, int(512 * img.size[1] / img.size[0]))), Image.LANCZOS)
    small.save(src.replace("-src.png", "-512.png"))

    W, H = small.size

    def _normalise(svg_path):
        """vtracer بيطلّع width/height من غير viewBox — نضيفه عشان يتحجّم صح."""
        t = open(svg_path, encoding="utf-8").read()
        if "viewBox" in t:
            return
        t = t.replace("<svg ", '<svg viewBox="0 0 %d %d" ' % (W, H), 1)
        open(svg_path, "w", encoding="utf-8").write(t)

    def render(svg_path, size=(W, H)):
        b = resvg_py.svg_to_bytes(svg_path=svg_path, width=size[0], height=size[1])
        im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
        bg = Image.new("RGB", size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        return bg

    # ---------- (1) line
    mask = ink_mask(small, "line")
    sk = skeletonize(ndi.median_filter(mask.astype(np.uint8), size=3).astype(bool))
    sk = prune_spurs(sk)
    lines = trace_skeleton(sk)
    line_note = None
    if lines:
        raw = os.path.join(workdir, job_id + "-raw.svg")
        open(raw, "w", encoding="utf-8").write(to_svg(lines, 7))
        r0 = np.asarray(render(raw, (512, 512)).convert("L")) < 200
        rd = ndi.binary_dilation(r0, np.ones((3, 3)))
        cover = float(np.logical_and(rd, sk).sum()) / max(1, sk.sum())
        iou = float(np.logical_and(r0, mask).sum()) / max(1, np.logical_or(r0, mask).sum())
        lens = np.array([plen(l) for l in lines])
        spur = float((lens < 25).sum()) / len(lens)
        if cover >= MIN_COVER and iou >= MIN_IOU and spur <= MAX_SPUR:
            keep, total = [], 0.0
            for l in sorted(lines, key=lambda x: -plen(x)):
                L = plen(l)
                if len(keep) >= CAP_PATHS or total + L > CAP_LEN:
                    continue
                keep.append(l); total += L
            svg = os.path.join(workdir, job_id + ".svg")
            open(svg, "w", encoding="utf-8").write(to_svg(keep, 7))
            render(svg, (512, 512)).save(os.path.join(workdir, job_id + ".png"))
            return {"ok": True, "mode": "line", "kind": "line", "animation": "draw",
                    "usage": "illustration", "paths": len(keep), "length": int(total),
                    "coverage": round(cover, 3), "ink_iou": round(iou, 3),
                    "note": "رسم خطي نضيف — بيتـرسم تدريجيًا"}
        line_note = "عدّى الشكل بس مش البوابة (تغطية %.2f · IoU %.2f · spur %.2f)" % (cover, iou, spur)

    # ---------- (2) traced
    src512 = src.replace("-src.png", "-512.png")
    best = None
    for cfg in (dict(color_precision=7, layer_difference=20, filter_speckle=16, max_colors=32),
                dict(color_precision=8, layer_difference=16, filter_speckle=8, max_colors=32),
                dict(color_precision=6, layer_difference=20, filter_speckle=16, max_colors=32)):
        svg = os.path.join(workdir, job_id + ".svg")
        vtracer.convert_file(src512, svg, vtracer.Config(**cfg))
        _normalise(svg)
        s = open(svg, encoding="utf-8").read()
        paths = s.count("<path")
        a = np.asarray(small, np.float32)
        b = np.asarray(render(svg, (W, H)), np.float32)
        mse = float(((a - b) ** 2).mean())
        q = round(10 * np.log10(255.0 ** 2 / mse), 2) if mse > 0 else None
        cand = dict(cfg=cfg, paths=paths, psnr=q, svg=svg)
        if best is None or (q or 0) > (best["psnr"] or 0):
            best = cand
        if paths <= A_PATHS and q and q >= A_PSNR:
            best = cand; break
    render(best["svg"]).save(os.path.join(workdir, job_id + ".png"))
    if best["paths"] <= A_PATHS and best["psnr"] and best["psnr"] >= A_PSNR:
        mode, kind, anim, usage = "traced", "traced", "fade", "illustration"
        note = "صورة — بتظهر بـfade (مش بتترسم)"
    elif best["paths"] <= ENG_MAX:
        mode, kind, anim, usage = "traced", "traced", "fade", "background"
        note = "تفاصيل كتير — تتحط خلفية، ومحتاجة مراجعة بصرية قبل المكتبة"
    else:
        return {"ok": False, "error": "over_contract",
                "paths": best["paths"], "psnr": best["psnr"],
                "note": "فوق سقف ٢٠٠٠ مسار — الصورة معقدة أكتر من إنها تتحول"}
    return {"ok": True, "mode": mode, "kind": kind, "animation": anim, "usage": usage,
            "paths": best["paths"], "psnr": best["psnr"], "note": note,
            "line_rejected": line_note}
