# -*- coding: utf-8 -*-
"""themes.py — طبقة الألوان فوق الهندسة.

الرسمة في المكتبة بلون واحد محايد (`class="s1"` مربوط بـ`var(--chalk)`).
الثيم بيعيد تعريف `--chalk` وقت الاستخدام، فالهندسة ما بتتغيّرش خالص:
نفس المسارات، نفس سُمك الحد، الفرق في اللون بس.

الفايدة: شكل واحد بيتعمل مرة، وبيطلع بأي عدد أنماط؛ ولو الهوية اتغيّرت
بتتغيّر من مكان واحد.
"""
import re

THEMES = {
    "chalk": {"label_ar": "طباشير على غامق", "bg": "#222E33", "chalk": "#F6F2E7"},
    "ink":   {"label_ar": "حبر على فاتح",     "bg": "#FAF7F0", "chalk": "#1F2937"},
    "accent": {"label_ar": "أكسنت واحد",      "bg": "#222E33", "chalk": "#E4572E"},
}
DEFAULT = "chalk"


def names():
    return list(THEMES)


def background(theme=DEFAULT):
    return THEMES.get(theme, THEMES[DEFAULT])["bg"]


def apply(svg_text, theme=DEFAULT):
    """نفس الرسمة بلون الثيم — بنحط المتغيّر على جذر الـsvg."""
    t = THEMES.get(theme) or THEMES[DEFAULT]
    decl = "--chalk:%s" % t["chalk"]
    m = re.search(r"<svg\b([^>]*)>", svg_text)
    if not m:
        return svg_text
    attrs = m.group(1)
    if re.search(r'style="', attrs):
        new = re.sub(r'style="([^"]*)"', lambda mm: 'style="%s;%s"' % (mm.group(1).rstrip(";"), decl), attrs, count=1)
    else:
        new = attrs + ' style="%s"' % decl
    return svg_text[:m.start()] + "<svg" + new + ">" + svg_text[m.end():]
