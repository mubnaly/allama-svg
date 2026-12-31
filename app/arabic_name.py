# -*- coding: utf-8 -*-
"""arabic_name.py — اسم عربي بيتولّد من الاسم الإنجليزي، مش من قاموس أسماء جاهز.

القاعدة: **لو مش كل التوكنز معروفة، بنرجّع None** والصفحة بتعرض الإنجليزي.
الإنجليزي الغلط أهون من العربي الغلط.
"""
import re

# أسماء (الجزء الأساسي)
NOUN = {
    "arrow": "سهم", "arrows": "أسهم", "chevron": "سهم زاوية", "chevrons": "أسهم زاوية",
    "square": "مربع", "circle": "دائرة", "triangle": "مثلث", "hexagon": "سداسي",
    "file": "ملف", "files": "ملفات", "folder": "مجلد", "book": "كتاب", "notebook": "دفتر",
    "user": "مستخدم", "users": "مستخدمون", "device": "جهاز", "devices": "أجهزة",
    "message": "رسالة", "messages": "رسائل", "mail": "بريد", "bell": "جرس",
    "clock": "ساعة", "watch": "ساعة يد", "calendar": "تقويم", "alarm": "منبه",
    "heart": "قلب", "star": "نجمة", "moon": "قمر", "sun": "شمس", "cloud": "سحابة",
    "chart": "رسم بياني", "text": "نص", "letter": "حرف", "number": "رقم",
    "search": "بحث", "map": "خريطة", "pin": "دبوس", "location": "موقع",
    "code": "كود", "cog": "ترس", "settings": "إعدادات", "tool": "أداة",
    "box": "صندوق", "package": "حزمة", "bag": "حقيبة", "cart": "سلة", "basket": "سلة",
    "currency": "عملة", "dollar": "دولار", "cash": "نقد", "banknote": "ورقة نقد",
    "key": "مفتاح", "lock": "قفل", "shield": "درع", "building": "مبنى",
    "home": "منزل", "house": "منزل", "play": "تشغيل", "pause": "إيقاف مؤقت",
"spark": "شعلة", "flame": "لهب", "droplet": "قطرة", "water": "ماء",
    "photo": "صورة", "camera": "كاميرا", "music": "موسيقى", "video": "فيديو",
    "link": "رابط", "pencil": "قلم", "edit": "تعديل", "trash": "سلة مهملات",
    "battery": "بطارية", "flag": "علم", "bookmark": "علامة", "grid": "شبكة",
    "hand": "يد", "alert": "تنبيه", "exclamation": "تعجب", "question": "سؤال",
    "table": "جدول", "database": "قاعدة بيانات", "server": "سيرفر", "git": "جيت",
    "type": "كتابة", "layout": "تخطيط", "panel": "لوحة", "clipboard": "حافظة",
    "mobile": "موبايل", "phone": "هاتف", "tablet": "تابلت", "ipad": "آيباد",
    "signal": "إشارة", "share": "مشاركة", "filter": "تصفية", "move": "تحريك",
    "scan": "مسح", "pointer": "مؤشر", "axis": "محور", "world": "عالم",
    "mood": "حالة", "badge": "شارة", "tag": "وسم", "list": "قائمة", "menu": "قائمة",
    "line": "خط", "dot": "نقطة", "border": "إطار", "corner": "زاوية", "center": "وسط",
    "history": "سجل", "ai": "ذكاء اصطناعي", "math": "رياضيات", "circuit": "دائرة كهربية",
    "shopping": "تسوق", "cancel": "إلغاء", "check": "صح", "close": "إغلاق",
    "plus": "إضافة", "minus": "حذف", "x": "إغلاق", "to": "إلى", "from": "من",
    "open": "مفتوح", "wash": "غسيل", "adjustments": "ضبط", "big": "كبير",
    "small": "صغير", "dashed": "متقطع", "dotted": "منقط", "rounded": "مستدير",
    "round": "دائري", "horizontal": "أفقي", "vertical": "رأسي",
    "up": "أعلى", "down": "أسفل", "left": "يسار", "right": "يمين",
    "hour": "ساعة", "hours": "ساعات", "minute": "دقيقة", "view": "عرض",
    "cube": "مكعب", "sphere": "كرة", "box": "صندوق", "access": "اتصال",
    "point": "نقطة", "router": "راوتر", "wifi": "واي فاي", "signal": "إشارة",
    "lamp": "مصباح", "bulb": "لمبة", "school": "مدرسة", "student": "طالب",
    "teacher": "مدرس", "pencil": "قلم", "ruler": "مسطرة", "abacus": "عداد",
    "calculator": "آلة حاسبة", "backpack": "شنطة", "bus": "أتوبيس", "car": "عربية",
    "plane": "طائرة", "train": "قطار", "ship": "سفينة", "bike": "دراجة",
    "shield": "درع", "lock": "قفل", "unlock": "فتح قفل", "eye": "عين",
    "top": "أعلى", "bottom": "أسفل", "off": "مقفول", "on": "مفتوح",
}
# كلمات مابنترجمهاش: أسماء ماركات ومصطلحات إنجليزية مفهومة زي ما هي
KEEP = {"brand", "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
        "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "y", "z", "abc", "id"}


def tokens(name):
    n = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return [t for t in n.split("-") if t]


PHRASE = {
    "access point": "واي فاي",
    "arrow up": "سهم أعلى", "arrow down": "سهم أسفل",
    "arrow left": "سهم يسار", "arrow right": "سهم يمين",
    "user check": "مستخدم مؤكد", "user plus": "إضافة مستخدم",
    "file plus": "إضافة ملف", "file x": "إلغاء ملف",
}

STATE = {"off": "إخفاء", "on": "إظهار", "plus": "إضافة", "minus": "حذف",
         "x": "إغلاق", "check": "تأكيد"}
SUFFIX = {"off": "مقفول", "on": "مفتوح", "plus": "إضافة", "minus": "حذف",
          "x": "إغلاق", "check": "صح"}


def _letters(toks):
    """حروف: a-b-off → إخفاء حرف A/B · abc-off → إخفاء الحروف."""
    body = [t for t in toks if t not in STATE]
    state = next((t for t in toks if t in STATE), None)
    if not body:
        return None
    if body == ["abc"]:
        core = "الحروف"
    elif all(t in KEEP and len(t) == 1 for t in body):
        core = "حرف \u2068" + "/".join(t.upper() for t in body) + "\u2069"
    else:
        return None
    return (STATE[state] + " " + core) if state else core


def arabic_for(name_en, max_len=40):
    """اسم عربي أو None. None معناها: سيب الإنجليزي."""
    toks = tokens(name_en)
    if not toks or "brand" in toks:
        return None
    low = " ".join(toks)
    for phrase, ar in PHRASE.items():
        if low == phrase:
            return ar
        if low.startswith(phrase + " ") and toks[-1] in SUFFIX:
            return ar + " " + SUFFIX[toks[-1]]
    if all(t in KEEP or t in STATE for t in toks):
        got = _letters(toks)
        if got:
            return got
    parts = []
    for i, t in enumerate(toks):
        if t.isdigit() or t in KEEP:
            # لاتيني في وسط اسم عربي بيقلب الترتيب في العرض — بنسيب الاسم إنجليزي
            if i != len(toks) - 1:
                return None
            parts.append("\u2068%s\u2069" % (t.upper() if len(t) <= 2 else t))
        elif t in NOUN:
            parts.append(NOUN[t])
        else:
            return None          # توكن مش معروف → مفيش عربي
    out = " ".join(parts)
    if not re.search(r"[\u0600-\u06FF]", out):   # مفيش عربي في الناتج → سيب الإنجليزي
        return None
    return out if len(out) <= max_len else None

# مفردات الصور المتتبَّعة (traced) — بتتولّد من الإنجليزي زي الباقي
NOUN.update({
    "laboratory": "معمل", "glassware": "أدوات زجاجية", "microscope": "ميكروسكوب",
    "pencil": "قلم رصاص", "skeleton": "هيكل عظمي", "turbine": "توربين",
    "wind": "رياح", "bacteria": "بكتيريا", "classroom": "فصل دراسي",
    "desert": "صحراء", "flower": "زهرة", "gear": "ترس", "gears": "تروس",
    "human": "بشري", "brain": "مخ", "library": "مكتبة", "books": "كتب",
    "magnifying": "مكبّر", "glass": "زجاج", "magnet": "مغناطيس",
    "mountain": "جبل", "range": "سلسلة", "ocean": "محيط", "wave": "موجة",
    "waves": "أمواج", "river": "نهر", "ruler": "مسطرة", "solar": "شمسي",
    "panel": "لوح", "panels": "ألواح", "telescope": "تلسكوب", "tree": "شجرة",
    "cycle": "دورة", "anatomy": "تشريح", "portrait": "بورتريه",
})

# تراكيب من كلمتين — الترتيب في العربي معكوس، فبنكتبها كاملة
PHRASE.update({
    "laboratory glassware": "أدوات معمل زجاجية",
    "wind turbine": "توربين هوائي",
    "human brain": "مخ بشري",
    "water cycle": "دورة الماء",
    "ocean waves": "أمواج المحيط",
    "solar panels": "ألواح شمسية",
    "magnifying glass": "عدسة مكبّرة",
    "mountain range": "سلسلة جبال",
    "library books": "كتب مكتبة",
})
