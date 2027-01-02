# -*- coding: utf-8 -*-
"""describe.py — وصف مكتوب → رسمة من مكتبتنا، من غير أي موديل.

الطريقة: تطبيع عربي → توكينز → مطابقة مع name_ar/name_en/tags_ar في الفهرس.
مفيش توليد حر: إحنا بنختار أقرب رسمة موجودة، وبنرفض لو المطابقة ضعيفة.

**قاعدة الاسم الأساسي (مهمة):** «أقرب رسمة» مش «أي رسمة». الاسم الأساسي في الوصف
(أول كلمة معتبرة) لازم يكون موجود في **اسم الأصل** أو من نفس مجموعة مرادفاته
(زي: شخص/راجل/ست/ولد/طالب/معلم… كلهم مجموعة «إنسان»). لو مش موجود → **رفض**،
وبنرجّع أقرب ٣ مرشحين بأسمائهم عشان اللي بيستخدم الزر يختار بنفسه.
**الوسوم مش بتأهّل:** بترتّب المرشح المؤهّل بس. «كرسي خشبي» ترفض لأن مفيش أصل اسمه كرسي،
حتى لو «كرسي» مكتوبة في وسوم شخصية قاعدة.
من غير القاعدة دي: «إيد بتشاور» كانت بترجع «شخصية بتشاور»، و«لابتوب» كانت بترجع «كتاب» — والرد يقول `ok: true`.
"""
import json, os, re, sys

TASHKEEL = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u06D6-\u06ED]")
NORM = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ئ": "ي",
                      "ؤ": "و", "ة": "ه", "ـ": ""})
STOP = set("في من علي على عن مع الي اللي هو هي بي با فيه فيها الى إلى عند بين "
            "عليه عليها اللي زي كده كذلك ايضا أيضا لكن بس ثم قد كان كانت".split())
# كلمات إنجليزية وظيفية — مش عناصر، وبتعمل مطابقات وهمية
STOP |= set("the a an at with his her their on of to and or in for by from "
            "is are was were be as one two three this that these those".split())


def norm(s):
    s = TASHKEEL.sub("", s or "").translate(NORM)
    return re.sub(r"[^\w\u0600-\u06FF]+", " ", s.lower()).strip()


def toks(s, vocab=None, strip=True):
    """توكينز. لو فيه `vocab`، بنفكّ حرف العطف/الجر الملتصق بس لو الباقي كلمة معروفة."""
    out = []
    for t in norm(s).split():
        if not t or t in STOP or len(t) <= 1:
            continue
        if strip and len(t) > 3 and t[0] in "وفبلك":
            cand = t[1:]
            # «وكأس» → كأس لو «كأس» في القاموس · «فضاء» تفضل فضاء
            if cand not in STOP and len(cand) > 1 and (vocab is None or cand in vocab):
                t = cand
        out.append(t)
    return out


# مجموعات مرادفات: الاسم الأساسي بيتطابق لو هو والكلمة في الأصل من نفس المجموعة
SYN = [
    {"شخص", "شخصية", "راجل", "ست", "امرأة", "ولد", "بنت", "طالب", "معلم", "مدرس",
     "دكتور", "عالم", "باحث", "طفل", "موظف", "شاب",
     "person", "man", "woman", "boy", "girl", "student", "teacher", "doctor",
     "scientist", "researcher", "child", "worker"},
]


def _syn_group(tok):
    for i, g in enumerate(SYN):
        if tok in g:
            return i
    return None


def _entry_words(entry):
    w = set()
    for f in ("name_ar", "name_en"):
        w |= set(toks(entry.get(f) or ""))
    for t in (entry.get("tags_ar") or []) + (entry.get("tags_en") or []):
        w |= set(toks(t))
    return w


def head_matches(head, entry):
    """المؤهِّل الوحيد: الاسم أو مجموعة المرادفات.

    الوسوم **مش** بتأهّل حد — بتزوّد نتيجته بس لو كان مؤهّل بالاسم أصلًا.
    «كرسي» مش أصل عندنا، فـ«كرسي خشبي» ترفض حتى لو شخصية قاعدة على كرسي.
    """
    if not head:
        return True
    words = (set(toks(entry.get("name_ar") or "")) | set(toks(entry.get("name_en") or "")))
    if head in words:
        return True
    if any(len(w) > 3 and len(head) > 3 and (w in head or head in w) for w in words):
        return True
    g = _syn_group(head)
    if g is not None:
        return any(_syn_group(w) == g for w in words)
    return False


class LibraryMissing(Exception):
    """الفهرس المحلي مش موجود — السيرفر بيحوّلها لرد JSON مش 502."""


def load_index(data_dir):
    p = os.path.join(data_dir, "index.json")
    if not os.path.exists(p):
        raise LibraryMissing("مفيش فهرس محلي: %s — انسخ data/ مع النشر" % p)
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    return d["assets"] if isinstance(d, dict) else d


def svg_path(data_dir, aid):
    for rel in ("svg/%s.svg" % aid, "%s.svg" % aid):
        p = os.path.join(data_dir, rel)
        if os.path.exists(p):
            return p
    return None


def score(entry, qt):
    """٣ للاسم، ٢ للوسم، ١ للمجموعة. مطابقة كلمة كاملة أو جزئية من ٤ حروف."""
    s, why = 0, []
    name_t = set(toks(entry.get("name_ar", "")) + toks(entry.get("name_en", "")))
    tags_t = set()
    for t in entry.get("tags_ar", []) or []:
        tags_t |= set(toks(t))
    grp_t = set(toks(entry.get("group", "")))
    for q in qt:
        if q in name_t or any(q in n or n in q for n in name_t if len(n) > 3 and len(q) > 3):
            s += 3; why.append("اسم:" + q)
        elif q in tags_t or any(q in t or t in q for t in tags_t if len(t) > 3 and len(q) > 3):
            s += 2; why.append("وسم:" + q)
        elif q in grp_t:
            s += 1; why.append("مجموعة:" + q)
    return s, why


def describe(text, data_dir, min_score=2, kind="line-icon"):
    """بيرجع {ok, id, name_ar, name_en, svg, score, why, suggestions[]}"""
    out = {"ok": False, "reason": None, "id": None, "name_ar": None, "name_en": None,
           "svg": None, "score": 0, "why": [], "suggestions": []}
    if not toks(text):
        out["reason"] = "وصف فاضي"
        return out
    try:
        index = load_index(data_dir)
    except LibraryMissing as e:
        out["reason"] = str(e)
        out["reason_code"] = "library_missing"
        return out
    # قاموس المفردات: بيمنع فكّ حرف الجر لو الباقي مش كلمة معروفة
    # («لابتوب» تفضل لابتوب، مش «ابتوب»)
    vocab = set()
    for e in index:
        for f in ("name_ar", "name_en"):
            vocab |= set(toks(e.get(f) or "", strip=False))
        for t in (e.get("tags_ar") or []) + (e.get("tags_en") or []):
            vocab |= set(toks(t, strip=False))
    qt = toks(text, vocab)
    if not qt:
        out["reason"] = "وصف فاضي"
        return out
    ranked = []
    for e in index:
        s, why = score(e, qt)
        if s:
            ranked.append((s, e, why))
    ranked.sort(key=lambda x: -x[0])
    out["suggestions"] = [{"id": e["id"], "name_ar": e.get("name_ar"),
                           "name_en": e.get("name_en"), "score": s}
                          for s, e, _ in ranked[:3]]
    if not ranked or ranked[0][0] < min_score:
        out["reason"] = "مفيش مطابقة كافية (أعلى نتيجة %s من %s)" % (
            ranked[0][0] if ranked else 0, min_score)
        return out
    head = qt[0]
    ok_ranked = [(sc, en, wy) for sc, en, wy in ranked if head_matches(head, en)]
    if not ok_ranked:
        out["reason"] = ("الاسم الأساسي «%s» مش موجود في أقرب أصل — مش هستبدله بأصل تاني"
                         % head)
        out["reason_code"] = "head_noun_missing"
        out["head"] = head
        return out
    s, e, why = ok_ranked[0]
    p = svg_path(data_dir, e["id"])
    if not p:
        out["reason"] = "الرسمة مش موجودة على الديسك: " + e["id"]
        return out
    out.update(ok=True, id=e["id"], name_ar=e.get("name_ar"),
               name_en=e.get("name_en"), svg=open(p, encoding="utf-8").read(),
               score=s, why=why)
    return out


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else "/workspace/svgproj/out"
    for t in sys.argv[2:]:
        r = describe(t, d)
        print("%-28s -> %-5s %-22s score=%s %s" % (
            t, r["ok"], r["name_ar"] or r["reason"], r["score"],
            [x["name_ar"] for x in r["suggestions"]]))
