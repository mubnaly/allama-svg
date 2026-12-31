# -*- coding: utf-8 -*-
"""شخصية قاعدة بتفكر — الكف تحت الذقن، الكوع على الفخذ.

شكل كامل (زي `person-seated` + دراع مثنية للذقن). نفس المنظر الجانبي بتاع
القاعدة، لأن الرسم بالخط مش بيحتمل القصر المنظوري في منظر قدام.
"""
import os

STROKE = 4
PATHS = [
    # ١ الراس
    "M204 160 a36 36 0 1 0 72 0 a36 36 0 1 0 -72 0",
    # ٢ الرقبة
    "M240 196 L240 214",
    # ٣ الجسم
    "M240 214 L216 218 C208 250 204 290 204 330 L268 326 C270 290 268 250 264 218 Z",
    # ٤ الفخذ + الساق + القدم
    "M268 326 L352 330 L352 470 L398 470",
    # ٥ الدراع العليا — من الكتف للكوع على الفخذ
    "M250 226 C280 250 310 275 330 300",
    # ٦ الساعد — من الكوع لفوق للذقن
    "M330 300 C318 268 292 232 274 206",
    # ٧ الكف تحت الذقن
    "M261 200 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0",
    # ٨ ضهر الكرسي
    "M186 240 L186 352",
    # ٩ قعدة الكرسي
    "M186 352 L280 352",
    # ١٠ رجلين الكرسي
    "M186 352 L182 470 M278 352 L282 470",
]

def build(out_dir):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
    import chalkstyle
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in PATHS]
    path = os.path.join(out_dir, "person-thinking.svg")
    open(path, "w", encoding="utf-8").write(chalkstyle.document(shapes))
    return path, len(PATHS)

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
