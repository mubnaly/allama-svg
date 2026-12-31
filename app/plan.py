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

PERSON_WORDS = ("man", "woman", "person", "people", "teacher", "doctor", "student",
                "boy", "girl", "scientist", "presenter", "child", "lady", "guy",
                "راجل", "ست", "شخص", "معلم", "مدرس", "دكتور", "طالب", "باحث",
                "طفل", "ولد", "بنت", "مقدم", "موظف", "مهندس")
BODY_WORDS = ("hand", "hands", "head", "shoulder", "shoulders", "face", "chin",
              "fist", "arm", "إيد", "كف", "راس", "وش", "كتف", "صابع")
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


def _vocab(index):
    v = set()
    for e in index:
        for t in (e.get("name_ar"), e.get("name_en")):
            v |= set(D.norm(t or "").split())
        for t in (e.get("tags_ar") or []):
            v |= set(D.norm(t).split())
    return v


def plan(desc, data_dir, max_parts=4, min_score=2):
    try:
        _idx = D.load_index(data_dir)
    except D.LibraryMissing:
        _idx = []
    vocab = _vocab(_idx)
    qt = D.toks(desc, vocab)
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
    low0 = D.norm(desc)
    wants_person0 = any(w in low0 for w in PERSON_WORDS)
    chosen, unmatched = {}, []
    person_entry = next((e for e in index if e["id"] == "person-standing"), None)
    for q in qt:
        best = None
        # كلمة شخص + عندنا جزء شخصية → الشخصية، مش أيقونة تانية وسِمها «طالب»
        if person_entry is not None and q in PERSON_WORDS:
            chosen.setdefault(person_entry["id"], {"pos": 0, "entry": person_entry,
                                                   "kind": "name", "tokens": set()})
            chosen[person_entry["id"]]["tokens"].add(q)
            continue
        for e in index:
            # شخصية مش بتتنافس لو الوصف مافيهوش شخص («تليفون على المكتب»)
            if e["id"].startswith("person-") and not wants_person0:
                continue
            s, why = D.score(e, [q])
            if s < min_score:
                continue
            # التعادل: الجزء اللي بيغطي أكتر كلمات من الوصف بيكسب، وبعدها الأبجدي
            total = sum(D.score(e, [x])[0] for x in qt)
            key = (-s, -total, e["id"])
            if best is None or key < best[0]:
                best = (key, e, why)
        if not best:
            unmatched.append(q)
            continue
        e, why = best[1], best[2]
        kind = "name" if any(w.startswith("اسم:") for w in why) else "tag"
        # الوسم بيتقبل لو مميّز: كلمة واحدة بس أو اتنين بيطابقوها
        if kind == "tag":
            hits = sum(1 for x in index if D.score(x, [q])[0] >= min_score)
            if hits <= 2:
                kind = "name"
        names = [D.norm(e.get("name_ar", "")), D.norm(e.get("name_en", ""))] + \
                [D.norm(t) for t in (e.get("tags_ar") or [])]
        pos = min([low.find(nm) for nm in names if nm and low.find(nm) >= 0] or [10 ** 6])
        rec = chosen.setdefault(e["id"], {"pos": pos, "entry": e, "kind": kind, "tokens": set()})
        rec["tokens"].add(q)
        rec["pos"] = min(rec["pos"], pos)
        if kind == "name":
            rec["kind"] = "name"

    # كلمات الوصف اللي ملقيناش لها جزء — بتترجع مع النتيجة، مش بتخلي الطلب يفشل
    skip = set(D.norm(x) for x in ("و", "مع", "جنب", "بجانب", "أمام", "قدام",
                                   "على", "في", "من", "and", "with", "the"))
    unmatched = [t for t in unmatched if t not in skip]
    # للعرض بس: «وصاروخ» → «صاروخ» — بس مش لو الكلمة نفسها معروفة («واقف» تفضل)
    unmatched = [t[1:] if (len(t) > 3 and t[0] == "و" and t not in vocab) else t
                 for t in unmatched]
    # الوصف عن شخص ومفيش جزء شخصية → نرفض، مش نرسم أيقونة عشوائية
    wants_person = any(w in low for w in PERSON_WORDS)
    has_person = any("شخص" in (c["entry"].get("group") or "")
                     or "person" in c["entry"]["id"] for c in chosen.values())
    wants_body = any(w in low for w in BODY_WORDS)
    has_body = any("person" in c["entry"]["id"] or "hand" in c["entry"]["id"]
                   or "head" in c["entry"]["id"] for c in chosen.values())
    if wants_body and not has_body:
        res["missing"] = unmatched + ["إيد/راس"]
        res["reason"] = "الوصف عن جزء من الجسم، ومفيش جزء جسم في المكتبة"
        res["reason_code"] = "no_body_part"
        res["ok"] = False
        return res
    if wants_person and not has_person:
        # مفيش مطابقة لشخصية، بس المكتبة فيها شخصيات: ناخد أقرب وضعية ونكمّل
        index = D.load_index(data_dir)
        by_id = {e["id"]: e for e in index}
        low_p = D.norm(desc)
        pose = "person-standing"
        if any(w in low_p for w in ("قاعد", "قاعده", "جالس", "seated", "sitting")):
            pose = "person-seated"
        elif any(w in low_p for w in ("بيشاور", "يشاور", "بيشير", "pointing")):
            pose = "person-pointing"
        elif any(w in low_p for w in ("بيفكر", "تفكير", "thinking", "chin on")):
            pose = "person-thinking"
        elif any(w in low_p for w in ("ماسك", "بيمسك", "holding")):
            pose = "person-holding"
        if pose in by_id:
            chosen["__generic__"] = {"pos": 0, "entry": by_id[pose],
                                     "kind": "name", "tokens": set()}
            has_person = True
            res["generic_person"] = True
    res["missing"] = unmatched
    if unmatched:
        res["missing_note"] = "مش عندنا: " + "، ".join(unmatched)
    if not chosen:
        res["reason"] = "مفيش مطابقة كافية"
        res["suggestions"] = []
        return res

    # جزء الوسم بيتشال بس لو كلماته مغطّية باسم جزء تاني (مش لمجرد وجود أي اسم)
    name_tokens = set()
    for c in chosen.values():
        if c["kind"] == "name":
            name_tokens |= c["tokens"]
    # دقة أهم من تغطية: جزء الوسم بيتشال إلا لو هو الشخصية
    # شخصية بتتحط بس لو الوصف فيه شخص — «تليفون على المكتب» مش شخص على التليفون
    keep = [c for c in chosen.values()
            if c["kind"] == "name" or c["entry"]["id"].startswith("person-")]
    if not wants_person0:
        keep = [c for c in keep if not c["entry"]["id"].startswith("person-")]
    # وضعية واحدة بس: أي وضعية محددة (قاعد/بيشاور) تشيل «واقف» الافتراضية
    POSES = {"person-seated", "person-pointing", "person-holding", "person-thinking",
             "person-on-phone"}
    ids = {c["entry"]["id"] for c in keep}
    specific = ids & POSES
    # «ماسكة كوباية» فيها الكوباية: منحطّش كوباية تانية لوحدها
    if "person-on-phone" in ids and "phone" in ids:
        keep = [c for c in keep if c["entry"]["id"] != "phone"]
        ids = {c["entry"]["id"] for c in keep}
    if "person-holding" in ids and "mug" in ids:
        keep = [c for c in keep if c["entry"]["id"] != "mug"]
        ids = {c["entry"]["id"] for c in keep}
    if specific and "person-standing" in ids:
        keep = [c for c in keep if c["entry"]["id"] != "person-standing"]
        ids = {c["entry"]["id"] for c in keep}
    # وأكتر من وضعية محددة مع بعض: نختار اللي كلماته ظاهرة في الوصف
    if len(ids & POSES) > 1:
        low_ = D.norm(desc)
        words = {"person-seated": ("قاعد", "قاعده", "جالس", "seated", "sitting"),
                 "person-pointing": ("بيشاور", "يشاور", "بيشير", "pointing"),
                 "person-holding": ("ماسك", "بيمسك", "holding"),
                 "person-thinking": ("بيفكر", "تفكير", "thinking", "chin on"),
                 "person-on-phone": ("على التليفون", "بيتكلم", "مكالمة", "phone call", "on the phone")}
        PRIORITY = {"person-thinking": 4, "person-holding": 3,
                    "person-pointing": 2, "person-seated": 1}
        ranked = sorted(ids & POSES,
                        key=lambda i: (-sum(1 for w in words.get(i, ()) if w in low_),
                                       -PRIORITY.get(i, 0)))
        keep = [c for c in keep if c["entry"]["id"] not in ranked[1:]]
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
