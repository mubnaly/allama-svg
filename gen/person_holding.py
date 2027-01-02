# -*- coding: utf-8 -*-
"""شخصية واقفة ماسكة كوباية — شكل كامل، الكوباية جوه الشكل.

القاعدة: «بيمسك كوباية» وصف لشكل كامل. إيد فاضية + كوباية تتحط عليها محتاجة
تركيب مش مضمون، فالكوباية جزء من الرسمة. `mug` موجود كأصل مستقل للمشاهد
التانية (كوباية على المكتب).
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
    # ٦ الدراع اليمين نازلة للكوباية
    "M300 164 C318 198 322 238 322 262",
    # ٧ جسم الكوباية
    "M300 262 L344 262 C348 262 350 265 350 269 L350 300 C350 304 347 307 343 307 "
    "L307 307 C303 307 300 304 300 300 L300 269 C300 265 302 262 300 262 Z",
    # ٨ مقبض الكوباية
    "M350 272 C364 272 364 296 350 296",
    # ٩ الكف ماسكة المقبض
    "M349 284 a7 7 0 1 0 14 0 a7 7 0 1 0 -14 0",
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
    path = os.path.join(out_dir, "person-holding.svg")
    open(path, "w", encoding="utf-8").write(chalkstyle.document(shapes))
    return path, len(PATHS)

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
