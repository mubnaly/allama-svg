# -*- coding: utf-8 -*-
"""gate.py — الستة نقاط كفلتر أوتوماتيك قبل أي حفظ في المكتبة.

كل نقطة بترجع True/False + الرقم اللي اتحسب عليه. مفيش نقطة "تقديرية".
"""
import re
import xml.etree.ElementTree as ET

FORBIDDEN = ("text", "image", "filter", "linearGradient", "radialGradient",
             "pattern", "transform", "use", "foreignObject")
SHAPES = ("path", "circle", "ellipse", "rect", "line", "polyline", "polygon")

# حدود العقد — نوعين line: أيقونة صغيرة ورسمة كاملة
CAPS = {
    "line-icon":         {"paths": 12,   "colors": 3},
    "line-illustration": {"paths": 400,  "colors": 3},
    "traced":            {"paths": 2000, "colors": 32},
}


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
        if kind == "traced":
            ok_vb = (len(nums) == 4 and nums[2] > 0 and nums[3] > 0
                     and max(nums[2], nums[3]) <= 1024)
            lim = "أي نسبة، أقصى ضلع 1024"
        else:
            ok_vb = len(nums) == 4 and abs(nums[2] - nums[3]) < 1 and nums[2] > 0
            lim = "0 0 512 512"
        add("viewBox مربّع 512" if kind != "traced" else "viewBox صالح (traced)",
            ok_vb, vb or "مفيش", lim)
    except Exception as e:
        add("viewBox 512 مربّع", False, "XML غير صالح: %s" % e, "0 0 512 512")
        for n in ("مفيش عناصر ممنوعة", "سقف المسارات", "الحدّ والتعبئة",
                  "سقف الألوان", "كل شكل له رسم"):
            add(n, False, "-", "-")
        return {"ok": False, "kind": kind, "points": pts}

    tags = [_tag(e) for e in root.iter()]
    shapes = [e for e in root.iter() if _tag(e) in SHAPES]

    # ٢) مفيش عناصر ممنوعة
    bad = [t for t in FORBIDDEN if t in tags]
    add("مفيش عناصر ممنوعة", not bad, ",".join(bad) or "نضيف", "0")

    # ٣) سقف المسارات
    cap = CAPS.get(kind, CAPS["line-illustration"])["paths"]
    add("سقف المسارات", 0 < len(shapes) <= cap, len(shapes), "<= %d" % cap)

    # ٤) الحدّ والتعبئة: line كلها stroke وfill=none، traced fill مسموح
    if kind == "traced":
        ok_fill = True
        for e in shapes:
            if e.get("fill") in (None, "", "none") and not e.get("stroke"):
                ok_fill = False
        add("الحدّ والتعبئة", ok_fill, "traced: fill مسموح", "كل شكل له fill أو stroke")
    else:
        bad2 = []
        for e in shapes:
            if e.get("fill") not in ("none", None) and e.get("fill") != "":
                bad2.append("fill=" + str(e.get("fill")))
            if not (e.get("stroke") or _tag(e) == "line"):
                bad2.append("بلا stroke")
        add("الحدّ والتعبئة", not bad2, ",".join(bad2[:3]) or "stroke + fill=none",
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

    return {"ok": all(p["pass"] for p in pts), "kind": kind, "points": pts}
