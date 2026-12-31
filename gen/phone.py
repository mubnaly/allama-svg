# -*- coding: utf-8 -*-
"""تليفون — أصل مستقل (تليفون على المكتب). عائلة object: سُمك ٤ على ٥١٢."""
import os

STROKE = 4
PATHS = [
    # الجسم
    "M232 360 L280 360 C285 360 288 363 288 368 L288 462 C288 467 285 470 280 470 "
    "L232 470 C227 470 224 467 224 462 L224 368 C224 363 227 360 232 360 Z",
    # الشاشة
    "M234 374 L278 374 L278 446 L234 446 Z",
    # زرار تحت الشاشة
    "M246 457 L266 457",
]

def build(out_dir):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
    import chalkstyle
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in PATHS]
    path = os.path.join(out_dir, "phone.svg")
    open(path, "w", encoding="utf-8").write(chalkstyle.document(shapes))
    return path, len(PATHS)

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
