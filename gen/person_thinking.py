# -*- coding: utf-8 -*-
"""شخصية قاعدة بتفكر — نسخة ٢: الجسم مايل لقدّام، الكوع على الركبة، الذقن على الكف.

النسخة الأولى كانت الجسم عدل والدراع بتعمل مثلث شبه جناح. الميل لقدّام هو اللي
بيخلي الكوع يوصل الركبة والذقن يوصل الكف في مسافة دراع طبيعية.
"""
import os

STROKE = 4
PATHS = [
    # ١ الراس (متقدّم عن الكرسي — الجسم مايل)
    "M254 204 a32 32 0 1 0 64 0 a32 32 0 1 0 -64 0",
    # ٢ الرقبة
    "M276 250 L282 236",
    # ٣ الجسم مايل: ضهر + كتف + صدر + حجر
    "M206 332 L254 248 L288 254 L268 326 Z",
    # ٤ الفخذ + الساق + القدم
    "M250 330 L352 332 L352 470 L398 470",
    # ٥ الدراع العليا: كتف → كوع على الركبة
    "M284 258 C300 276 312 294 318 312",
    # ٦ الساعد: كوع → الذقن
    "M318 312 C314 292 310 266 306 246",
    # ٧ الكف تحت الذقن
    "M297 240 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0",
    # ٨ ضهر الكرسي
    "M186 258 L186 352",
    # ٩ قعدة الكرسي
    "M186 352 L286 352",
    # ١٠ رجلين الكرسي
    "M186 352 L182 470 M282 352 L286 470",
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
