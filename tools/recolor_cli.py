#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""python3 tools/recolor_cli.py in.svg --set '#4E6780=#000000' [--set ...] -o out.svg [--list]"""
import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
from recolor import recolor, palette


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("svg")
    ap.add_argument("--set", action="append", default=[], help="لون_قديم=لون_جديد")
    ap.add_argument("-o", "--out")
    ap.add_argument("--list", action="store_true", help="اطبع لوحة الألوان بس")
    ap.add_argument("--tolerance", type=float, default=0,
                    help="مسافة RGB: بتلمّ الظلال المتقاربة (vtracer بيطلّع عشرات)")
    a = ap.parse_args()
    txt = open(a.svg, encoding="utf-8").read()
    if a.list or not a.set:
        print(json.dumps(palette(txt), indent=1)); return 0
    mapping = {}
    for s in a.set:
        old, _, new = s.partition("=")
        mapping[old.strip()] = new.strip()
    r = recolor(txt, mapping, tolerance=a.tolerance)
    if not r["ok"]:
        print("رفض: %s" % r["error"])
        if r.get("missing"): print("  ألوان مش موجودة: %s" % r["missing"])
        print("  المتاح: %s" % json.dumps(r.get("available"), ensure_ascii=False))
        return 1
    if a.out:
        open(a.out, "w", encoding="utf-8").write(r["svg"])
    print(json.dumps(r["changed"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
