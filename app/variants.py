# -*- coding: utf-8 -*-
"""variants.py — نسخ من نفس الهندسة: أصل · خط بس · إعادة تلوين لكل لون جسم.

قاعدة اختيار المنطقة (قرار، مش تخمين) — بتتقاس على **الصورة الأصلية**،
مش على ألوان الترسيم، لأن الترسيم بيقسّم اللون الواحد لعشرات الظلال
فالمنطقة الحقيقية بتتوزّع ومحدش بيعدّي الحد:

  ١) هستوجرام الصورة الأصلية، وندوّر على أكبرها بعد استبعاد:
     - الخلفية والحبر: إضاءة < ٦٠ أو > ٢٣٥
     - الباهت/الورقي: تشبّع < ٠٫١٨ أو كروما (max-min)/255 < ٠٫٢٠
       (ده اللي بيستبعد وش النجمة الكريمي chroma ٠٫١٢ ويخلّي جسمها النحاسي ٠٫٤٧)
  ٢) ند fusion الظلال المتقاربة (فرق قنوات ≤ ٤٨) وناخد أكبر عيلة.
  ٣) لو مساحتها < ٥٪ من الكادر → مفيش جسم لون كبير → مفيش نسخ ملوّنة.
  ٤) عيلة الترسيم = كل ألوان الـpalette اللي hue ±١٢ و lum ±٧٠ من لون المصدر
     (ده اللي بيلمّ ظلال الورق المخطّط كلها: ١٥٦ و٢٠٠ فرقهم ٤٤،
      وبيسيب وش النجمة برّه: فرقه ١١٦).

الهندسة ما بتتغيّرش: بنبدّل fill بس، وبنقارن كل d بالحرف قبل وبعد.
"""
import re
import numpy as np
from PIL import Image
from recolor import palette, recolor, _dist

COLOURS = [("black", "#000000"), ("navy", "#1f3a5f"), ("maroon", "#6e1f2a"),
           ("green", "#2e5e3a"), ("grey", "#7a7a7a"), ("white", "#ffffff"),
           ("beige", "#d8c3a0"), ("brown", "#5a3a22")]

# ألوان البشرة في أصول المكتبة المرسومة (clr_hand · clr_student · clr_labcoat).
# الجسم اللي لونه واحد من دول مش «قماش» — إعادة تلوينه بتطلّع إيد سودة.
SKIN_TONES = ("#eeaf7b", "#f9c9a9", "#f9ba8a", "#e8a070", "#dabf9a")
SKIN_TOL = 24            # فرق قنوات

MIN_BODY = 0.05          # أقل مساحة تعتبر «جسم لون كبير» (السيف ٠٫٦٢٪ → مفيش نسخ)
SAT_MIN = 0.18
CHROMA_MIN = 0.16        # نص المسافة المقاسة: وش النجمة ٠٫١٢٥ ↔ جسم التمثال الأزرق
                         # ٠٫١٩٦ على الرندر (٠٫٢٢ على الصورة الأصلية). ٠٫٢٠ كان
                         # على حد الجسم بالظبط ووقع مع التمثال لما اتقاس على الرندر.
LUM_MIN, LUM_MAX = 60.0, 235.0
MERGE = 48               # فرق قنوات لدمج الظلال المتقاربة
HUE_TOL, LUM_TOL = 12.0, 70.0   # ±٧٠ ضوئي: بتلمّ درجتي الورق المخطّط (فرقهم ٤٤)
                                # وبتسيب وش النجمة برّه (فرقه ١١٦ عن جسمها)


def _rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lum(h):
    r, g, b = _rgb(h)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _chroma(h):
    r, g, b = _rgb(h)
    return (max(r, g, b) - min(r, g, b)) / 255.0


def _hsl(h):
    r, g, b = [v / 255.0 for v in _rgb(h)]
    mx, mn = max(r, g, b), min(r, g, b)
    lum = (mx + mn) / 2
    if mx == mn:
        return 0.0, 0.0, lum
    d = mx - mn
    sat = d / (2 - mx - mn) if lum > 0.5 else d / (mx + mn)
    if mx == r:
        hue = ((g - b) / d) % 6
    elif mx == g:
        hue = (b - r) / d + 2
    else:
        hue = (r - g) / d + 4
    return hue * 60.0, sat, lum


def is_library_skin(h):
    r = _rgb(h)
    for s_ in SKIN_TONES:
        if sum(abs(a - b) for a, b in zip(r, _rgb(s_))) <= SKIN_TOL:
            return True
    return False


def source_body(png_path, q=8, top=4000):
    """أكبر جسم لون في الصورة الأصلية → (hex, نسبة_المساحة) أو (None, سبب)."""
    a = np.asarray(Image.open(png_path).convert("RGB")).reshape(-1, 3).astype(np.int32)
    qa = (a // q) * q
    key = qa[:, 0] * 65536 + qa[:, 1] * 256 + qa[:, 2]
    u, c = np.unique(key, return_counts=True)
    order = np.argsort(-c)[:top]
    fams = []
    for i in order:
        k = int(u[i]); col = "#%02x%02x%02x" % (k >> 16, (k >> 8) & 255, k & 255)
        h, s, l = _hsl(col); l *= 255
        if s < SAT_MIN or _chroma(col) < CHROMA_MIN or l < LUM_MIN or l > LUM_MAX:
            continue
        pc = c[i] / a.shape[0]
        for f in fams:
            if sum(abs(x - y) for x, y in zip(_rgb(col), _rgb(f[0]))) <= MERGE:
                f[1] += pc; f[2].append(col); break
        else:
            fams.append([col, pc, [col]])
    if not fams:
        return None, "no_chromatic_body"
    fams.sort(key=lambda f: -f[1])
    return (fams[0][0], fams[0][1]), None


def region_colours(rep, svg_text):
    """ألوان الترسيم اللي بتغطي نفس المنطقة: hue ±١٢ و lum ±٧٠."""
    rh, rs, rl = _hsl(rep); rl *= 255
    out = []
    for c in palette(svg_text):
        h, s, l = _hsl(c); l *= 255
        if s < 0.15:
            continue
        dh = abs(h - rh); dh = min(dh, 360 - dh)
        if dh <= HUE_TOL and abs(l - rl) <= LUM_TOL:
            out.append(c)
    return out


def line_only(svg_text, stroke=2.0, ink="#111111"):
    def f(m):
        tag = m.group(0)
        tag = re.sub(r'fill="#[0-9A-Fa-f]{3,6}"', 'fill="none"', tag)
        if 'stroke=' not in tag:
            tag = tag.replace("<path", '<path stroke="%s" stroke-width="%.1f"' % (ink, stroke), 1)
        return tag
    out = re.sub(r"<path[^>]*/>", f, svg_text)
    g1 = re.findall(r'\sd="([^"]*)"', svg_text)
    g2 = re.findall(r'\sd="([^"]*)"', out)
    return out if g1 == g2 else None


def make_variants(svg_text, png_path):
    """{original, line, recolours{name: svg}, meta} — الهندسة واحدة في الكل."""
    body, why = source_body(png_path)
    meta = {"body_colour": None, "body_coverage": 0.0, "skipped": why,
            "family": [], "family_paths": 0}
    res = {"original": svg_text, "line": None, "recolours": {}, "meta": meta}
    lo = line_only(svg_text)
    res["line"] = lo
    if lo is None:
        meta["line_error"] = "geometry_changed"
    if not body:
        return res
    rep, cov = body
    members = region_colours(rep, svg_text)
    meta.update(body_colour=rep, body_coverage=round(cov, 4), family=members)
    if cov < MIN_BODY or not members:
        meta["skipped"] = "body_too_small" if cov < MIN_BODY else "no_palette_match"
        return res
    for name, target in COLOURS:
        r = recolor(svg_text, {m: target for m in members}, tolerance=0)
        if r["ok"]:
            res["recolours"][name] = r["svg"]
            meta.setdefault("paths_changed", {})[name] = sum(v["paths"] for v in r["changed"].values())
        else:
            meta.setdefault("errors", {})[name] = r["error"]
    meta["family_paths"] = sum(1 for _ in re.finditer(r'fill="', svg_text)) and \
        sum(v["paths"] for v in (recolor(svg_text, {members[0]: "#000000"})["changed"].values() or []) )
    return res


def areas(svg_text, size=512):
    """نسبة كل لون تعبئة من الكادر — بالرندر. int32 إجباري: فروق RGB المربّعة
    بتعدّي ٣٢٧٦٧ و int16 كان بيـoverflow ويرجّع أرقام تالفة (باج ١ يناير)."""
    import io, tempfile, os
    pal = list(palette(svg_text).keys())
    if not pal:
        return {}
    fd, p = tempfile.mkstemp(suffix=".svg"); os.close(fd)
    open(p, "w", encoding="utf-8").write(svg_text)
    import resvg_py
    b = resvg_py.svg_to_bytes(svg_path=p, width=size, height=size); os.unlink(p)
    im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
    bg = Image.new("RGB", (size, size), (255, 255, 255)); bg.paste(im, mask=im.split()[3])
    px = np.asarray(bg.convert("RGB")).reshape(-1, 3).astype(np.int32)
    pal_rgb = np.array([_rgb(c) for c in pal], dtype=np.int32)
    counts = np.zeros(len(pal), dtype=np.int64)
    for i in range(0, px.shape[0], 20000):
        d = ((px[i:i + 20000, None, :] - pal_rgb[None, :, :]) ** 2).sum(2)
        counts += np.bincount(d.argmin(1), minlength=len(pal))
    return dict(sorted({c: n / px.shape[0] for c, n in zip(pal, counts)}.items(),
                       key=lambda kv: -kv[1]))


def render_body(svg_text, size=512):
    """نفس قاعدة الجسم، بس على الرندر — للأصول المرسومة اللي ملهاش صورة مصدر."""
    fams = []
    for c, share in areas(svg_text, size=size).items():
        h, s, l = _hsl(c); l *= 255
        if s < SAT_MIN or _chroma(c) < CHROMA_MIN or l < LUM_MIN or l > LUM_MAX:
            continue
        for f in fams:
            if sum(abs(x - y) for x, y in zip(_rgb(c), _rgb(f[0]))) <= MERGE:
                f[1] += share; break
        else:
            fams.append([c, share])
    fams.sort(key=lambda f: -f[1])
    return (fams[0][0], fams[0][1]) if fams else (None, 0.0)
