# -*- coding: utf-8 -*-
"""hands.py — إيدين كأجزاء مستقلة: كف مفتوح، وكف بيشاور. إحداثيات من عندنا.

الارتكاز عند الرسغ (تحت)، والمقاس الحقيقي ~٢٠ سم. سُمك عائلة `foreground` = ٩.
"""
CX = 256


def hand_open():
    """كف مفتوح، الصوابع لفوق، الإبهام مفصول على الشمال."""
    p = []
    # ١) الكف
    p.append("M216 300 C214 288 214 274 216 264 L296 264 C298 274 298 288 296 300 "
             "C296 312 290 320 278 322 C266 324 246 324 234 322 C222 320 216 312 216 300 Z")
    # ٢) الصوابع (أربعة، أطوال مختلفة)
    for x, top in ((226, 208), (248, 196), (270, 200), (290, 214)):
        p.append("M%d 262 C%d 246 %d %d %d %d C%d %d %d 246 %d 262"
                 % (x, x - 2, x - 2, top, x, top, x + 2, top, x + 2, x))
    # ٣) الإبهام — مفصول عن الكف
    p.append("M217 280 C202 278 190 266 191 252 C192 240 204 236 211 244 "
             "C218 252 220 266 219 276")
    # ٤) خط الرسغ
    p.append("M232 334 L282 334")
    return p


def hand_point():
    """كف مقفول والسبابة مرفوعة (بيشاور)."""
    p = []
    # ١) القبضة
    p.append("M212 300 C208 282 210 262 218 248 L286 248 C294 262 296 282 292 300 "
             "C282 314 222 314 212 300 Z")
    # ٢) السبابة — مرفوعة
    p.append("M244 248 C240 226 240 196 244 174 C246 164 258 164 260 174 "
             "C264 196 264 226 260 248")
    # ٣) خط الصوابع المقفولة
    p.append("M218 274 L286 274")
    p.append("M220 292 L284 292")
    # ٤) الإبهام
    p.append("M218 262 C204 258 194 246 196 234 C198 224 210 220 216 228 "
             "C222 236 224 250 222 260")
    # ٥) الرسغ
    p.append("M222 314 L282 314")
    return p


PARTS = {
    "hand-open":  {"fn": hand_open,  "name_ar": "كف مفتوح", "name_en": "open hand",
                   "tags": ["إيد", "كف", "يد", "hand", "palm", "إشارة"],
                   "anchor": [256, 330], "real_size_cm": 22},
    "hand-point": {"fn": hand_point, "name_ar": "إيد بتشاور", "name_en": "pointing hand",
                   "tags": ["إيد", "كف", "يشاور", "مؤشر", "hand", "point", "إشارة"],
                   "anchor": [252, 314], "real_size_cm": 22},
}


SCALE = 1.6
PIVOT = (256.0, 250.0)


def _scale_point(pt):
    return [PIVOT[0] + (pt[0] - PIVOT[0]) * SCALE, PIVOT[1] + (pt[1] - PIVOT[1]) * SCALE]


def svg(pid, stroke=9.0, size=512):
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
    import chalkstyle, compose
    tx = PIVOT[0] - PIVOT[0] * SCALE
    ty = PIVOT[1] - PIVOT[1] * SCALE
    shapes = []
    for d in PARTS[pid]["fn"]():
        d2 = compose.transform_d(d, SCALE, SCALE, tx, ty)
        shapes.append('<path d="%s" fill="none" class="s1" stroke-width="%s" '
                      'stroke-linecap="round" stroke-linejoin="round"/>' % (d2, stroke))
    return chalkstyle.document(shapes, size=size)


if __name__ == "__main__":
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for pid in PARTS:
        p = os.path.join(root, "data", "svg", pid + ".svg")
        open(p, "w", encoding="utf-8").write(svg(pid))
        PARTS[pid]["anchor_scaled"] = _scale_point(PARTS[pid]["anchor"])
        print("كتبت", p, len(PARTS[pid]["fn"]()), "مسار")
