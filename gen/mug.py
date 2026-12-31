# -*- coding: utf-8 -*-
"""كوباية — أصل مستقل للمشاهد اللي فيها كوباية على المكتب.

الكوباية اللي في إيد الشخصية جوه `person-holding`؛ دي نسخة قائمة لوحدها.
عائلة object: سُمك ٨ على ١٠٢٤ (يعني ٤ على ٥١٢) — نفس عائلة `desk`.
"""
import os

STROKE = 4
PATHS = [
    # جسم الكوباية — أوسع شوية من فوق
    "M218 372 L294 372 C297 372 299 375 299 378 L294 462 C293 468 288 471 282 471 "
    "L230 471 C224 471 219 468 218 462 L213 378 C213 375 215 372 218 372 Z",
    # المقبض
    "M299 392 C324 392 324 442 299 442",
]

def build(out_dir):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
    import chalkstyle
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in PATHS]
    path = os.path.join(out_dir, "mug.svg")
    open(path, "w", encoding="utf-8").write(chalkstyle.document(shapes))
    return path, len(PATHS)

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
