# -*- coding: utf-8 -*-
"""person.py — شخصية واقفة، وقفة محايدة، جزء واحد، إحداثيات من عندنا.

مفيش تتبع ولا نسخ: كل نقطة مكتوبة هنا. خط واحد موحّد (عائلة `character`)،
الارتكاز عند القدمين، والمقاس الحقيقي ١٧٠ سم.
"""

# الإحداثيات على كانفس ٥١٢ — القدمين على y=470
CX = 256
HEAD_R = 33
HEAD_CY = 104
SHOULDER_Y = 158
HIP_Y = 262
KNEE_Y = 372
FOOT_Y = 470


def paths():
    """قائمة `d` — كل واحدة مسار مستقل. ١١ مسار."""
    out = []
    # ١) الراس
    out.append("M%d %d a%d %d 0 1 0 %d 0 a%d %d 0 1 0 %d 0"
               % (CX - HEAD_R, HEAD_CY, HEAD_R, HEAD_R, 2 * HEAD_R, HEAD_R, HEAD_R, -2 * HEAD_R))
    # ٢) الرقبة
    out.append("M%d %d L%d %d" % (CX, HEAD_CY + HEAD_R - 2, CX, SHOULDER_Y))
    # ٣) الجسم — كتفين مدوّرين وجانبين بيكلّوا للوسط
    out.append("M%d %d C%d %d %d %d %d %d L%d %d L%d %d Z"
               % (CX - 44, SHOULDER_Y, CX - 44, SHOULDER_Y - 10,
                  CX + 44, SHOULDER_Y - 10, CX + 44, SHOULDER_Y,
                  CX + 36, HIP_Y, CX - 36, HIP_Y))
    # ٤) الإيد الشمال + الكف
    out.append("M%d %d C%d %d %d %d %d %d"
               % (CX - 44, SHOULDER_Y + 6, CX - 62, 196, CX - 64, 240, CX - 58, 276))
    out.append("M%d %d a7 7 0 1 0 14 0 a7 7 0 1 0 -14 0" % (CX - 65, 284))
    # ٥) الإيد اليمين + الكف
    out.append("M%d %d C%d %d %d %d %d %d"
               % (CX + 44, SHOULDER_Y + 6, CX + 62, 196, CX + 64, 240, CX + 58, 276))
    out.append("M%d %d a7 7 0 1 0 14 0 a7 7 0 1 0 -14 0" % (CX + 51, 284))
    # ٦) الرجل الشمال
    out.append("M%d %d C%d %d %d %d %d %d"
               % (CX - 28, HIP_Y, CX - 34, 316, CX - 40, 400, CX - 44, FOOT_Y))
    # ٧) الرجل اليمين
    out.append("M%d %d C%d %d %d %d %d %d"
               % (CX + 28, HIP_Y, CX + 34, 316, CX + 40, 400, CX + 44, FOOT_Y))
    # ٨) القدم الشمال
    out.append("M%d %d L%d %d" % (CX - 44, FOOT_Y, CX - 74, FOOT_Y + 3))
    # ٩) القدم اليمين
    out.append("M%d %d L%d %d" % (CX + 44, FOOT_Y, CX + 74, FOOT_Y + 3))
    return out


def svg(size=512, stroke=4.0):
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
    import chalkstyle
    shapes = []
    for d in paths():
        shapes.append('<path d="%s" fill="none" class="s1" stroke-width="%s" '
                      'stroke-linecap="round" stroke-linejoin="round"/>' % (d, stroke))
    return chalkstyle.document(shapes, size=size)


if __name__ == "__main__":
    import json, os
    out = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(out)
    p = os.path.join(root, "data", "svg", "person-standing.svg")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(svg())
    print("كتبت", p, "|", len(paths()), "مسار")
