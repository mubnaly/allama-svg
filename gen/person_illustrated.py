# -*- coding: utf-8 -*-
"""شخصية واقفة — المستوى التاني (رسمة، مش أيقونة).

منظر قدام مع راس ٣/٤ (أنف على اليمين) — المنظر القدام بيقرا صح في الرسم بالخط،
والراس ٣/٤ بيدي خط الفك والأنف اللي طلبهم محمد بدل النقط.

الجسم معرّف كـ**نص عرض عند كل ارتفاع** — النِسَب مضمونة بالبناء:
الطول ٤٠٠ (٧٠→٤٧٠) · الراس ٥٦ · الكتف ١٣٦ · الكوع ٢٣٦ · الرسغ ٣٠٠ ·
الوسط ٢١٥ · الحجر ٢٤٨ · الركبة ٣٤٤ · الكاحل ٤٥٢ · عرض الكتف ١٢٤ (٣× عرض الوسط).

التظليل: خطوط متوازية على النص الشمال (الضوء من اليمين). لون واحد (class s1).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "app"))
import hatchlib as H
import chalkstyle

STROKE = 4
CX = 256

# (y, نص العرض) — الجسم كامل
TORSO_W = [(136, 46), (142, 58), (152, 58), (175, 54), (200, 46), (215, 40), (232, 44), (248, 48)]
# (y, x_يسار, x_يمين) لكل رجل
LEG_L = [(248, 210, 250), (270, 211, 250), (320, 212, 249), (344, 213, 249),
         (370, 214, 248), (410, 215, 247), (452, 216, 246)]
LEG_R = [(248, 262, 302), (270, 262, 301), (320, 263, 300), (344, 263, 299),
         (370, 264, 298), (410, 265, 297), (452, 266, 296)]
ARM_L = [(138, 176, 196), (170, 174, 192), (210, 174, 192), (236, 176, 194),
         (270, 180, 196), (300, 184, 200)]
ARM_R = [(138, 316, 336), (170, 320, 338), (210, 320, 338), (236, 318, 336),
         (270, 316, 332), (300, 312, 328)]
# الراس ٣/٤: قحف + أنف على اليمين + فك
HEAD = [(256, 64), (274, 66), (286, 75), (290, 88), (288, 99), (294, 105),
        (288, 109), (289, 113), (284, 118), (280, 125), (266, 130), (251, 128),
        (238, 121), (229, 110), (227, 95), (232, 80), (243, 68)]


def poly_lr(rows):
    right = [(xr, y) for (y, xl, xr) in rows]
    left = [(xl, y) for (y, xl, xr) in rows][::-1]
    return right + left


def poly_sym(rows):
    right = [(CX + h, y) for (y, h) in rows]
    left = [(CX - h, y) for (y, h) in rows][::-1]
    return right + left


TORSO = poly_sym(TORSO_W)


def build_paths():
    p = []
    # ── الراس والوش ────────────────────────────────────────────────────
    p.append(H.smooth_path(HEAD, tension=0.55))
    p.append("M286 100 C282 100 280 103 281 106")      # فتحة الأنف
    p.append("M266 108 C270 106 274 108 276 112")      # خط الفك اليمين
    p.append("M238 114 L254 127")                      # خط الفك الشمال
    p.append("M244 96 C248 92 252 94 252 100")         # الودن الشمال
    p.append("M236 84 C244 74 256 70 268 72")          # خط الشعر
    p.append("M232 96 C234 86 242 78 252 76")
    # ── الرقبة ─────────────────────────────────────────────────────────
    p.append("M244 126 L246 140")
    p.append("M268 126 L266 140")
    # ── الجسم ──────────────────────────────────────────────────────────
    p.append(H.smooth_path(TORSO, tension=0.2))
    # ── الهدوم: ياقة + محبس + زراير + جيب + حزام ───────────────────────
    p.append("M246 140 L256 154 L266 140")     # الياقة
    p.append("M256 154 L256 246")              # المحبس
    p.append("M252 172 L260 172")
    p.append("M252 196 L260 196")
    p.append("M252 220 L260 220")
    p.append("M212 186 L228 188")              # جيب
    p.append("M198 140 L192 152")              # خط الكتف الشمال
    p.append("M314 140 L320 152")              # خط الكتف اليمين
    p.append("M212 244 L300 244")              # الحزام
    # ── الدراعين ───────────────────────────────────────────────────────
    p.append(H.smooth_path(poly_lr(ARM_L), tension=0.2))
    p.append(H.smooth_path(poly_lr(ARM_R), tension=0.2))
    p.append("M176 232 L194 234")              # طيّة الكم الشمال
    p.append("M318 232 L336 234")              # طيّة الكم اليمين
    # ── الكفين والصوابع ────────────────────────────────────────────────
    for x0 in (184, 320):
        p.append("M%d 300 L%d 300 L%d 314 L%d 314 Z" % (x0 - 8, x0 + 8, x0 + 6, x0 - 6))
        p.append("M%d 314 L%d 330" % (x0 - 5, x0 - 6))
        p.append("M%d 314 L%d 332" % (x0 - 2, x0 - 2))
        p.append("M%d 314 L%d 332" % (x0 + 2, x0 + 3))
        p.append("M%d 314 L%d 328" % (x0 + 5, x0 + 7))
        p.append("M%d 302 L%d 308" % (x0 - 8, x0 - 11))   # الإبهام
    # ── الرجلين ────────────────────────────────────────────────────────
    p.append(H.smooth_path(poly_lr(LEG_L), tension=0.2))
    p.append(H.smooth_path(poly_lr(LEG_R), tension=0.2))
    p.append("M252 250 C256 262 256 268 256 276")      # خط بين الرجلين
    p.append("M216 340 L248 342")     # كسرة الركبة الشمال
    p.append("M264 340 L296 342")     # كسرة الركبة اليمين
    p.append("M216 444 L246 444")     # طيّة الكاحل الشمال
    p.append("M266 444 L296 444")     # طيّة الكاحل اليمين
    # ── الجزمة ─────────────────────────────────────────────────────────
    p.append("M214 452 L246 452 L250 470 L204 470 Z")
    p.append("M266 452 L296 452 L306 470 L262 470 Z")
    # ── التظليل: النص الشمال (الضوء من اليمين) ─────────────────────────
    p += H.hatch_poly(TORSO, angle=42, spacing=10, frac=0.42, max_len=8, gap=7)
    p += H.hatch_poly(poly_lr(LEG_L), angle=42, spacing=11, frac=0.4, max_len=8, gap=7)
    p += H.hatch_poly(poly_lr(ARM_L), angle=42, spacing=10, frac=0.7, max_len=7, gap=7)
    p += H.hatch_poly(HEAD, angle=50, spacing=10, frac=0.26, max_len=6, gap=6)
    return p


def build(out_dir):
    paths = build_paths()
    shapes = ['<path d="%s" fill="none" class="s1" stroke-width="%.1f" '
              'stroke-linecap="round" stroke-linejoin="round"/>' % (d, STROKE)
              for d in paths]
    path = os.path.join(out_dir, "person-standing-illustration.svg")
    open(path, "w", encoding="utf-8").write(chalkstyle.document(shapes))
    return path, len(paths)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    p, n = build(out)
    print("كتبت %s — %d مسار" % (p, n))
