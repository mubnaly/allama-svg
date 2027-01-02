#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""colour_check.py — بوابة المسار الملوّن: تقبل ملف SVG راجع وتقيسه على الصورة.

المعيار اللي استخدمته في المعايرة (0.982–0.997) هو **اتفاق البكسل الملوّن**:
بنرندر الـSVG على نفس مقاس الصورة، وبنقارن كل بكسل مش أبيض.
  colour_iou = |ملوّن ∩ ملوّن| / |ملوّن ∪ ملوّن|   (تسامح فرق قناة ≤ 24)
وجنبه رقمين تانيين: PSNR (معيار الخدمة نفسه ≥24.5) وعدد المسارات (≤400).

  python3 tools/colour_check.py --image src.png --svg out.svg
"""
import argparse, io, os, sys
import numpy as np
from PIL import Image
import resvg_py

TOL = 24
# عتبة قبول **مؤقتة** لحد ما تبقى عندنا عيّنة أكبر. اتظبطت من قياس مش من رأي:
# ٥ أصول مقبولة بصريًا (تاج/خريطة/بوصلة/شخص/سيف) قاست 0.787–0.922، فالـ0.95
# اللي كانت هنا كانت تخمين ورفضت أصول سليمة. تترفع لما يبقى عندنا ٢٠+ عيّنة.
MIN_COLOUR_IOU = 0.75
WHITE = 245


def _load_img(path, size):
    im = Image.open(path).convert("RGB")
    return np.asarray(im.resize((size, size), Image.LANCZOS), np.float32)


def _load_svg(path, size):
    b = resvg_py.svg_to_bytes(svg_path=path, width=size, height=size)
    im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
    bg = Image.new("RGB", (size, size), (255, 255, 255))
    bg.paste(im, mask=im.split()[3])
    return np.asarray(bg, np.float32)


def check(image, svg, size=512):
    a = _load_img(image, size)
    b = _load_svg(svg, size)
    mse = float(((a - b) ** 2).mean())
    psnr = round(10 * np.log10(255.0 ** 2 / mse), 2) if mse > 0 else None
    nz = lambda x: x.min(2) < WHITE
    ma, mb = nz(a), nz(b)
    close = np.abs(a - b).max(2) <= TOL
    inter = (ma & mb & close).sum()
    union = (ma | mb).sum()
    colour_iou = float(inter) / max(1, union)
    paths = open(svg, encoding="utf-8").read().count("<path")
    return {"colour_iou": round(colour_iou, 4), "psnr": psnr, "paths": paths,
            "coloured_px_src": int(ma.sum()), "coloured_px_svg": int(mb.sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--svg", required=True)
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--min-iou", type=float, default=MIN_COLOUR_IOU)
    a = ap.parse_args()
    r = check(a.image, a.svg, a.size)
    print("colour_iou %.4f · psnr %s · paths %d · ملوّن %d→%d بكسل" % (
        r["colour_iou"], r["psnr"], r["paths"], r["coloured_px_src"], r["coloured_px_svg"]))
    ok = r["colour_iou"] >= a.min_iou and (r["psnr"] or 0) >= 24.5 and r["paths"] <= 400
    print("الحكم:", "✓ مقبول" if ok else "✗ مرفوض")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
