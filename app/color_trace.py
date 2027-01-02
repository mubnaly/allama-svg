#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""⛔ كود ميت — مش مستورد في أي مكان ومش شغّال. متبنيش عليه.

الحالة (١ يناير): السطر ٤٢ بيستخدم `strokepath` **من غير `import strokepath`**،
فأي نداء بيرمي `NameError`. و`app/server.py` بيستورد gate/vs_schema/compose/themes/
plan/describe/convert بس — **`color_trace` مش منهم**، ومفيش ملف في الشجرة بيستورده.
الخدمة بترسم الصور الملوّنة بـ`vtracer` جوه `convert.py`، مش من هنا.

سبب الإبقاء مش الحذف: مش قادر أتأكد إن مفيش حاجة على السيرفر بتستورده، والحذف
مش سهل التراجع. **لو اتأكدت إن مفيش، امسحه.**

ولو رجعت تستخدمه: `out["paths"]` = **عدد منحنيات potrace** مش عدد عناصر `<path>`
(الملف فيه مسار واحد لكل طبقة لون). الرقمين مختلفين بطبيعتهم — 149 منحنى مقابل
47 طبقة مش باج.

"""
raster_to_color_svg — صورة → SVG **ملوّن** (طبقات، كل لون قناع لوحده).

الطريق: تكميم ألوان → قناع لكل لون → potrace على القناع → طبقة <path fill>.
الطبقات مرتّبة من الأكبر مساحة للأصغر، وكل طبقة fill-rule=evenodd عشان الفتحات.

  from color_trace import raster_to_color_svg
  r = raster_to_color_svg("/downloads/x.png", size=512, colors=16)
  r["svg"] · r["layers"] · r["paths"] · r["psnr"]
"""
import io

import numpy as np
import potrace
from PIL import Image


def _curve_d(c):
    p0 = c.start_point
    out = ["M%.2f %.2f" % (p0.x, p0.y)]
    for s in c.segments:
        e = s.end_point
        if s.is_corner:
            out.append("L%.2f %.2f" % (e.x, e.y))
        else:
            c1, c2 = s.c1, s.c2
            out.append("C%.2f %.2f %.2f %.2f %.2f %.2f"
                       % (c1.x, c1.y, c2.x, c2.y, e.x, e.y))
    out.append("Z")
    return " ".join(out)


def _hex(rgb):
    return "#%02X%02X%02X" % tuple(int(v) for v in rgb[:3])


def raster_to_color_svg(image, *, size=512, colors=16, turdsize=2, alphamax=1.0,
                        opticurve=True, min_area=0.0004):
    """بيرجع dict: ok/svg/layers/paths/colors_used/bytes/psnr/palette."""
    img = Image.open(image) if isinstance(image, str) else Image.open(io.BytesIO(image))
    img = strokepath.flatten_on_white(img) if hasattr(strokepath, "flatten_on_white") else img.convert("RGB")
    w0, h0 = img.size
    sc = size / max(w0, h0)
    nw, nh = max(1, round(w0 * sc)), max(1, round(h0 * sc))
    img = img.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGB", (size, size), (255, 255, 255))
    canvas.paste(img, ((size - nw) // 2, (size - nh) // 2))

    q = canvas.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE)
    pal = q.getpalette()
    arr = np.array(q)

    layers = []
    total = size * size
    for idx in np.unique(arr):
        mask = arr == idx
        area = int(mask.sum())
        if area < total * min_area:
            continue
        rgb = pal[idx * 3: idx * 3 + 3]
        p = potrace.Bitmap(~mask).trace(turdsize=turdsize, alphamax=alphamax,
                                        opticurve=opticurve)
        if len(p) == 0:
            continue
        ds = [_curve_d(c) for c in p]
        layers.append({"rgb": _hex(rgb), "area": area, "curves": len(ds), "d": ds})
    layers.sort(key=lambda l: -l["area"])

    body = []
    for l in layers:
        d = " ".join(l["d"])
        body.append('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (d, l["rgb"]))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
           'width="%d" height="%d">%s</svg>' % (size, size, size, size, "".join(body)))

    # PSNR بين الأصل والـSVG المرندر
    import resvg_py
    open("/tmp/_ct.svg", "w", encoding="utf-8").write(svg)
    b = resvg_py.svg_to_bytes(svg_path="/tmp/_ct.svg", width=size, height=size)
    ren = Image.open(io.BytesIO(bytes(b))).convert("RGB")
    a = np.asarray(canvas, np.float64)
    r = np.asarray(ren, np.float64)
    mse = float(((a - r) ** 2).mean())
    psnr = 99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)
    return {"ok": True, "svg": svg, "layers": len(layers),
            "paths": sum(l["curves"] for l in layers),
            "colors_used": len(layers), "bytes": len(svg.encode()),
            "psnr": round(psnr, 2),
            "palette": [l["rgb"] for l in layers]}
