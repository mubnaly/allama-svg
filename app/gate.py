# -*- coding: utf-8 -*-
"""gate.py — الستة نقاط كفلتر أوتوماتيك قبل أي حفظ في المكتبة.

كل نقطة بترجع True/False + الرقم اللي اتحسب عليه. مفيش نقطة "تقديرية".
"""
import re
import xml.etree.ElementTree as ET

FORBIDDEN = ("text", "image", "linearGradient", "radialGradient",
             "pattern", "transform", "use", "foreignObject")
# استثناء واحد مسمّى: فلتر chalk بتاع المكتبة (feTurbulence + feDisplacementMap بس)
CHALK_OK = {"feTurbulence", "feDisplacementMap"}
SHAPES = ("path", "circle", "ellipse", "rect", "line", "polyline", "polygon")

# حدود العقد — نوعين line: أيقونة صغيرة ورسمة كاملة
CAPS = {
    "line-icon":         {"paths": 12,   "colors": 3},
    "line-lite":         {"paths": 35,   "colors": 1},   # مستوى ١.٥
    "line-illustration": {"paths": 400,  "colors": 3},
    "traced":            {"paths": 2000, "colors": 32},
    # لون كامل من صورة مولّدة/فوتوغرافية: نفس سقف traced، والألوان كتير بطبيعتها.
    # السقف مقيس على أقصى اللي عندنا فعلاً (١٩٠٦ لون في trc_water-cycle) — مش رقم على المزاج.
    "color":             {"paths": 2000, "colors": 2048},
}

# الأنواع اللي الـfill فيها مسموح (مش line)
TRACE_KINDS = ("traced", "color")


def _tag(e):
    return e.tag.split("}")[-1]


def check(svg_text, kind="line-illustration"):
    """بيرجع dict: ok + نقاط[6] كل واحدة {name, pass, value, limit}."""
    pts = []

    def add(name, passed, value, limit):
        pts.append({"name": name, "pass": bool(passed), "value": value, "limit": limit})

    # ١) XML سليم وviewBox مربّع 512
    try:
        root = ET.fromstring(svg_text)
        vb = root.get("viewBox", "")
        nums = [float(x) for x in re.split(r"[ ,]+", vb.strip()) if x]
        if kind in TRACE_KINDS:
            ok_vb = (len(nums) == 4 and nums[2] > 0 and nums[3] > 0
                     and max(nums[2], nums[3]) <= 1024)
            lim = "أي نسبة، أقصى ضلع 1024"
        else:
            ok_vb = len(nums) == 4 and abs(nums[2] - nums[3]) < 1 and nums[2] > 0
            lim = "0 0 512 512"
        add("viewBox مربّع 512" if kind not in TRACE_KINDS else "viewBox صالح (ترسيم)",
            ok_vb, vb or "مفيش", lim)
    except Exception as e:
        add("viewBox 512 مربّع", False, "XML غير صالح: %s" % e, "0 0 512 512")
        for n in ("مفيش عناصر ممنوعة", "سقف المسارات", "الحدّ والتعبئة",
                  "سقف الألوان", "كل شكل له رسم"):
            add(n, False, "-", "-")
        return {"ok": False, "kind": kind, "points": pts}

    tags = [_tag(e) for e in root.iter()]
    shapes = [e for e in root.iter() if _tag(e) in SHAPES]

    # ٢) مفيش عناصر ممنوعة — مع استثناء فلتر chalk بس
    bad = [t for t in FORBIDDEN if t in tags]
    filters = [e for e in root.iter() if _tag(e) == "filter"]
    for fe in filters:
        kids = {_tag(k) for k in fe.iter() if k is not fe}
        if fe.get("id") != "chalk" or not kids <= CHALK_OK:
            bad.append("filter:" + str(fe.get("id")))
    for e in root.iter():
        f = e.get("filter")
        if f and f != "url(#chalk)":
            bad.append("filter-attr:" + f)
    add("مفيش عناصر ممنوعة (فلتر chalk مسموح)", not bad,
        ",".join(bad) or ("نضيف + chalk" if filters else "نضيف"), "0")

    # ٣) سقف المسارات
    cap = CAPS.get(kind, CAPS["line-illustration"])["paths"]
    add("سقف المسارات", 0 < len(shapes) <= cap, len(shapes), "<= %d" % cap)

    # ٤) الحدّ والتعبئة: line كلها stroke وfill=none، traced fill مسموح
    if kind in TRACE_KINDS:
        ok_fill = True
        for e in shapes:
            if e.get("fill") in (None, "", "none") and not e.get("stroke"):
                ok_fill = False
        add("الحدّ والتعبئة", ok_fill, kind + ": fill مسموح", "كل شكل له fill أو stroke")
    else:
        bad2 = []
        for e in shapes:
            fv = (e.get("fill") or "").strip()
            # التعبئة إما مفيش، أو بلون الرسمة نفسه (var(--chalk))
            if fv and fv.lower() not in ("none", "transparent") and not re.match(r"^var\(--chalk\b", fv):
                bad2.append("fill=" + fv)
            # الحدّ يجي من stroke مباشرة أو من كلاس المكتبة s1..s6
            klass = (e.get("class") or "").split()
            has_cls = any(c in ("s1", "s2", "s3", "s4", "s5", "s6", "f1") for c in klass)
            if not (e.get("stroke") or has_cls or _tag(e) == "line"):
                bad2.append("بلا stroke")
        add("الحدّ والتعبئة", not bad2, ",".join(bad2[:3]) or "stroke + fill=none/نفس اللون",
            "stroke لكل شكل وfill=none")

    # ٥) سقف الألوان (ألوان stroke/fill المختلفة)
    colors = set()
    for e in shapes:
        for a in ("stroke", "fill"):
            v = e.get(a)
            if v and v not in ("none", "transparent"):
                colors.add(v.lower())
    ccap = CAPS.get(kind, CAPS["line-illustration"])["colors"]
    add("سقف الألوان", len(colors) <= ccap, len(colors), "<= %d" % ccap)

    # ٦) كل شكل له رسم فعلي (مش مسار فاضي أو نقطة واحدة)
    empty = 0
    for e in shapes:
        if _tag(e) == "path":
            d = (e.get("d") or "").strip()
            # أوامر SVG بتبقى كبيرة أو صغيرة (vtracer بيطلع نسبية: h v l c)
            if len(d) < 8 or not re.search(r"[LlHhVvCcSsQqTtAa]", d):
                empty += 1
    add("كل شكل له رسم", empty == 0, empty, "0 مسار فاضي")

    # ٧) لون واحد: الرسمة هندسة بس — اللون بييجي من الثيم وقت الاستخدام
    hexes = set()
    for e in shapes:
        for a in ("stroke", "fill"):
            v = (e.get(a) or "").strip()
            if re.match(r"^#[0-9A-Fa-f]{3,8}$", v):
                hexes.add(v.upper())
    # التعبئة مسموحة بلون الرسمة نفسه (var(--chalk)) — أي لون تاني مرفوض
    fills = set()
    for e in shapes:
        v = (e.get("fill") or "").strip()
        if v.lower() in ("none", "transparent", ""):
            continue
        if re.match(r"^var\(--chalk\b", v):
            continue
        fills.add(v.upper())
    classes = set()
    for e in shapes:
        for tok in (e.get("class") or "").split():
            classes.add(tok)
    extra_cls = classes - {"s1", "f1"}
    grads = len(re.findall(r"<(linear|radial)Gradient", svg_text))
    # شرط اللون الواحد للـline بس: الـtraced متتبَّع من صورة بلونها، وسقفه في «سقف الألوان»
    one_color = (not hexes) and (not fills) and (not extra_cls) and grads == 0
    add("لون واحد (مفيش لون مدمج)",
        one_color if kind not in TRACE_KINDS else True,
        "ألوان:%d · تعبئة:%d · كلاسات:%d · تدرّج:%d" % (len(hexes), len(fills), len(extra_cls), grads),
        "0/0/0/0 · traced: سقف الألوان بس")

    return {"ok": all(p["pass"] for p in pts), "kind": kind, "points": pts}
