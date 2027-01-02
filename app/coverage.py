# -*- coding: utf-8 -*-
"""قياس تغطية العناصر: من كل العناصر المسمّاة في مجموعة أوصاف، كام واحد عندنا؟

المنهج: قاموس عناصر ثابت (تحت). كل عنصر له صيغ عربي/إنجليزي، وله أصل واحد أو
أكتر في المكتبة بيمثّله، أو None لو مش عندنا حاجة تمثّله. النسبة = العناصر
المغطاة ÷ إجمالي العناصر المسمّاة.

القياس ده مش بيسأل «الوصف اتغطى كله؟» — بيسأل «كام عنصر من اللي الوصف سمّاه
عندنا؟». الفرق مهم: وصف بيسمّي ٤ عناصر وعندنا ٣ منهم = ٧٥٪، مش صفر.
"""
import re, json, collections

# عنصر → (صيغ، أصل في المكتبة أو None)
ELEMENTS = {
    # أشخاص وأدوار
    "person":      (["شخص", "شخصية", "راجل", "ست", "امرأة", "معلم", "دكتور", "عالم", "باحث", "طالب", "طلبة",
                     "man", "woman", "person", "people", "teacher", "doctor", "scientist", "researcher", "student"],
                    "person-standing"),
    "lab-coat":    (["بالطو", "معطف", "lab coat"], "clr_labcoat"),
    # أشياء
    "mug":         (["كوباية", "كوب", "فنجان", "mug", "cup"], "mug"),
    "desk":        (["مكتب", "طاولة", "desk", "table"], "desk"),
    "chair":       (["كرسي", "chair"], None),
    "phone":       (["تليفون", "هاتف", "موبايل", "phone", "call"], "phone"),
    "laptop":      (["لابتوب", "كمبيوتر", "laptop", "computer"], "clr_laptop"),
    "folder":      (["ملف", "folder"], "folder"),
    "chalkboard":  (["سبورة", "لوح", "board", "chalkboard"], "chalkboard"),
    "test-tube":   (["أنبوبة", "test tube"], "test-tube"),
    "flask":       (["دورق", "flask"], "laboratory-flask"),
    "chart":       (["رسم بياني", "محاور", "graph", "chart", "axes"], "axes"),
    "notebook":    (["دفتر", "notebook"], "book"),
    "head":        (["بورتريه", "وش", "راس", "portrait", "head and shoulders", "close-up"], None),
    "ledge":       (["حافة", "سور", "ledge", "wall"], None),
    "fist":        (["قبضة", "fist"], None),
    "hand":        (["إيد", "كف", "يد", "hand"], "clr_hand"),
    "showing":     (["بيوري", "بيقدم", "showing", "handing"], None),
    "lab":         (["معمل", "lab"], None),
    # trc_classroom صورة فصل بجد (مترسّمة) — مش تصنيف، ده أصل بيمثّل العنصر
    "classroom":   (["فصل دراسي", "classroom"], "trc_classroom"),
    # أوضاع وعلاقات
    "standing":    (["واقف", "واقفة", "standing"], "person-standing"),
    "seated":      (["قاعد", "قاعدة", "جالس", "seated", "sitting"], "person-seated"),
    "walking":     (["ماشي", "بيمشي", "walking"], "clr_walking"),
    "pointing":    (["بيشاور", "يشاور", "بيشير", "pointing"], "person-pointing"),
    "waving":      (["بيحرك ايده", "بيلوّح", "waving"], None),
    "holding":     (["ماسك", "بيمسك", "شايل", "holding", "carrying"], "person-holding"),
    "leaning":     (["متسند", "leaning"], None),
    "thinking":    (["بيفكر", "تفكير", "thinking", "chin on"], "person-thinking"),
    "two-people":  (["اتنين", "two people"], "person-standing"),
}

AR_NORM = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي", "ؤ": "و", "ئ": "ي"})
PREFIX = ("ال", "بال", "وال", "فال", "كال", "لل", "و", "ب", "ل", "ك", "ف")


def norm(t):
    t = t.translate(AR_NORM).lower()
    return re.sub(r"[^\w\u0600-\u06ff]+", " ", t)


def _variants(w):
    yield w
    for p in PREFIX:
        if w.startswith(p) and len(w) - len(p) >= 3:
            yield w[len(p):]


def named(text):
    """العناصر المسمّاة في وصف، بترتيب ظهورها، بدون تكرار."""
    t = norm(text)
    words = t.split()
    normed = set()
    for w in words:
        normed.update(_variants(w))
    found = []
    for key, (forms, _asset) in ELEMENTS.items():
        for f in forms:
            f = norm(f).strip()
            hit = (f in normed) if " " not in f else (f in t)
            if hit:
                found.append(key)
                break
    return found


def measure(descriptions, index_path):
    idx = json.load(open(index_path, encoding="utf-8"))
    have = {a["id"] for a in idx["assets"]}
    total = covered = 0
    miss = collections.Counter()
    per = []
    for d in descriptions:
        keys = named(d)
        total += len(keys)
        cov = []
        for k in keys:
            asset = ELEMENTS[k][1]
            if asset and asset in have:
                covered += 1
                cov.append(k)
            else:
                miss[k] += 1
        per.append((d, keys, cov))
    return {"total": total, "covered": covered,
            "pct": round(100.0 * covered / total, 1) if total else 0.0,
            "missing": miss, "per": per}


def report(descriptions, index_path):
    r = measure(descriptions, index_path)
    print("إجمالي العناصر المسمّاة: %d | عندنا: %d | النسبة: %s%%" % (r["total"], r["covered"], r["pct"]))
    print("\nأعلى ٥ ناقصة:")
    for k, n in r["missing"].most_common(5):
        print("  %-12s %d" % (k, n))
    print()
    for d, keys, cov in r["per"]:
        print("%-44s %2d/%-2d  %s" % (d[:44], len(cov), len(keys), ",".join(k for k in keys if k not in cov)))
    return r


if __name__ == "__main__":
    import sys
    real = [json.loads(l)["topic"] for l in open("/downloads/vs-extract-samples-e27540cb.jsonl", encoding="utf-8")]
    planned = ["معلم واقف قدام سبورة", "دكتور بالبالطو وسماعة", "عالم في معمل بأنبوبة اختبار",
               "فصل دراسي فيه طلبة ومكتب", "طالب قاعد بيكتب في دفتر", "باحثة بتشرح على لوح",
               "راجل بيشاور على رسم بياني", "ست على التليفون", "اتنين بيتكلموا على مكتب",
               "شخص بيمسك كوباية"]
    report(real + planned, sys.argv[1] if len(sys.argv) > 1 else "data/index.json")
