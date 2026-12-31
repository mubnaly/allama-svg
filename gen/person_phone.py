# -*- coding: utf-8 -*-
"""شخصية على التليفون — شكل كامل: التليفون عند الودن والدراع مثنية عليه.

الوصف «ست على التليفون» عن شخص، مش عن تليفون. فالشكل كامل. `phone` المستقل
موجود للمشاهد اللي فيها تليفون على المكتب.
"""
import os

STROKE = 4
PATHS = [
    # ١ الراس
    "M223 104 a33 33 0 1 0 66 0 a33 33 0 1 0 -66 0",
    # ٢ الرقبة
    "M256 135 L256 158",
    # ٣ الجسم
    "M212 158 C212 148 300 148 300 158 L292 262 L220 262 Z",
    # ٤ الدراع الشمال (مرتخية)
    "M212 164 C194 196 192 240 198 276",
    # ٥ كف الدراع الشمال
    "M191 284 a7 7 0 1 0 14 0 a7 7 0 1 0 -14 0",
    # ٦ الدراع اليمين: كتف → كوع
    "M300 166 C318 186 328 204 332 220",
    # ٧ الساعد: كوع → الودن
    "M332 220 C322 196 310 172 302 154",
    # ٨ التليفون عند الودن
    "M292 122 L304 122 C307 122 308 124 308 127 L308 159 C308 162 306 164 303 164 "
    "L295 164 C292 164 290 162 290 159 L290 127 C290 124 291 122 292 122 Z",
    # ٩ الكف ماسكة التليفون
    "M292 158 a8 8 0 1 0 16 0 a8 8 0 1 0 -16 0",
    # ١٠ الرجل الشمال + القدم
    "M228 262 C222 316 216 400 212 470 L182 473",
    # ١١ الرجل اليمين + القدم
    "M284 262 C290 316 296 400 300 470 L330 473",
]

def build(out_dir):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
    import chalkstyle
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in PATHS]
    path = os.path.join(out_dir, "person-on-phone.svg")
    open(path, "w", encoding="utf-8").write(chalkstyle.document(shapes))
    return path, len(PATHS)

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
