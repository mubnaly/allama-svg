# -*- coding: utf-8 -*-
"""recolor.py — إعادة تلوين حتمية: بنغيّر fill بس. الهندسة ما بتتلمسش.

المنطقة بتتحدد بـ**اللون**: كل المسارات اللي `fill` بتاعها اللون ده بتتغيّر مع بعض.
لو لون مطلوب مش موجود في الملف → **رفض** (مش تخمين)، وبيرجّع الألوان المتاحة.

  from recolor import recolor
  r = recolor(svg_text, {"#4E6780": "#000000"})
  r["ok"], r["changed"], r["error"]
"""
import re

FILL = re.compile(r'fill="(#[0-9A-Fa-f]{3,6}|none)"')


def palette(svg_text):
    """كل ألوان التعبئة في الملف مع عدد المسارات لكل لون."""
    out = {}
    for m in FILL.finditer(svg_text):
        c = m.group(1).lower()
        if c != "none":
            out[c] = out.get(c, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def _dist(a, b):
    a = a.lstrip("#"); b = b.lstrip("#")
    if len(a) == 3: a = "".join(c * 2 for c in a)
    if len(b) == 3: b = "".join(c * 2 for c in b)
    try:
        ra, ga, ba = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
        rb, gb, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    except ValueError:
        return 999
    return ((ra - rb) ** 2 + (ga - gb) ** 2 + (ba - bb) ** 2) ** 0.5


def recolor(svg_text, mapping, strict=True, tolerance=0):
    """mapping: {لون_قديم: لون_جديد}. بيرجع dict — ومبيكتبش الملف."""
    have = palette(svg_text)
    missing = [old for old in mapping
               if old.lower() not in have and
               not (tolerance and any(_dist(c, old.lower()) <= tolerance for c in have))]
    if missing and strict:
        return {"ok": False, "error": "colour_not_present", "missing": missing,
                "available": have, "svg": None, "changed": {}}
    changed = {}
    out = svg_text
    for old, new in mapping.items():
        old_l, new_l = old.lower(), new.lower()
        # vtracer بيطلّع ظلال متقاربة جدًا (نفس اللون بفرق ١–٣ في كل قناة)،
        # فالمطابقة الحرفية بتسيب أغلب المنطقة. tolerance بتلمّهم كلهم.
        targets = [c for c in have if _dist(c, old_l) <= tolerance] if tolerance else \
                  ([old_l] if old_l in have else [])
        if not targets:
            continue
        n_total = 0
        for c in targets:
            pat = re.compile(r'fill="%s"' % re.escape(c), re.IGNORECASE)
            out, n = pat.subn('fill="%s"' % new, out)
            n_total += n
        changed[old_l] = {"to": new_l, "paths": n_total, "colours_matched": len(targets),
                          "matched": sorted(targets)[:8]}
    # تحقّق: الهندسة ما اتغيّرتش
    geo_old = re.findall(r'\sd="([^"]*)"', svg_text)
    geo_new = re.findall(r'\sd="([^"]*)"', out)
    if geo_old != geo_new:
        return {"ok": False, "error": "geometry_changed", "svg": None, "changed": changed,
                "available": have}
    return {"ok": True, "svg": out, "changed": changed, "available": have,
            "palette_before": have, "palette_after": palette(out)}
