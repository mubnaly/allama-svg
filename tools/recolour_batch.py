#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recolour_batch.py — يولّد نسخ المكتبة: خط بس + ٨ إعادات تلوين لكل جسم لوني.

  python3 tools/recolour_batch.py --limit 60 [--size 320] [--dry-run]

بيقرا data/index.json، بيقيس الجسم على الرندر، بيكتب الملفات في data/svg،
وبيضيف سجلات الفهرس بنفسه (variant_of / colour / colour_hex / coverage / source).
idempotent: بيعدّي اللي ليه ملف بالفعل.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
from variants import (COLOURS, MIN_BODY, is_library_skin, line_only, region_colours,
                      render_body, _chroma, _hsl)
from recolor import palette, recolor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "data", "index.json")
SVG = os.path.join(ROOT, "data", "svg")


def chromatic(svg):
    for c in palette(svg):
        h, s, l = _hsl(c)
        if s >= 0.18 and _chroma(c) >= 0.16:
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--size", type=int, default=320)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--max-seconds", type=float, default=95)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    idx = json.load(open(IDX, encoding="utf-8"))
    assets = idx["assets"]
    have = {x["id"] for x in assets}
    done = []
    t0 = time.time()
    for asset in assets:
        if "__" in asset["id"]:
            continue
        if asset.get("variant_scan") and not a.force:
            continue
        if time.time() - t0 > a.max_seconds:
            print("وقفت عند %d صورة (حد الزمن %.0fث)" % (len(done), a.max_seconds), flush=True)
            break
        vid = asset["id"]
        src = os.path.join(SVG, vid + ".svg")
        if not os.path.exists(src):
            continue
        svg = open(src, encoding="utf-8").read()
        new, why, rep, cov, fam = [], None, None, 0.0, []

        if not chromatic(svg):
            why = "no_chromatic_fill"
        else:
            rep, cov = render_body(svg, size=a.size)
            if not rep:
                why = "no_body"
            elif is_library_skin(rep):
                why = "skin_body"
            elif cov < MIN_BODY:
                why = "body_too_small"
            else:
                fam = region_colours(rep, svg)
                if not fam:
                    why = "no_palette_match"
                else:
                    lo = line_only(svg)
                    if lo:
                        lid = vid + "__line"
                        if lid not in have:
                            new.append(dict(id=lid, kind="line-variant", variant_of=vid,
                                            colour="line", colour_hex="#111111",
                                            coverage=round(cov, 4), source=asset.get("source", "?"),
                                            note="fills removed, stroke #111111 2px"))
                            if not a.dry_run:
                                open(os.path.join(SVG, lid + ".svg"), "w", encoding="utf-8").write(lo)
                    for name, target in COLOURS:
                        rid = "%s__recolour-%s" % (vid, name)
                        if rid in have:
                            continue
                        r = recolor(svg, {m: target for m in fam}, tolerance=0)
                        if not r["ok"]:
                            continue
                        e = dict(id=rid, kind="variant", variant_of=vid, colour=name,
                                 colour_hex=target, coverage=round(cov, 4),
                                 source=asset.get("source", "?"), body_colour=rep,
                                 family_size=len(fam),
                                 paths_changed=sum(v["paths"] for v in r["changed"].values()))
                        if name == "white":
                            e["issues"] = ["low_contrast_on_white_background"]
                        new.append(e)
                        if not a.dry_run:
                            open(os.path.join(SVG, rid + ".svg"), "w", encoding="utf-8").write(r["svg"])

        for e in new:
            e["name_en"] = e["id"].replace("__", " ").replace("-", " ")
            e["name_ar"] = asset.get("name_ar", "") + (" — " + e["colour"] if e["kind"] == "variant" else " — خط")
            e["group"] = asset.get("group", "عام")
            e["tags_ar"] = asset.get("tags_ar", [])
            e["bytes"] = os.path.getsize(os.path.join(SVG, e["id"] + ".svg")) if not a.dry_run else 0
            assets.append(e)
            have.add(e["id"])
        if not a.dry_run:
            asset["variant_scan"] = dict(body=rep, coverage=round(cov or 0, 4),
                                         family=len(fam), files=len(new),
                                         why=why or ("ok" if new else "nothing_new"))
        done.append(dict(id=vid, body=rep, cov=round(cov or 0, 4), fam=len(fam),
                         files=[e["id"] for e in new], why=why))
        if not a.dry_run and len(done) % 10 == 0:
            idx["assets"] = sorted(assets, key=lambda x: x["id"])
            json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    if not a.dry_run:
        idx["assets"] = sorted(assets, key=lambda x: x["id"])
        json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot = sum(len(d["files"]) for d in done)
    print("صور %d · ملفات جديدة %d · %.1f ثانية" % (len(done), tot, time.time() - t0), flush=True)
    for d in done:
        print("  %-34s %-9s %5.1f%% · %d ملف %s" % (d["id"][:32], d["body"], d["cov"] * 100,
              len(d["files"]), d.get("why") or ""), flush=True)
    json.dump(done, open("/tmp/recolour-batch-%d.json" % n, "w"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
