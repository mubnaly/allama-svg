# -*- coding: utf-8 -*-
"""vs_schema.py — تحقق سجلات vs-extract قبل أي تخزين.

سكيما v3: ١٥ حقل إلزامي + حقلين مساعدين (proportions, prompt_en).
بوابة «الوصف كفاية؟» ٦ أسئلة — اللي ينفع يتفحص بالكود بيتفحص هنا،
واللي محتاج عين (سؤال ١) بيترجع `manual: True` مش `pass: True`.
"""
import re

REQUIRED = ["id", "topic", "subject_count", "role", "framing", "pose", "clothing",
            "hands", "props", "expression", "orientation", "background",
            "line_weight", "shading", "palette"]
OPTIONAL = ["proportions", "prompt_en", "distinctive", "verdict"]
FAMILIES = {"character": 8, "portrait": 12, "object": 16, "foreground": 18}


def _txt(v):
    if isinstance(v, (list, tuple)):
        return " ".join(str(x) for x in v)
    return str(v or "")


def family_of(line_weight):
    try:
        w = float(line_weight)
    except Exception:
        return None
    return min(FAMILIES.items(), key=lambda kv: abs(kv[1] - w))[0]


def check(rec):
    """بيرجع {ok, missing[], points[{n, name, pass|None, value, why}]}"""
    pts = []

    def add(n, name, ok, value, why=""):
        pts.append({"n": n, "name": name, "pass": ok, "value": value, "why": why})

    missing = [k for k in REQUIRED if k not in rec or rec[k] in (None, "", [], {})]
    add(0, "١٥ حقل موجودين", not missing, "%d/15" % (len(REQUIRED) - len(missing)),
        ("ناقص: " + ", ".join(missing)) if missing else "")

    # ٢) كل حقل رقمي فيه رقم
    nums = []
    if not isinstance(rec.get("subject_count"), int) or rec.get("subject_count", 0) < 1:
        nums.append("subject_count مش رقم صحيح")
    pal = rec.get("palette")
    if not isinstance(pal, list) or not pal:
        nums.append("palette مش ليستة ألوان")
    if not re.search(r"\d", _txt(rec.get("proportions"))):
        nums.append("proportions بلا رقم (عدد الرؤوس)")
    if not isinstance(rec.get("line_weight"), (int, float)):
        nums.append("line_weight مش رقم")
    add(2, "أرقام في كل حقل رقمي", not nums,
        "subject=%s · colors=%s · lw=%s" % (rec.get("subject_count"),
                                            len(pal) if isinstance(pal, list) else "—",
                                            rec.get("line_weight")),
        "؛ ".join(nums))

    # ٣) الإيد: حركة ومسك، والإبهام مفصول
    h = _txt(rec.get("hands")).lower()
    no_hands = any(w in h for w in ("none visible", "no hands", "مفيش إيد", "لا توجد أيدي"))
    thumb = "thumb" in h or "إبهام" in h
    neg_thumb = any(w in h for w in ("thumb not", "no thumb", "إبهام غير"))
    grip = any(w in h for w in ("grip", "fist", "wrap", "closed", "curled", "around",
                                "holds", "holding", "قبضة", "مقفول"))
    holds = any(w in h for w in ("grip", "hold", "wrap", "around", "fist", "carrying",
                                 "قبضة", "ماسك"))
    if no_hands:
        add(3, "إيد بحركة ومسك + إبهام مفصول", True, "مفيش إيد في الرسمة — مش منطبق", "")
    else:
        ok3 = thumb and not neg_thumb and (grip or not holds)
        add(3, "إيد بحركة ومسك + إبهام مفصول", ok3,
            "thumb=%s · مسك=%s" % (thumb, "بيمسك" if holds else "مش بيمسك حاجة")
            + (" · الإبهام مش مفصول" if neg_thumb else ""),
            "" if ok3 else "ناقص: " + ", ".join(
                x for x, ok in (("الإبهام", thumb and not neg_thumb),
                                ("المسك", grip or not holds)) if not ok))

    # ٤) التعبير بحركة الوش
    e = _txt(rec.get("expression")).lower()
    no_face = any(w in e for w in ("not applicable", "no face", "بدون وش", "مفيش وش"))
    groups = {
        "حواجب": ("eyebrow", "brow", "حواجب"),
        "عين": ("eye", "eyes", "pupil", "عين"),
        "بق": ("mouth", "smile", "frown", "lips", "بق", "ابتسام"),
    }
    parts = [g for g, ws in groups.items() if any(w in e for w in ws)]
    if no_face:
        add(4, "التعبير بحركة الوش", True, "مفيش وش في الرسمة — مش منطبق", "")
    else:
        add(4, "التعبير بحركة الوش", len(parts) >= 2, " · ".join(parts) or "مفيش",
            "" if len(parts) >= 2 else "ناقص: " + ", ".join(
                g for g in groups if g not in parts))

    # ٥) الاتجاه بجهة الكادر
    o = _txt(rec.get("orientation")).lower()
    frame_ref = any(w in o for w in ("viewer", "frame", "الكادر", "المشاهد"))
    add(5, "الاتجاه بجهة الكادر", frame_ref, o[:60] or "فاضي",
        "" if frame_ref else "الاتجاه مش مربوط بجهة الكادر")

    # ٦) الممنوعات
    f = _txt(rec.get("forbidden")).lower()
    have = [w for w in ("text", "gradient", "shadow", "نص", "تدرج", "ظل") if w in f]
    add(6, "الممنوعات مكتوبة", len(have) >= 2, " · ".join(have) or "مفيش",
        "" if len(have) >= 2 else "الممنوعات ناقصة")

    fam = family_of(rec.get("line_weight"))
    pts.append({"n": 7, "name": "سُمك الخط → عائلة", "pass": fam is not None,
                "value": "%s (المقاس %s · الرسمي %s)" % (
                    fam, rec.get("line_weight"), FAMILIES.get(fam)),
                "why": "" if not fam or float(rec.get("line_weight") or 0) == FAMILIES.get(fam)
                else "المقاس مش مطابق للرقم الرسمي — هيتوحّد عند التوليد"})

    hard = [p for p in pts if p["pass"] is False]
    return {"ok": not hard and not missing, "id": rec.get("id"), "missing": missing,
            "family": fam, "points": pts,
            "manual": [{"n": 1, "name": "مولد ما شافش الصورة يرسمها من الوصف؟",
                        "pass": None, "why": "محتاج عين — مش بيتفحص بالكود"}]}
