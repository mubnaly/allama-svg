# -*- coding: utf-8 -*-
"""plan.py — وصف → خطة تركيب، حتمية بالكامل.

نفس الوصف بيطلع نفس الخطة كل مرة: مفيش عشوائية، مفيش موديل، مفيش ترتيب
بيعتمد على قاموس بايثون.

القواعد:
- الأجزاء: مطابقة الوسوم/الأسماء، بحد أقصى `max_parts`، وكل جزء بيتاخد مرة.
- الترتيب: ترتيب الذكر في الوصف (الأول = الأيسر). لو مفيش، أبجدي بالمعرّف.
- التوزيع: أجزاء بنفس الارتفاع على خط أرضي واحد، متباعدة بالتساوي.
- الاتجاه: «يمين/شمال» بيقلب موضع الجزء اللي جنبه.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import describe as D
import compose as C

SIZE = 512
GROUND = 452          # خط الأرض
TOP = 96              # أعلى ما يوصله أي جزء
MAX_H = GROUND - TOP  # 356

RIGHT_WORDS = ("يمين", "right")
LEFT_WORDS = ("شمال", "left")
CONNECT = ("و", "مع", "جنب", "بجانب", "أمام", "قدام", "على", "and", "with")


def _order_in_text(desc, entries):
    """ترتيب الأجزاء بحسب أول ظهور لاسمها في الوصف (وإلا الأبجدي)."""
    low = D.norm(desc)
    out = []
    for e in entries:
        names = [D.norm(e.get("name_ar", "")), D.norm(e.get("name_en", ""))] + \
                [D.norm(t) for t in (e.get("tags_ar") or [])]
        pos = min([low.find(n) for n in names if n and low.find(n) >= 0] or [10 ** 6])
        out.append((pos, e["id"], e))
    out.sort(key=lambda x: (x[0], x[1]))
    return [e for _, _, e in out]


def plan(desc, data_dir, max_parts=4, min_score=2):
    qt = D.toks(desc)
    res = {"ok": False, "reason": None, "parts": [], "desc": desc}
    if not qt:
        res["reason"] = "وصف فاضي"
        return res
    try:
        index = D.load_index(data_dir)
    except D.LibraryMissing as e:
        res["reason"] = str(e)
        res["reason_code"] = "library_missing"
        return res

    # لكل كلمة في الوصف: أحسن جزء واحد بس (تعادل → الأبجدي)
    low = D.norm(desc)
    chosen = {}
    for q in qt:
        best = None
        for e in index:
            s, why = D.score(e, [q])
            if s < min_score:
                continue
            # التعادل: الجزء اللي بيغطي أكتر كلمات من الوصف بيكسب، وبعدها الأبجدي
            total = sum(D.score(e, [x])[0] for x in qt)
            key = (-s, -total, e["id"])
            if best is None or key < best[0]:
                best = (key, e, why)
        if not best:
            continue
        e, why = best[1], best[2]
        kind = "name" if any(w.startswith("اسم:") for w in why) else "tag"
        names = [D.norm(e.get("name_ar", "")), D.norm(e.get("name_en", ""))] + \
                [D.norm(t) for t in (e.get("tags_ar") or [])]
        pos = min([low.find(nm) for nm in names if nm and low.find(nm) >= 0] or [10 ** 6])
        rec = chosen.setdefault(e["id"], {"pos": pos, "entry": e, "kind": kind, "tokens": set()})
        rec["tokens"].add(q)
        rec["pos"] = min(rec["pos"], pos)
        if kind == "name":
            rec["kind"] = "name"

    if not chosen:
        res["reason"] = "مفيش مطابقة كافية"
        res["suggestions"] = []
        return res

    # أجزاء الوسوم لوحدها بتتشال لو فيه جزء اتطابق باسمه
    has_name = any(c["kind"] == "name" for c in chosen.values())
    keep = [c for c in chosen.values() if (not has_name) or c["kind"] == "name"]
    keep.sort(key=lambda c: (c["pos"], c["entry"]["id"]))
    # وأي جزء كلماته مغطّية بالكامل بجزء تاني بيتشال («دورق مخبري» = دورق واحد)
    covered, picked = set(), []
    for c in keep:
        if c["tokens"] and c["tokens"] <= covered:
            continue
        covered |= c["tokens"]
        picked.append(c["entry"])
        if len(picked) >= max_parts:
            break

    def _fit(e, box_w, box_h):
        """مقياس يخلي الجزء يدخل في مساحته: الارتفاع المتاح والعرض المتاح."""
        fp = os.path.join(data_dir, "svg", "%s.svg" % e["id"])
        if not os.path.exists(fp):
            return 1.0
        b = C.part_bbox(open(fp, encoding="utf-8").read())
        bw, bh = max(1.0, b[2] - b[0]), max(1.0, b[3] - b[1])
        return round(min(box_h / bh, box_w / bw, 1.0), 3)

    n = len(picked)
    if n == 1:
        sc = _fit(picked[0], SIZE * 0.9, MAX_H)
        parts = [{"id": picked[0]["id"], "x": SIZE // 2, "y": GROUND,
                  "anchor": "bottom-center", "scale": sc, "z": 1}]
    else:
        slot = SIZE / float(n)
        parts = []
        for i, e in enumerate(picked):
            x = slot * (i + 0.5)
            sc = _fit(e, slot * 0.86, MAX_H * 0.9)
            parts.append({"id": e["id"], "x": round(x, 1), "y": GROUND,
                          "anchor": "bottom-center",
                          "scale": sc, "z": i + 1})

    # «يمين/شمال» بتقلب ترتيب الجزء اللي بعدها
    low = D.norm(desc)
    if any(w in low for w in RIGHT_WORDS) and n > 1:
        parts = list(reversed(parts))
        for i, p in enumerate(parts):
            p["z"] = i + 1

    res.update(ok=True, parts=parts,
               names=[{"id": e["id"], "name_ar": e.get("name_ar"),
                       "name_en": e.get("name_en")} for e in picked],
               layout="ground-line", size=SIZE, ground=GROUND)
    return res
