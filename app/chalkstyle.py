# -*- coding: utf-8 -*-
"""chalkstyle.py — غلاف ستايل المكتبة: كلاسات s1..s6/f1..f6 + فلتر chalk.

منسوخ من مولّد المكتبة نفسه (`assets-library/tools/chalk.py`) عشان الرسمة
تطلع بنفس الستايل بالظبط: كريمي على غامق، وميل يدوي من الفلتر.
"""
SIZE = 512

STYLE = (
    '<style>'
    '.s1{stroke:var(--chalk,#F6F2E7)}.s2{stroke:var(--accent,#F2D06B)}'
    '.s3{stroke:var(--accent2,#7FD1C1)}.s4{stroke:var(--accent3,#F08A8A)}'
    '.s5{stroke:var(--accent4,#9BB7F0)}.s6{stroke:var(--accent5,#C9A227)}'
    '.f1{fill:var(--chalk,#F6F2E7)}.f2{fill:var(--accent,#F2D06B)}'
    '.f3{fill:var(--accent2,#7FD1C1)}.f4{fill:var(--accent3,#F08A8A)}'
    '.f5{fill:var(--accent4,#9BB7F0)}.f6{fill:var(--accent5,#C9A227)}'
    '</style>'
)

DEFS = (
    '<defs><filter id="chalk" x="-10%" y="-10%" width="120%" height="120%">'
    '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="4" result="n"/>'
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" '
    'xChannelSelector="R" yChannelSelector="G"/>'
    '</filter></defs>'
)


def document(shapes, size=SIZE, chalk=True):
    """المسارات → مستند SVG بستايل المكتبة. `chalk=False` بدون فلتر (للمعاينة)."""
    body = "\n".join(shapes)
    if chalk:
        body = '<g filter="url(#chalk)">\n%s\n</g>' % body
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">\n'
            % (size, size, size, size) + STYLE + "\n" + DEFS + "\n" + body + "\n</svg>\n")
