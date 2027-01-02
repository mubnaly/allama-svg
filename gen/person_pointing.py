# -*- coding: utf-8 -*-
"""شخصية واقفة بتشاور — شكل كامل: دراع ممدودة لبرّه + كف وإصبع شاور.

الشكل الكامل بيغلب الجزء: الوصف بيقول «بيشاور» فبيتقري من الوقفة والدراع،
مش من كف لوحده. منظر قدام زي `person-standing` (نفس العائلة، سُمك ٤).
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
    # ٦ الدراع اليمين ممدودة لبرّه وفوق
    "M300 166 C336 160 366 152 392 136",
    # ٧ الكف
    "M388 128 C396 122 408 122 412 129 C414 136 408 144 400 146 C392 146 386 137 388 128 Z",
    # ٨ الإصبع الشاور — أطول وأرفع من الباقي
    "M408 126 L444 112",
    # ٩ الرجل الشمال + القدم
    "M228 262 C222 316 216 400 212 470 L182 473",
    # ١٠ الرجل اليمين + القدم
    "M284 262 C290 316 296 400 300 470 L330 473",
]

def build(out_dir):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
    import chalkstyle
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in PATHS]
    path = os.path.join(out_dir, "person-pointing.svg")
    open(path, "w", encoding="utf-8").write(chalkstyle.document(shapes))
    return path, len(PATHS)

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
