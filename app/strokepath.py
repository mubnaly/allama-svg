# -*- coding: utf-8 -*-
"""strokepath.py — مسار `line`: حبر → هيكل → مسارات خط (نفس الكود المقاس)."""
import io, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, binary_closing, disk, remove_small_objects
from skimage.measure import approximate_polygon
from skimage.filters import threshold_otsu

SIZE = 512


def flatten_on_white(im):
    """أي صورة → RGB مسطّح على أبيض.

    مهم: `convert("RGB")` لوحده بيرمي الـalpha ويسيب الـRGB تحته — وصورة شفافة
    الـRGB بتاعها أسود بتبقى كلها سودا، والـmask بيتقلب. بنركّب على أبيض الأول.
    """
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        return bg
    return im.convert("RGB")


def ink_mask(img, kind="line", min_obj=40, size=None, edge_pct=88):
    S = size or SIZE
    g = np.asarray(img.convert("L").resize((S, S), Image.LANCZOS), np.float32)
    if kind == "photo":
        # حواف + عتبة محلية: الصور مش خطوط، فبناخد الحواف
        gx = ndi.sobel(g, axis=1); gy = ndi.sobel(g, axis=0)
        m = np.hypot(gx, gy) > np.percentile(np.hypot(gx, gy), edge_pct)
    else:
        # عتبة أوتسو على المستوى الكامل — الحبر عادةً الأقلية
        t = threshold_otsu(g)
        dark = g < t
        m = dark if dark.mean() <= 0.5 else ~dark
    m = binary_closing(m, disk(1))
    m = remove_small_objects(m, min_obj)
    return m


def _nbrs(p, pts):
    y, x = p
    return [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
            if (dy or dx) and (y + dy, x + dx) in pts]


def prune_spurs(sk, max_len=12, rounds=6):
    """يقص الأطراف الميتة القصيرة (شعر الهيكل) قبل التتبع."""
    sk = sk.copy()
    for _ in range(rounds):
        pts = set(map(tuple, np.argwhere(sk)))
        deg = {p: len(_nbrs(p, pts)) for p in pts}
        ends = [p for p in pts if deg[p] == 1]
        remove = set()
        for e in ends:
            path = [e]; prev = None; cur = e
            for _ in range(max_len):
                nb = [q for q in _nbrs(cur, pts) if q != prev]
                if not nb:
                    break
                prev, cur = cur, nb[0]
                path.append(cur)
                if deg.get(cur, 0) >= 3:
                    remove.update(path[:-1])
                    break
        if not remove:
            break
        for y, x in remove:
            sk[y, x] = False
    return sk


def trace_skeleton(sk, tol=1.6):
    """يمشي على الهيكل ويفضل مكمّل في اتجاهه عند التقاطعات (أقل تقطيع)."""
    pts = set(map(tuple, np.argwhere(sk)))
    deg = {p: len(_nbrs(p, pts)) for p in pts}
    used = set()
    lines = []

    def step_dir(prev, cur):
        return (cur[0] - prev[0], cur[1] - prev[1])

    def walk(start, first):
        line = [start, first]
        used.add((start, first)); used.add((first, start))
        prev, cur = start, first
        while True:
            cand = [q for q in _nbrs(cur, pts) if (cur, q) not in used]
            if not cand:
                break
            if deg.get(cur, 0) == 2:
                q = cand[0]
            else:
                d = step_dir(prev, cur)
                nd = math.hypot(*d) or 1.0
                def score(q):
                    e = step_dir(cur, q); ne = math.hypot(*e) or 1.0
                    return (d[0] * e[0] + d[1] * e[1]) / (nd * ne)
                q = max(cand, key=score)
                if score(q) < 0.2:      # مش مكمّل للاتجاه: اقفل الخط هنا
                    break
            used.add((cur, q)); used.add((q, cur))
            line.append(q)
            prev, cur = cur, q
        return line

    for p in sorted(pts):
        if deg.get(p, 0) == 1:
            for q in _nbrs(p, pts):
                if (p, q) not in used:
                    lines.append(walk(p, q))
    for p in sorted(pts):
        for q in _nbrs(p, pts):
            if (p, q) not in used:
                lines.append(walk(p, q))
    out = []
    for ln in lines:
        if len(ln) < 3:
            continue
        arr = np.array([(x, y) for y, x in ln], float)
        simp = approximate_polygon(arr, tolerance=tol)
        if len(simp) >= 2:
            out.append(simp)
    return out


def plen(pts):
    return float(np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1])).sum())


def to_svg(lines, width, ink=None, size=512, chalk=True, cls="s1"):
    """مسارات → مستند بستايل المكتبة: class="s1" + fill="none" + فلتر chalk.

    مفيش لون ثابت في المسار: اللون من متغيرات المكتبة (--chalk).
    """
    import chalkstyle
    d = []
    for pts in lines:
        s = "M%.1f %.1f" % (pts[0][0], pts[0][1])
        s += "".join(" L%.1f %.1f" % (x, y) for x, y in pts[1:])
        style = ' stroke="%s"' % ink if ink else ''
        klass = ' class="%s"' % cls if cls else ''
        # fallback: لو مفيش لون صريح، نحط اللون الافتراضي للكلاس كسمة
        # (resvg مش بيفسّر var()؛ في المتصفح قاعدة CSS بتغلب السمة فالthemes شغالة)
        fb = "" if ink else chalkstyle.fallback_attrs(cls)
        d.append('<path d="%s" fill="none"%s%s%s stroke-width="%s" '
                 'stroke-linecap="round" stroke-linejoin="round"/>'
                 % (s, klass, style, fb, width))
    return chalkstyle.document(d, size=size, chalk=chalk)


def raster(svg_path):
    b = resvg_py.svg_to_bytes(svg_path=svg_path, width=SIZE, height=SIZE)
    im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
    bg = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    bg.paste(im, mask=im.split()[3])
    return np.asarray(bg.convert("L")) < 200





# --------------------------------------------------------------------------
# سلم السُمك — بالعائلة مش بالكادر (مقاس على viewBox 1024).
# شخصية ٨ · بورتريه مقرّب ١٢ · أداة/غرض ١٦ · إيد في المقدمة ١٨ (الشاذة المسمّاة).
# ٨/١٢/١٦ على 1024 = ٤/٦/٨ على 512 = سلم أصول `line` بتاعتنا بالظبط.
# قاعدة: رقم واحد لكل رسمة، والخط موحّد جواها.
STROKE_1024 = {
    "character":  (8, 8),      # جسم كامل أو نصفي
    "portrait":   (12, 12),    # وش وكتف
    "object":     (16, 16),    # أداة أو غرض
    "foreground": (18, 18),    # إيد في المقدمة — استثناء مسمّى، مش جزء من السلم
}
STROKE_512 = {k: (a / 2.0, b / 2.0) for k, (a, b) in STROKE_1024.items()}
# مرادفات قديمة بتتحوّل للعائلة
_FAMILY = {"icon": "character", "icon-med": "portrait", "icon-thick": "object",
           "body": "character", "prop": "object", "hand": "foreground"}


def stroke_for(frame="character", size=512):
    """سُمك واحد بالوحدات بتاعة الـviewBox، من العائلة."""
    frame = _FAMILY.get(frame, frame)
    lo, hi = STROKE_1024.get(frame, STROKE_1024["character"])
    mid = (lo + hi) / 2.0
    return round(mid if size == 1024 else mid * size / 1024.0, 1)


def family_of_weight(w1024):
    """سُمك مقيس على 1024 → أقرب عائلة (٨ شخصية · ١٢ بورتريه · ١٦ غرض · ١٨ إيد)."""
    best = min(STROKE_1024.items(), key=lambda kv: abs(kv[1][0] - w1024))
    return best[0]


# الواجهة القابلة للنداء — دي اللي أي وكيل تاني بينادي عليها
# --------------------------------------------------------------------------
def raster_to_line_svg(image, *, size=512, ink="#1F2937",
                       stroke=None, role="character", kind="line-illustration",
                       work=3, cap_len=9000, cap_paths=None,
                       min_cover=0.98, min_iou=0.35, max_spur=0.45,
                       tol=0.5, min_obj=8, chalk=True, cls="s1", return_png=False,
                       mask_kind="line", edge_pct=88, pre_dilate=0):
    """صورة (bytes أو مسار) → SVG خطي بعقد `line`، أو رفض برقم.

    image : bytes | str (مسار ملف)
    stroke: None = من سلم السُمك حسب role · رقم ثابت · "auto" = أعلى ink_iou
    role  : character | foreground | icon | icon-med | icon-thick
    kind  : line-icon (سقف ١٢ مسار) | line-illustration (سقف ٤٠٠)
    work  : التتبع على work× الدقة ثم نقسم الإحداثيات — التفاصيل الصغيرة
            (عين، إبهام) بترجع هنا. work=1 بيدي وش بلا عين وإيد كتلة.
    بيرجع dict:
      ok        bool
      svg       str|None      محتوى SVG (fill="none"، stroke، viewBox 0 0 512 512)
      rejected  str|None      no_skeleton | coverage | ink_iou | spur
                              | too_many_paths | too_long
      paths     int           عدد المسارات بعد السقف
      length    int           طول الحبر الكلي بالوحدات
      coverage  float         تغطية الهيكل  (>= min_cover)
      ink_iou   float         تطابق الحبر مقابل الحبر الأصلي (>= min_iou) — ده الحكم
      ink_iou_dilated  float  نفس الرقم على الـmask المتخن (تشخيص بس، مش حكم)
      spur      float         نسبة المسارات الأقصر من 25 وحدة (<= max_spur)
      raw_paths int           قبل تطبيق السقف
      stroke, fill, view_box  ثوابت العقد
      png       bytes|None    معاينة على 512 لو return_png
    """
    import io as _io
    from PIL import Image as _Image
    img = flatten_on_white(_Image.open(image) if isinstance(image, str) else
                           _Image.open(_io.BytesIO(image)))
    if cap_paths is None:
        cap_paths = 12 if kind == "line-icon" else 400
    if stroke is None:
        stroke = stroke_for(role, size)
    S = size * max(1, int(work))
    w0, h0 = img.size
    sc = S / max(w0, h0)
    img = img.resize((max(1, round(w0 * sc)), max(1, round(h0 * sc))), _Image.LANCZOS)
    sq = _Image.new("RGB", (S, S), (255, 255, 255))
    sq.paste(img, ((S - img.size[0]) // 2, (S - img.size[1]) // 2))
    img = sq
    mask_raw = ink_mask(img, mask_kind, min_obj=min_obj * work, size=S, edge_pct=edge_pct)
    # pre_dilate: بنخن الحبر قبل الهيكل — بيمنع الخط الرفيع إنه يضيع في median_filter،
    # وبيقرّب الـIoU من سُمك المكتبة. الافتراضي ٠ = السلوك القديم بالحرف.
    if pre_dilate and pre_dilate > 0:
        mask = ndi.binary_dilation(mask_raw, np.ones((3, 3)), iterations=int(pre_dilate))
    else:
        mask = mask_raw
    sk = prune_spurs(skeletonize(ndi.median_filter(mask.astype(np.uint8), size=3).astype(bool)),
                     max_len=12 * work)
    lines = trace_skeleton(sk, tol=tol * work)
    if work != 1:
        lines = [l / float(work) for l in lines]
    out = {"ok": False, "svg": None, "rejected": None, "paths": 0, "length": 0,
           "coverage": 0.0, "ink_iou": 0.0, "spur": 1.0, "raw_paths": 0,
           "stroke": stroke, "role": role, "kind": kind, "work": work,
           "fill": "none", "view_box": "0 0 512 512", "png": None}
    if not lines:
        out["rejected"] = "no_skeleton"
        return out

    def _render(svg_text, px=None):
        import tempfile, os as _os
        import resvg_py
        px = px or size
        fd, p = tempfile.mkstemp(suffix=".svg"); _os.close(fd)
        open(p, "w", encoding="utf-8").write(svg_text)
        b = resvg_py.svg_to_bytes(svg_path=p, width=px, height=px)
        _os.unlink(p)
        im = _Image.open(_io.BytesIO(bytes(b))).convert("RGBA")
        bg = _Image.new("RGB", (px, px), (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        return bg

    def _score(w):
        sv = to_svg(lines, w, ink=ink or "#1F2937", size=size, chalk=False, cls=None)
        rr = np.asarray(_render(sv, S).convert("L")) < 200
        dd = ndi.binary_dilation(rr, np.ones((3, 3)))
        cv = float(np.logical_and(dd, sk).sum()) / max(1, sk.sum())
        # ⚠️ الحكم على الحبر الأصلي (mask_raw) مش على اللي الهيكل اتولد منه.
        # الـmask المتخن بيرفع الرقم من غير ما يحسّن التطابق الحقيقي.
        io_ = float(np.logical_and(rr, mask_raw).sum()) / max(1, np.logical_or(rr, mask_raw).sum())
        io_dil = float(np.logical_and(rr, mask).sum()) / max(1, np.logical_or(rr, mask).sum())
        return sv, cv, io_, io_dil

    if stroke == "auto":
        best = None
        for w in (3, 4, 5, 6, 7):
            sv, cv, io_, io_dil = _score(w)
            if best is None or io_ > best[2]:
                best = (w, sv, io_, cv, io_dil)
        stroke, raw_svg, iou, cover, iou_dil = best[0], best[1], best[2], best[3], best[4]
    else:
        raw_svg, cover, iou, iou_dil = _score(stroke)
    lens = np.array([plen(l) for l in lines])
    spur = float((lens < 25).sum()) / len(lens)
    out.update(coverage=round(cover, 3), ink_iou=round(iou, 3), spur=round(spur, 3),
               raw_paths=len(lines), ink_iou_dilated=round(iou_dil, 3),
               pre_dilate=int(pre_dilate or 0), stroke=stroke)
    if cover < min_cover:
        out["rejected"] = "coverage"; return out
    if iou < min_iou:
        out["rejected"] = "ink_iou"; return out
    if spur > max_spur:
        out["rejected"] = "spur"; return out
    # ⚠️ ممنوع قص المسارات: القص بيمسح جزء من الرسم والمقياس يفضل "ناجح"
    total = float(sum(plen(l) for l in lines))
    out.update(length=int(total))
    if len(lines) > cap_paths:
        out["rejected"] = "too_many_paths"; return out
    if total > cap_len:
        out["rejected"] = "too_long"; return out
    out.update(ok=True, svg=to_svg(lines, stroke, ink=None, size=size,
                                   chalk=chalk, cls=cls),
               paths=len(lines))
    if return_png:
        buf = _io.BytesIO(); _render(out["svg"]).save(buf, "PNG")
        out["png"] = buf.getvalue()
    return out
