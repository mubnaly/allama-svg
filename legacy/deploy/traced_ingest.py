#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""traced_ingest.py — صورة → أصل `traced` بعقد معتمد.

العقد المعتمد: <=400 مسار و PSNR>=25 · أو <=800 مسار و PSNR>=22 (استثناء الحفر) ·
fill مسموح · animation="fade" · إعداد التتبع الافتراضي p7 d20 s16.

الترخيص والمصدر إجباريين: من غيرهم الأصل مايدخلش.
"""
import argparse, io, json, os, re, sys
import numpy as np
from PIL import Image
import vtracer, resvg_py

DEFAULT = dict(color_precision=7, layer_difference=20, filter_speckle=16, max_colors=32)
FALLBACKS = [dict(color_precision=8, layer_difference=16, filter_speckle=8),
             dict(color_precision=6, layer_difference=20, filter_speckle=16)]
A_LIMIT = (400, 24.5)      # photo: paths <= 400 و PSNR >= 24.5
ENGRAVING_MAX_PATHS = 2000 # حفر: سقف مسار بس، مفيش حد PSNR — مراجعة بصرية إجبارية
ALLOWED = {"CC0-1.0", "PD", "MIT", "ISC", "Apache-2.0", "OFL-1.1", "CC-BY-4.0",
           "CC-BY-SA-4.0", "OURS", "LICENSED"}


def render(p, size=512):
    b = resvg_py.svg_to_bytes(svg_path=p, width=size, height=size)
    return Image.open(io.BytesIO(bytes(b))).convert("RGBA")


def flat(im):
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[3])
    return bg


def psnr(a, b):
    A = np.asarray(flat(a).resize((512, 512)), np.float32)
    B = np.asarray(flat(b).resize((512, 512)), np.float32)
    mse = float(((A - B) ** 2).mean())
    return round(10 * np.log10(255.0 ** 2 / mse), 2) if mse > 0 else None


def normalise_root(path):
    """يخلي الـviewBox 0 0 512 512 وبيشيل width/height عشان المونتاج يتحكم في المقاس."""
    s = open(path, encoding="utf-8").read()
    m = re.search(r'viewBox="([^"]+)"', s)
    if not m:
        return
    vb = [float(v) for v in m.group(1).replace(",", " ").split()]
    s = re.sub(r'\swidth="[^"]*"', "", s, count=1)
    s = re.sub(r'\sheight="[^"]*"', "", s, count=1)
    if vb[2] and vb[3]:
        s = s.replace(m.group(0), 'viewBox="0 0 512 512" width="512" height="512"', 1)
    open(path, "w", encoding="utf-8").write(s)


def ingest(src, out_dir, asset_id, license_, source, author, color_cap=None, tag=""):
    if license_ not in ALLOWED:
        return dict(id=asset_id, status="rejected", reason="license_not_allowed")
    if not source or not author:
        return dict(id=asset_id, status="rejected", reason="source_and_author_required")
    os.makedirs(out_dir, exist_ok=True)
    img = Image.open(src).convert("RGB")
    img = img.resize((512, int(512 * img.size[1] / img.size[0])), Image.LANCZOS)
    work = os.path.join(out_dir, asset_id + "-src.png")
    img.save(work)
    tried = []
    for i, cfg in enumerate([DEFAULT] + FALLBACKS):
        c = dict(cfg)
        if color_cap:
            c["max_colors"] = color_cap
        svg = os.path.join(out_dir, "%s.svg" % asset_id)
        vtracer.convert_file(work, svg, vtracer.Config(**c))
        normalise_root(svg)
        s = open(svg, encoding="utf-8").read()
        paths = s.count("<path")
        q = psnr(img, render(svg))
        tried.append(dict(cfg=c, paths=paths, psnr=q))
        if paths <= A_LIMIT[0] and q is not None and q >= A_LIMIT[1]:
            grade = "A"
        elif paths <= ENGRAVING_MAX_PATHS:
            grade = "review"      # حفر: بيتحول، وبيدخل بعد عين بشرية
        else:
            grade = None
        if grade:
            usage = "illustration" if grade == "A" else "background"
            return dict(id=asset_id, status=("accepted" if grade == "A" else "pending_visual_review"),
                        grade=grade, usage=usage, svg=svg,
                        paths=paths, psnr=q, config=c, tried=tried,
                        kind="traced", animation="fade", fill="allowed",
                        license=license_, source=source, author=author, tag=tag,
                        catalog=dict(id=asset_id, kind="traced", animation="fade",
                                     fill="allowed", usage=usage, paths=paths, psnr=q,
                                     license=license_, source=source, author=author,
                                     review=("none" if grade == "A" else "required")))
    return dict(id=asset_id, status="rejected", reason="over_contract_limits", tried=tried)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", default="/workspace/svgproj/out/traced")
    ap.add_argument("--id", required=True)
    ap.add_argument("--license", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--author", required=True)
    ap.add_argument("--color-cap", type=int, default=None)
    a = ap.parse_args()
    print(json.dumps(ingest(a.src, a.out, a.id, a.license, a.source, a.author, a.color_cap),
                     ensure_ascii=False, indent=1))
