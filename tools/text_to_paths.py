#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""text_to_paths.py — يحوّل كل <text> في SVG لمسارات، فالنص مبيحتاجش خط متسطب.

الخطة: HarfBuzz (uharfbuzz) بيشكّل العربي صح (وصلات + اتجاه من اليمين)،
وfontTools بيرسم الجليفات كـ`<path d>`. النص الأصلي بيتشال ومكانه مسار واحد.

  python3 tools/text_to_paths.py file.svg -o out.svg
  python3 tools/text_to_paths.py --dir data/svg --check     # كام ملف فيه نص

الخط: **Noto Sans Arabic** (متسطب على النظام، بيشكّل العربي صح).
مش خط البراند — Tajawal عايش في شجرة teachercut. التبديل: `--font /path/font.ttf`.

التحقق: بيرندر قبل وبعد ويقارن الحبر — لو الرسم اتغيّر بيرفض.
"""
import argparse, io, os, re, sys
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import Image

FONT = "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
TEXT = re.compile(r"<text\b([^>]*)>(.*?)</text>", re.S)
ATTR = re.compile(r'(\w[\w-]*)="([^"]*)"')


def _num(attrs, k, d=0.0):
    v = attrs.get(k)
    if v is None:
        return d
    m = re.match(r"-?[\d.]+", str(v).strip())
    return float(m.group(0)) if m else d


def shape(text, font_path, size, x, y):
    """نص → مسار واحد بـSVG (y مقلوب لأن SVG تحت والخط فوق)."""
    blob = hb.Blob.from_file_path(font_path)
    face = hb.Face(blob)
    font = hb.Font(face)
    upem = face.upem
    font.scale = (upem, upem)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": True})
    tt = TTFont(font_path, fontNumber=0)
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    pen = SVGPathPen(gs)
    from fontTools.pens.transformPen import TransformPen
    s = size / upem
    cur = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        tpen = TransformPen(pen, (s, 0, 0, -s, x + (cur + pos.x_offset) * s, y - pos.y_offset * s))
        gs[name].draw(tpen)
        cur += pos.x_advance
    return pen.getCommands()


def convert(svg, font_path=FONT):
    out = svg
    n = 0
    for m in list(TEXT.finditer(svg)):
        attrs = dict(ATTR.findall(m.group(1)))
        text = re.sub(r"<[^>]+>", "", m.group(2)).strip()
        if not text:
            continue
        size = _num(attrs, "font-size", 16.0)
        x, y = _num(attrs, "x"), _num(attrs, "y")
        fill = attrs.get("fill", "#000000")
        d = shape(text, font_path, size, x, y)
        if not d:
            continue
        out = out.replace(m.group(0), '<path d="%s" fill="%s"/>' % (d, fill))
        n += 1
    return out, n


def ink(png_bytes, bg=(255, 255, 255)):
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    c = Image.new("RGB", im.size, bg)
    c.paste(im, mask=im.split()[3])
    a = np.asarray(c.convert("RGB")).astype(int)
    return np.abs(a - np.array(bg)).sum(2) > 40


def family_name(font_path):
    tt = TTFont(font_path, fontNumber=0)
    for rec in tt["name"].names:
        if rec.nameID == 1:
            try:
                return rec.toUnicode()
            except Exception:
                pass
    return None


def check(before, after, font_path):
    """المقارنة لازم تكون بنفس الخط: resvg بيرسم <text> بخطه الافتراضي
    لو مفيش font-family، فبنثبّت العيلة على النص قبل الرندر."""
    import resvg_py
    fam = family_name(font_path)
    if fam:
        before = re.sub(r"<text\b(?![^>]*font-family)", '<text font-family="%s"' % fam, before)
    try:
        b = ink(bytes(resvg_py.svg_to_bytes(svg_string=before, width=512, height=512)))
        a = ink(bytes(resvg_py.svg_to_bytes(svg_string=after, width=512, height=512)))
    except Exception as e:
        return None, "render_failed: %r" % (e,)
    return float((b & a).sum() / max(1, (b | a).sum())), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?")
    ap.add_argument("-o", "--out")
    ap.add_argument("--dir")
    ap.add_argument("--font", default=FONT)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--min-iou", type=float, default=0.80)
    a = ap.parse_args()
    if a.dir:
        tot = files = 0
        for f in sorted(os.listdir(a.dir)):
            if not f.endswith(".svg"):
                continue
            s = open(os.path.join(a.dir, f), encoding="utf-8").read()
            k = len(TEXT.findall(s))
            if k:
                files += 1; tot += k
                print("%-40s %d <text>" % (f, k))
        print("ملفات فيها نص %d · عناصر %d" % (files, tot))
        return 0
    s = open(a.src, encoding="utf-8").read()
    out, n = convert(s, a.font)
    if not n:
        print("مفيش <text> — مفيش تغيير"); return 0
    iou, err = check(s, out, a.font)
    if err:
        print("✗", err); return 1
    print("حوّلت %d نص · ink IoU قبل/بعد %.3f" % (n, iou))
    if iou < a.min_iou:
        print("✗ الرسم اتغيّر — مرفوض"); return 1
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out)
        print("→", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
