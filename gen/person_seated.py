# -*- coding: utf-8 -*-
"""شخصية قاعدة — جزء واحد، منظر جانبي بيبص لليمين، ومعاها الكرسي اللي قاعدة عليه.

الكرسي جزء من الرسمة مش جزء مستقل: شخصية قاعدة من غير كرسي بتطفو في الهوا.
منظر جانبي مش منظر قدام: في المنظر القدام الرجلين بيتقصّروا للكاميرا وبيطلعوا
شكل غلط في الرسم بالخط.

العائلة: character — سُمك ٤ على ١٠٢٤.
"""
import json, os

STROKE = 4
PATHS = [
    # ١ الراس
    "M204 160 a36 36 0 1 0 72 0 a36 36 0 1 0 -72 0",
    # ٣ الرقبة
    "M240 196 L240 214",
    # ٤ الجسم: ضهر + كتف + صدر + حجر
    "M240 214 L216 218 C208 250 204 290 204 330 L268 326 "
    "C270 290 268 250 264 218 Z",
    # ٥ الفخذ
    "M268 326 L352 330",
    # ٦ الساق
    "M352 330 L352 452",
    # ٧ القدم
    "M352 452 L352 470 L398 470",
    # ٨ الدراع العليا
    "M250 226 L256 286",
    # ٩ الساعد والكف على الفخذ
    "M256 286 C270 306 288 318 306 324",
    # ١٠ ضهر الكرسي
    "M186 240 L186 352",
    # ١١ قعدة الكرسي
    "M186 352 L280 352",
    # ١٢ رجلين الكرسي
    "M186 342 L182 470 M280 344 L284 470",
]

def build(out_dir):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
    import chalkstyle
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in PATHS]
    svg = chalkstyle.document(shapes)
    path = os.path.join(out_dir, "person-seated.svg")
    open(path, "w", encoding="utf-8").write(svg)
    return path, len(PATHS)

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
