#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""review_sheet.py — contact sheet للمراجعة البصرية الإجبارية للـtraced.

كل صف: الصورة الأصلية | الناتج المتجه | اسم الأصل وعدد مساراته.
المدخل: مجلد فيه <id>-src.png و<id>.svg (اللي traced_ingest بيكتبهم).
"""
import io, os, sys
from PIL import Image, ImageDraw
import resvg_py

def main(d, out, cols=4, tile=220):
    ids = sorted({f[:-4] for f in os.listdir(d) if f.endswith(".svg")})
    rows = (len(ids) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile * 2, rows * (tile + 18)), "white")
    dr = ImageDraw.Draw(sheet)
    for i, aid in enumerate(ids):
        src = os.path.join(d, aid + "-src.png")
        if not os.path.exists(src):
            continue
        s = Image.open(src).convert("RGB").resize((tile, tile))
        b = resvg_py.svg_to_bytes(svg_path=os.path.join(d, aid + ".svg"), width=tile, height=tile)
        r = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
        bg = Image.new("RGB", (tile, tile), "white")
        bg.paste(r, mask=r.split()[3])
        x = (i % cols) * tile * 2
        y = (i // cols) * (tile + 18)
        sheet.paste(s, (x, y)); sheet.paste(bg, (x + tile, y))
        dr.text((x + 4, y + tile + 2), "%s  (original | traced)" % aid, fill=(80, 80, 80))
    sheet.save(out)
    print(out, sheet.size, len(ids), "assets")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "/downloads/traced-review.png")
