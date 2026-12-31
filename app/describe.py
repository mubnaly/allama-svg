# -*- coding: utf-8 -*-
"""describe.py — وصف مكتوب → رسمة من مكتبتنا، من غير أي موديل.

الطريقة: تطبيع عربي → توكينز → مطابقة مع name_ar/name_en/tags_ar في الفهرس.
مفيش توليد حر: إحنا بنختار أقرب رسمة موجودة، وبنرفض لو المطابقة ضعيفة.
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


def toks(s, vocab=None):
    """توكينز. لو فيه `vocab`، بنفكّ حرف العطف/الجر الملتصق بس لو الباقي كلمة معروفة."""
    out = []
    for t in norm(s).split():
        if not t or t in STOP or len(t) <= 1:
            continue
        if len(t) > 3 and t[0] in "وفبلك":
            cand = t[1:]
            # «وكأس» → كأس لو «كأس» في القاموس · «فضاء» تفضل فضاء
            if cand not in STOP and len(cand) > 1 and (vocab is None or cand in vocab):
                t = cand
        out.append(t)
    return out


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
    qt = toks(text)
    out = {"ok": False, "reason": None, "id": None, "name_ar": None, "name_en": None,
           "svg": None, "score": 0, "why": [], "suggestions": []}
    if not qt:
        out["reason"] = "وصف فاضي"
        return out
    try:
        index = load_index(data_dir)
    except LibraryMissing as e:
        out["reason"] = str(e)
        out["reason_code"] = "library_missing"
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
    s, e, why = ranked[0]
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
