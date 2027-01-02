# -*- coding: utf-8 -*-
"""compose.py — خطة تركيب → SVG واحد. مفيش `<g transform>`: التحويل هنا في بايثون.

الخطة:
{
  "size": 512, "ink": "currentColor", "stroke": 4,
  "parts": [
    {"id": "laboratory-flask", "x": 150, "y": 400, "scale": 0.8, "z": 1,
     "anchor": "bottom-center", "mirror": false}
  ]
}
`x,y` = النقطة اللي الـ`anchor` بتاع الجزء بيقف عليها.
"""
import math, os, re, sys
import chalkstyle

NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")
CMD = re.compile(r"[MmZzLlHhVvCcSsQqTtAa]")


def _nums(seg):
    return [float(x) for x in NUM.findall(seg)]


def transform_d(d, sx, sy, tx, ty):
    """يحوّل مسار SVG. بيحافظ على الأوامر النسبية كزي ما هي."""
    out, i, cmd = [], 0, None
    pos = (0.0, 0.0)
    for m in CMD.finditer(d):
        cmd = m.group(0)
        start = m.end()
        nxt = CMD.search(d, start)
        seg = d[start:nxt.start()] if nxt else d[start:]
        v = _nums(seg)
        rel = cmd.islower()
        c = cmd.upper()
        # بنحوّل كل الإحداثيات لمطلقة، فالـcommand لازم يبقى كبير —
        # الإبقاء على الحرف الصغير مع إحداثيات مطلقة بيرسم أقواس غلط
        parts = [c]
        k = 0
        if c == "Z":
            out.append(cmd)
            continue
        # عدد الوسائط لكل أمر
        while k < len(v):
            if c in ("M", "L", "T"):
                x, y = v[k], v[k + 1]
                if rel:
                    x, y = pos[0] + x, pos[1] + y
                parts += ["%.2f" % (x * sx + tx), "%.2f" % (y * sy + ty)]
                pos = (x, y)
                k += 2
                if c == "M":
                    c = "L"
            elif c in ("H", "V"):
                if c == "H":
                    x = v[k] + (pos[0] if rel else 0); y = pos[1]
                else:
                    x = pos[0]; y = v[k] + (pos[1] if rel else 0)
                parts += ["%.2f" % (x * sx + tx), "%.2f" % (y * sy + ty)]
                pos = (x, y); k += 1
            elif c in ("C",):
                for j in range(3):
                    x, y = v[k + 2 * j], v[k + 2 * j + 1]
                    if rel:
                        x, y = pos[0] + x, pos[1] + y
                    parts += ["%.2f" % (x * sx + tx), "%.2f" % (y * sy + ty)]
                    if j == 2:
                        pos = (x, y)
                k += 6
            elif c in ("S", "Q"):
                for j in range(2):
                    x, y = v[k + 2 * j], v[k + 2 * j + 1]
                    if rel:
                        x, y = pos[0] + x, pos[1] + y
                    parts += ["%.2f" % (x * sx + tx), "%.2f" % (y * sy + ty)]
                    if j == 1:
                        pos = (x, y)
                k += 4
            elif c == "A":
                rx, ry, rot, la, sw, x, y = v[k:k + 7]
                if rel:
                    x, y = pos[0] + x, pos[1] + y
                parts += ["%.2f" % (rx * abs(sx)), "%.2f" % (ry * abs(sy)), "%g" % rot,
                          "%g" % la, "%g" % sw,
                          "%.2f" % (x * sx + tx), "%.2f" % (y * sy + ty)]
                pos = (x, y); k += 7
            else:
                break
        out.append(" ".join(parts))
    return " ".join(out)


def part_bbox(svg_text):
    """حدود الحبر الحقيقية — بالرسم مش بتخمين الأرقام.

    الأرقام في `d` مش كلها إحداثيات (نصف قطر قوس، أعلام، ...)، فالحساب
    اليدوي بيطلع حدود غلط. بنرسم ٥١٢ وبناخد مربّع الحبر من الشفافية.
    """
    import io as _io
    import resvg_py
    from PIL import Image as _Image
    txt = svg_text.replace('currentColor', '#000')
    # resvg مش بيفكّ var(--x,#hex) — بنفكها عشان الحبر يترسم وحدودُه تتقاس
    txt = re.sub(r'var\(--[a-z0-9]+,\s*(#[0-9A-Fa-f]{3,6})\)', r'\1', txt)
    # الفلتر بيوسّع منطقة الرسم في بعض الرسّامات — بنشيله لحساب الحدود بس
    txt = txt.replace(' filter="url(#chalk)"', '')
    try:
        b = resvg_py.svg_to_bytes(svg_path=None, svg_string=txt, width=SIZE_, height=SIZE_)
    except Exception:
        import tempfile, os as _os
        fd, tmp = tempfile.mkstemp(suffix=".svg"); _os.close(fd)
        open(tmp, "w", encoding="utf-8").write(txt)
        b = resvg_py.svg_to_bytes(svg_path=tmp, width=SIZE_, height=SIZE_)
        _os.unlink(tmp)
    im = _Image.open(_io.BytesIO(bytes(b))).convert("RGBA")
    a = im.split()[3]
    box = a.getbbox()
    if not box:
        return (0, 0, SIZE_, SIZE_)
    return tuple(float(v) for v in box)


SIZE_ = 512

ANCHORS = {
    "center": lambda b: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2),
    "bottom-center": lambda b: ((b[0] + b[2]) / 2, b[3]),
    "top-center": lambda b: ((b[0] + b[2]) / 2, b[1]),
    "left-center": lambda b: (b[0], (b[1] + b[3]) / 2),
    "right-center": lambda b: (b[2], (b[1] + b[3]) / 2),
}


def compose(plan, data_dir, ink=None, stroke=None, require_anchor=True):
    size = int(plan.get("size", 512))
    keep_fills = bool(plan.get("keep_fills", True))
    cls = plan.get("class", "s1")
    stroke = stroke if stroke is not None else plan.get("stroke")
    parts = sorted(plan.get("parts") or [], key=lambda p: p.get("z", 0))
    if not parts:
        return {"ok": False, "error": "no_parts", "svg": None}
    shapes, used, missing = [], [], []
    for p in parts:
        pid = p.get("id")
        fp = os.path.join(data_dir, "svg", "%s.svg" % pid)
        if not os.path.exists(fp):
            missing.append(pid)
            continue
        txt = open(fp, encoding="utf-8").read()
        b = part_bbox(txt)
        ap = p.get("anchor_point")
        if ap and len(ap) == 2:
            ax, ay = float(ap[0]), float(ap[1])   # نقطة صريحة بإحداثيات الجزء نفسه
        elif require_anchor:
            # الـbbox بيغلط لو الجزء فيه أكتر من جسم — بنرفض بدل ما نخمّن
            return {"ok": False, "error": "missing_anchor_point", "svg": None,
                    "parts": used, "missing": [pid] + missing,
                    "note": "الجزء %s بلا anchor_point — الارتكاز من الميتاداتا، مش من الحدود" % pid}
        else:
            ax, ay = ANCHORS.get(p.get("anchor", "bottom-center"), ANCHORS["bottom-center"])(b)
        # المقياس: من المقاس الحقيقي لو موجود، وإلا من scale المكتوب
        rs = p.get("real_size_cm")
        world = plan.get("world_height_cm")
        if rs and world:
            bh = max(1e-6, b[3] - b[1])
            sc = (float(rs) / float(world) * size) / bh
        else:
            sc = float(p.get("scale", 1.0))
        sx = -sc if p.get("mirror") else sc
        sy = sc
        tx = float(p.get("x", size / 2)) - ax * sx
        ty = float(p.get("y", size)) - ay * sy
        for m in re.finditer(r'<path\s+([^>]*?)/>', txt):
            # ترتيب الخصائص مش مضمون: نقرا d من أي مكان في الوسم
            am = dict(re.findall(r'(\w[\w-]*)="([^"]*)"', m.group(1)))
            if "d" not in am:
                continue
            d, rest = am["d"], m.group(1)
            w = re.search(r'stroke-width="([\d.]+)"', rest)
            sw = float(w.group(1)) if w else 7.0
            fill = re.search(r'fill="([^"]+)"', rest)
            fill = fill.group(1) if fill else "none"
            if fill and fill != "none" and keep_fills:
                # تعبئة → كلاس f، والحدّ يفضل s
                klass = class_for_fill(fill) + " " + cls   # تعبئة + حدّ
                fill_attr = ""
            elif fill and fill != "none":
                klass, fill_attr = cls, ' fill="none"'
            else:
                klass, fill_attr = cls, ' fill="none"'
            shapes.append('<path d="%s"%s class="%s" stroke-width="%.2f" '
                          'stroke-linecap="round" stroke-linejoin="round"/>'
                          % (transform_d(d, sx, sy, tx, ty), fill_attr, klass, sw * abs(sc)))
        for m in re.finditer(r'<circle([^>]*)/>', txt):
            a = dict(re.findall(r'(\w+)="([^"]+)"', m.group(1)))
            cx, cy, r = float(a["cx"]), float(a["cy"]), float(a["r"])
            sw = float(a.get("stroke-width", 7))
            cf = a.get("fill", "none")
            if cf and cf != "none" and keep_fills:
                k2, fattr = class_for_fill(cf) + " " + cls, ""
            else:
                k2, fattr = cls, ' fill="none"'
            shapes.append('<circle cx="%.2f" cy="%.2f" r="%.2f"%s class="%s" '
                          'stroke-width="%.2f"/>'
                          % (cx * sx + tx, cy * sy + ty, r * abs(sc), fattr, k2, sw * abs(sc)))
        used.append(pid)
    svg = chalkstyle.document(shapes, size=size, chalk=bool(plan.get("chalk", True)))
    return {"ok": True, "svg": svg, "parts": used, "missing": missing,
            "paths": len(shapes), "size": size, "class": cls,
            "keep_fills": keep_fills}
