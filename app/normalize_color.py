# -*- coding: utf-8 -*-
"""normalize_color.py — يخلي كل أصل في المكتبة بلون واحد.

القاعدة (من محمد): الرسمة هندسة + مسار. اللون مش جزء منها.
- كل شكل بياخد `class="s1"` (ستroke واحد بيتحكم فيه من الثيم).
- مفيش `stroke="#hex"` ولا `fill="#hex"` — أي تعبئة ملوّنة بتبقى `fill="none"`.
- الستايل الموحّد بيتحط في كل ملف لو مش موجود.

بيشتغل أكتر من مرة بأمان (idempotent).
"""
import os, re, sys

SHAPES = ("path", "circle", "rect", "ellipse", "polygon", "polyline", "line")
HEX = r'#[0-9A-Fa-f]{3,8}'
STYLE = (
    '<style>'
    '.s1{stroke:var(--chalk,#F6F2E7)}'
    '.s2{stroke:var(--accent,#F2D06B)}'
    '.f1{fill:var(--chalk,#F6F2E7)}'
    '</style>'
)


def normalize(text):
    # ١) الألوان المدمجة تتشال من الأشكال
    text = re.sub(r'\sstroke="' + HEX + r'"', '', text)
    text = re.sub(r'\sstroke="var\([^"]*\)"', '', text)
    text = re.sub(r'fill="' + HEX + r'"', 'fill="none"', text)
    # ٢) كل شكل: class=s1، ومفيش كلاس لون تاني
    def fix_tag(m):
        tag = m.group(0)
        tag = re.sub(r'class="[^"]*"', '', tag)
        if tag.endswith('/>'):
            tag = tag[:-2] + ' class="s1"/>'
        else:
            tag = tag[:-1] + ' class="s1">'
        if 'fill=' not in tag:
            tag = tag.replace(' class="s1"', ' fill="none" class="s1"')
        return tag
    for name in SHAPES:
        text = re.sub(r'<%s\b[^>]*>' % name, fix_tag, text)
    # ٣) الستايل
    if '<style>' not in text:
        text = re.sub(r'(<svg[^>]*>)', r'\1\n' + STYLE, text, count=1)
    return text


def main(folder):
    n = 0
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith('.svg'):
            continue
        p = os.path.join(folder, fn)
        src = open(p, encoding='utf-8').read()
        out = normalize(src)
        if out != src:
            open(p, 'w', encoding='utf-8').write(out)
            n += 1
    print("اتغيّر %d ملف" % n)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/svg")
