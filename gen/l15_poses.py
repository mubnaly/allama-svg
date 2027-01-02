# -*- coding: utf-8 -*-
"""الخمس أوضاع في المستوى ١.٥ — من نفس الهيكل والنِسَب."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "app"))
import l15lib as L
import chalkstyle

# الهيكل الأساسي (زي الواقفة)
NECK_L, NECK_R = (248, 124), (265, 124)
NL, NR = (247, 138), (267, 139)
SH_L, SH_R = (209, 147), (303, 157)
WA_L, WA_R = (228, 215), (284, 222)
HI_L, HI_R = (217, 253), (295, 242)
CROTCH = (256, 258)


def base_body(p, hip_l=HI_L, hip_r=HI_R, crotch=CROTCH,
              sh_l=SH_L, sh_r=SH_R, wa_l=WA_L, wa_r=WA_R,
              nl=NL, nr=NR):
    p += L.head()
    p += ["M%s %s L%s %s" % (NECK_L[0], NECK_L[1], nl[0], nl[1]),
          "M%s %s L%s %s" % (NECK_R[0], NECK_R[1], nr[0], nr[1])]
    p.append(L.torso(nl, nr, sh_l, sh_r, wa_l, wa_r, hip_l, hip_r, crotch))
    p.append(L.collar(nl, nr, (256, 156)))
    p.append(L.hem((hip_l[0] + 6, hip_l[1] - 1), (hip_r[0] - 5, hip_r[1] + 1)))


def legs(p, hip_l=HI_L, hip_r=HI_R, crotch=CROTCH,
         knee_l=(222, 350), knee_r=(298, 350),
         ank_l=(225, 448), ank_r=(295, 448)):
    p.append(L.limb([hip_l, knee_l, ank_l], [14, 12, 11], 0.12))
    p.append(L.limb([hip_r, knee_r, ank_r], [14, 12, 11], 0.12))
    p.append("M%s %s L%s %s" % (crotch[0] - 2, crotch[1] + 2,
                                 crotch[0] - 2, crotch[1] + 20))
    p.append("M%s %s C%s %s %s %s %s %s" % (
        knee_l[0] - 12, knee_l[1] + 2, knee_l[0] - 8, knee_l[1] - 3,
        knee_l[0] - 3, knee_l[1] - 3, knee_l[0], knee_l[1] + 1))  # كسرة ركبة
    p.append("M%s %s L%s %s" % (ank_l[0] - 9, ank_l[1] - 5, ank_l[0] + 9, ank_l[1] - 4))
    p.append("M%s %s L%s %s" % (ank_r[0] - 9, ank_r[1] - 4, ank_r[0] + 9, ank_r[1] - 5))
    p += L.shoe(ank_l[0] + 1, ank_l[1] + 1, dx=-5)
    p += L.shoe(ank_r[0] - 1, ank_r[1] + 1, dx=4)


# ── ١. بتشاور ─────────────────────────────────────────────────────────
def pointing():
    p = []
    base_body(p)
    p.append(L.limb([SH_L, (191, 205), (194, 248)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (184, 205, 198, 205))
    p += L.hand(194, 248, dy=16)
    p.append(L.limb([SH_R, (330, 180), (370, 158)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (323, 174, 337, 186))
    p += L.hand(374, 156, dx=8, dy=-6, w=7)
    p.append("M%s %s L%s %s" % (382, 152, 402, 145))     # صباع بيشاور
    legs(p)
    return p


# ── ٢. بيمسك ──────────────────────────────────────────────────────────
def holding():
    p = []
    base_body(p)
    p.append(L.limb([SH_L, (199, 214), (250, 248)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (193, 220, 205, 208))
    p += L.hand(250, 248, dx=10, dy=2, w=7)
    p.append(L.limb([SH_R, (312, 214), (300, 248)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (305, 211, 319, 217))
    p += L.hand(300, 248, dx=-10, dy=2, w=7)
    legs(p)
    return p


# ── ٣. بيفكر (إيده على دقنه) ──────────────────────────────────────────
def thinking():
    p = []
    base_body(p)
    p.append(L.limb([SH_R, (306, 226), (278, 152)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (299, 228, 313, 223))
    p += L.hand(276, 150, dx=-5, dy=-9, w=7)
    p.append(L.limb([SH_L, (192, 206), (198, 246)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (184, 205, 198, 205))
    p += L.hand(198, 246, dy=16)
    legs(p)
    return p


# ── ٤. على التليفون ───────────────────────────────────────────────────
def on_phone():
    p = []
    base_body(p)
    p.append(L.limb([SH_R, (324, 208), (288, 126)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (317, 211, 331, 205))
    p += L.hand(286, 122, dx=-2, dy=-11, w=7)
    p.append(L.limb([SH_L, (192, 206), (198, 246)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (184, 205, 198, 205))
    p += L.hand(198, 246, dy=16)
    legs(p)
    return p


# ── ٥. قاعد على سكري ─────────────────────────────────────────────────
def seated():
    p = []
    HL, HR = (222, 292), (288, 284)
    base_body(p, hip_l=HL, hip_r=HR, crotch=(256, 296),
              sh_l=(207, 168), sh_r=(299, 178), wa_l=(226, 232),
              wa_r=(282, 240), nl=(247, 158), nr=(267, 159))
    # فخد ورجل: ٣/٤ — الفخد رايح يمين-قدام والقصبة نازلة
    p.append(L.limb([HL, (300, 320), (296, 440)], [15, 13, 11], 0.12))
    p.append(L.limb([HR, (340, 314), (342, 432)], [15, 13, 11], 0.12))
    p.append("M%s %s L%s %s" % (296, 420, 314, 421))     # طرف بنطلون
    p.append("M%s %s L%s %s" % (342, 412, 360, 413))
    p += L.shoe(300, 441, w=12, dx=-4, sole=False)
    p += L.shoe(344, 433, w=12, dx=2, sole=False)
    # دراعات: الشمال على الفخد، اليمين مرتاحة
    p.append(L.limb([(207, 168), (198, 226), (240, 272)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (190, 230, 206, 222))
    p += L.hand(240, 272, dx=14, dy=6, w=7)
    p.append(L.limb([(299, 178), (316, 226), (330, 268)], [10, 8, 7], 0.12))
    p.append("M%s %s L%s %s" % (311, 231, 325, 225))
    p += L.hand(330, 268, dx=4, dy=14, w=7)
    # السكري
    p.append("M%s %s L%s %s" % (204, 302, 298, 292))
    p.append("M%s %s L%s %s" % (214, 300, 210, 462))
    p.append("M%s %s L%s %s" % (292, 290, 298, 458))
    return p


POSES = {
    "person-pointing-l15": pointing,
    "person-holding-l15": holding,
    "person-thinking-l15": thinking,
    "person-on-phone-l15": on_phone,
    "person-seated-l15": seated,
}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "../data/svg"
    for name, fn in POSES.items():
        path, n = L.write(out, name, fn())
        print("%-26s %2d مسار" % (name, n))
