# -*- coding: utf-8 -*-
"""convert.py — صورة → SVG بالعقدين المعتمدين (line / traced).

بيجرّب `line` الأول (رسم خطي نضيف): الهيكل → مسارات خط، والبوابة:
تغطية ≥0.85 · IoU ≥0.60 · spur ≤15% · طول ≤2200 · مسارات ≤100.
لو ماعدّتش، بيروح `traced`: vtracer (p7 d20 s16 · max_colors=32):
≤400 مسار وPSNR ≥24.5 → illustration، أو ≤2000 مسار → background + مراجعة.
"""
import io, json, os

# دقة الترسيم. ٥١٢ كانت بتقتل الوش: filter_speckle=16 على ٥١٢ = ٣٪ من الكادر،
# فالعين (خط رفيع على خد بنفس اللون) بتتمسح. على ١٠٢٤ نفس الـ16 = ١٫٦٪.
# قياس على صورة فيها وش: ٥١٢ → ٣٣ مسار/48.8KB/psnr 22.91 · ١٠٢٤ → ٧٩/93.7KB/25.07
# (والـ25.07 بتعدّي بوابة الـ24.5 فالأصل يبقى illustration مش background).
# ١٥٣٦ أوضح للوش بس بيضاعف البايت (176KB) ويكسر عُرف الـ1024 المربع — قرار لو احتجناه.
TRACE_SIZE = 1024
# بوابة الخط بترندر على خلفية بيضا وتقيس <200. fallback الطباشير (#F6F2E7) بيرندر
# بإضاءة 242–255 → صفر بكسل → IoU 0.00 و cover 0.00 لأي صورة. ده لون حبر صريح للقياس.
# و`cls=None` إجباري: قاعدة CSS `.s1{stroke:#F6F2E7}` بتغلب سمة stroke في SVG،
# فلو الكلاس فاضل اللون الصريح بيتلغى وترجع لنفس الصفر.
INK_FOR_GATE = "#1F2937"

# شرط اللون قبل مسار الخط: صورة فيها ≥10٪ من الكادر لون مشبع (كرومة (max-min)/255 ≥0.2
# وإضاءة 60–235) هي **رسمة ملوّنة**، ومسار الخط بيرجّعها خط أسود بدون لون.
# مقيس: تاج 400px كان بيرجع line بـ colour_iou 0.0017 (اللون راح)؛ نسبة اللون فيه 31٪.
# رسمة خط حبر نسبة اللون فيها ≈0٪ فبتفضل على مسار الخط.
COLOUR_SHARE_MIN = 0.10
CAP_LEN, CAP_PATHS = 2200, 100
MIN_COVER, MIN_IOU = 0.85, 0.60
# نسبة الـspur كانت بتقيس **تعقيد** مش جودة: «زاوية» ب٣ خطوط قصيرة كانت تاخد 1.00.
# اتشالت، وبقى سقف مطلق لعدد الخطوط الأقصر من ٢٥ وحدة. الرقم من قياس ٩٤ أصل خط:
# النضيف (IoU ≥0.60) أقصى عدد خطوط قصيرة فيه = **8**، والمشوّش يبدأ من **17**
# (والمشوّش الحقيقي ٦٤–١١١). فـ١٠ جوه الفجوة: بيعدّي ٧٩/٧٩ نضيف وبيرفض كل مشوّش.
SHORT_LINES_MAX = 10
# سماكات الخط اللي بنجرّبها ونختار اللي بيدي أعلى IoU. السبب: سماكة متثبتة على ٧
# كانت بترفض رسومات خط حقيقية بفارق ٠٫٠٢–٠٫٠٨ (mug 0.56 · phone 0.52 · person-standing 0.58)
# بينما نفس الخطوط على ٥ بتدي 0.67–0.70. مش تفكيك لحاجة شغالة: ٧ بتفوز في ٧٣ من ٩٤،
# والتغيير بيرفع اللي بيعدّي من ٧٩/٩٤ لـ٨٨/٩٤، والـ٦ الباقيين هما المشوّشين فعلًا.
STROKE_CANDIDATES = (3, 4, 5, 6, 7, 8)
SHORT_LINE_LEN = 25
# ترسيم بمسار واحد = blob مش أصل. يترفض بخطأ صريح بدل ما يتحفظ.
MIN_TRACE_PATHS = 2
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


def chromatic_share(img, size=256):
    """نسبة الكادر اللي لونه مشبع: كرومة (max-min)/255 ≥0.2 وإضاءة 60–235.
    مقياس على ٢٥٦ بكسل — الرقم نسبة مش تفاصيل، فالحجم الصغير كفاية وأسرع."""
    from PIL import Image
    import numpy as np
    a = np.asarray(img.convert("RGB").resize((size, size), Image.LANCZOS), np.int16)
    mx = a.max(2); mn = a.min(2)
    chroma = (mx - mn) / 255.0
    lum = (0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2])
    m = (chroma >= 0.20) & (lum >= 60) & (lum <= 235)
    return float(m.mean())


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

    def _normalise(svg_path, w, h):
        """vtracer بيطلّع width/height من غير viewBox — نضيفه عشان يتحجّم صح."""
        t = open(svg_path, encoding="utf-8").read()
        if "viewBox" in t:
            return
        t = t.replace("<svg ", '<svg viewBox="0 0 %d %d" ' % (w, h), 1)
        open(svg_path, "w", encoding="utf-8").write(t)

    def render(svg_path, size=(W, H)):
        b = resvg_py.svg_to_bytes(svg_path=svg_path, width=size[0], height=size[1])
        im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
        bg = Image.new("RGB", size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        return bg

    # ---------- (1) line — بس لو الصورة مش ملوّنة
    colour_share = chromatic_share(img)
    line_note = None
    lines = []
    if colour_share >= COLOUR_SHARE_MIN:
        line_note = "اتخطّى مسار الخط: الصورة ملوّنة (%.0f%% من الكادر لون مشبع)" % (colour_share * 100)
    else:
        mask = ink_mask(small, "line")
        sk = skeletonize(ndi.median_filter(mask.astype(np.uint8), size=3).astype(bool))
        sk = prune_spurs(sk)
        lines = trace_skeleton(sk)
        if lines:
            lens = np.array([plen(l) for l in lines])
            short = int((lens < SHORT_LINE_LEN).sum())
            # نجرّب كل سماكة وناخد اللي بيدي أعلى IoU (التكلفة: رندر لكل سماكة)
            best = None
            for sw in STROKE_CANDIDATES:
                raw = os.path.join(workdir, job_id + "-raw-%d.svg" % sw)
                open(raw, "w", encoding="utf-8").write(to_svg(lines, sw, ink=INK_FOR_GATE, cls=None))
                r0 = np.asarray(render(raw, (512, 512)).convert("L")) < 200
                rd = ndi.binary_dilation(r0, np.ones((3, 3)))
                cv = float(np.logical_and(rd, sk).sum()) / max(1, sk.sum())
                iv = float(np.logical_and(r0, mask).sum()) / max(1, np.logical_or(r0, mask).sum())
                if best is None or iv > best[1]:
                    best = (sw, iv, cv)
            stroke, iou, cover = best
            if cover >= MIN_COVER and iou >= MIN_IOU and short <= SHORT_LINES_MAX:
                keep, total = [], 0.0
                for l in sorted(lines, key=lambda x: -plen(x)):
                    L = plen(l)
                    if len(keep) >= CAP_PATHS or total + L > CAP_LEN:
                        continue
                    keep.append(l); total += L
                svg = os.path.join(workdir, job_id + ".svg")
                open(svg, "w", encoding="utf-8").write(to_svg(keep, stroke, ink=INK_FOR_GATE, cls=None))
                render(svg, (512, 512)).save(os.path.join(workdir, job_id + ".png"))
                return {"ok": True, "mode": "line", "kind": "line", "animation": "draw",
                        "usage": "illustration", "paths": len(keep), "length": int(total),
                        "coverage": round(cover, 3), "ink_iou": round(iou, 3),
                        "stroke": stroke,
                        "note": "رسم خطي نضيف — بيتـرسم تدريجيًا"}
            line_note = "عدّى الشكل بس مش البوابة (سماكة %d · تغطية %.2f · IoU %.2f · خطوط قصيرة %d/%d)" % (
                stroke, cover, iou, short, len(lines))

    # ---------- (2) traced — على TRACE_SIZE مش على نسخة الـ512
    trace = img.resize((TRACE_SIZE, max(1, int(TRACE_SIZE * img.size[1] / img.size[0]))), Image.LANCZOS)
    tsrc = src.replace("-src.png", "-trace.png")
    trace.save(tsrc)
    TW, TH = trace.size
    best = None
    for cfg in (dict(color_precision=7, layer_difference=20, filter_speckle=16, max_colors=32),
                dict(color_precision=8, layer_difference=16, filter_speckle=8, max_colors=32),
                dict(color_precision=6, layer_difference=20, filter_speckle=16, max_colors=32)):
        svg = os.path.join(workdir, job_id + ".svg")
        vtracer.convert_file(tsrc, svg, vtracer.Config(**cfg))
        _normalise(svg, TW, TH)
        s = open(svg, encoding="utf-8").read()
        paths = s.count("<path")
        a = np.asarray(trace, np.float32)
        b = np.asarray(render(svg, (TW, TH)), np.float32)
        mse = float(((a - b) ** 2).mean())
        q = round(10 * np.log10(255.0 ** 2 / mse), 2) if mse > 0 else None
        cand = dict(cfg=cfg, paths=paths, psnr=q, svg=svg)
        if best is None or (q or 0) > (best["psnr"] or 0):
            best = cand
        if paths <= A_PATHS and q and q >= A_PSNR:
            best = cand; break
    if best["paths"] < MIN_TRACE_PATHS:
        return {"ok": False, "error": "degenerate_trace", "paths": best["paths"],
                "psnr": best["psnr"],
                "note": "الترسيم طلع %d مسار — blob مش أصل، مرفوض" % best["paths"]}
    render(best["svg"], (TW, TH)).save(os.path.join(workdir, job_id + ".png"))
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
