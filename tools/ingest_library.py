#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ingest_library.py — يرفع أصول المكتبة (ونسخها) على assets.allama.online.

التوكن من البيئة `ALLAMA_ASSETS_TOKEN` — ما بيتطبعش وما بيتكتبش في أمر.

  python3 tools/ingest_library.py --one trc_desert-2 --dry-run   # يعرض الحقول بس
  python3 tools/ingest_library.py --one trc_desert-2             # أصل واحد
  python3 tools/ingest_library.py --variants --limit 20          # دفعة
"""
import argparse, json, os, sys, time, uuid, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "data", "index.json")
SVG = os.path.join(ROOT, "data", "svg")
BASE = "https://assets.allama.online"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
TYPE = "illustrations"
AR = {"black": "أسود", "navy": "كحلي", "maroon": "ماروني", "green": "أخضر",
      "grey": "رمادي", "white": "أبيض", "beige": "بيج", "brown": "بني", "line": "خط"}


def fields_for(a, parent):
    """metadata إجبارية — ولا حقل بيتخمّن."""
    lic = a.get("license") or parent.get("license")
    if lic == "generated-own":
        lic = "OURS"                     # السيرفر مبيقبلش غير OURS من قايمته
    if not lic and (a.get("source") or parent.get("source")) == "drawn":
        lic = "OURS"                     # رسومنا احنا (source=drawn)
    if not lic:
        return None, "no_license"
    src = a.get("source_url") or parent.get("source_url") or ""
    if not src and (a.get("source") or parent.get("source")) not in ("generated", "drawn"):
        return None, "no_source_url"
    author = a.get("author") or parent.get("author") or ("Allama" if lic in ("generated-own", "OURS") else "unknown")
    f = {
        "type": TYPE,
        "license": lic,
        "source_url": src or "urn:allama:svg/" + parent["id"],
        "author": author,
        "name_ar": (parent.get("name_ar") or a["id"]) + (" — " + AR.get(a.get("colour"), "") if a.get("variant_of") else ""),
        "name_en": (parent.get("name_en") or a["id"]) + (" recolour " + a["colour"] if a.get("kind") == "variant" else " line-only" if a.get("kind") == "line-variant" else ""),
        "tags_ar": ",".join(a.get("tags_ar") or parent.get("tags_ar") or []),
    }
    if a.get("kind") == "variant":
        f["variant_of"] = parent["id"]
        f["colour"] = a["colour"]
        f["colour_hex"] = a["colour_hex"]
        f["coverage"] = "%.4f" % a["coverage"]
        f["kind"] = "variant"
    elif a.get("kind") == "line-variant":
        f["variant_of"] = parent["id"]
        f["kind"] = "line-variant"
    return f, None


def post(svg_path, f, token, timeout=120):
    b = "----ig" + uuid.uuid4().hex
    parts = []
    for k, v in f.items():
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (b, k, v)).encode())
    data = open(svg_path, "rb").read()
    parts.append(("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
                  "Content-Type: image/svg+xml\r\n\r\n" % (b, os.path.basename(svg_path))).encode()
                 + data + b"\r\n")
    body = b"".join(parts) + ("--%s--\r\n" % b).encode()
    req = urllib.request.Request(BASE + "/ingest", data=body, method="POST",
                                 headers={"Content-Type": "multipart/form-data; boundary=%s" % b,
                                          "Authorization": "Bearer " + token, "User-Agent": UA,
                                          "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"_raw": raw[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--one", default=None)
    ap.add_argument("--variants", action="store_true")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--max-seconds", type=float, default=90)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    idx = json.load(open(IDX, encoding="utf-8"))
    by = {x["id"]: x for x in idx["assets"]}
    token = os.environ.get("ALLAMA_ASSETS_TOKEN", "")
    if a.all:
        todo = [x for x in idx["assets"] if not x.get("ingested") and x.get("kind") != "variant"]
    elif a.one:
        todo = [by[a.one]]
    elif a.variants:
        todo = [x for x in idx["assets"] if x.get("variant_of")][:a.limit]
    else:
        print("محتاج --one أو --variants"); return 2
    if not token and not a.dry_run:
        print("ALLAMA_ASSETS_TOKEN مش موجود في البيئة — مفيش رفع."); return 3
    ok = fail = 0
    t0 = time.time()
    for x in todo:
        if time.time() - t0 > a.max_seconds:
            print("وقفت عند حد الزمن · نجح %d · باقي %d" % (ok, len(todo) - ok), flush=True); break
        parent = by[x["variant_of"]] if x.get("variant_of") else x
        f, why = fields_for(x, parent)
        if not f:
            print("%-44s ✗ %s" % (x["id"], why)); fail += 1
            if a.one: return 4
            continue
        if a.dry_run:
            print("%-44s dry · %s" % (x["id"], json.dumps(f, ensure_ascii=False)))
            continue
        code, r = post(os.path.join(SVG, x["id"] + ".svg"), f, token)
        if code == 429:                    # حد السيرفر 60/دقيقة — استنى وأعد نفس الأصل
            print("   429 · استنى ٦٠ ثانية", flush=True)
            time.sleep(60)
            code, r = post(os.path.join(SVG, x["id"] + ".svg"), f, token)
        good = 200 <= code < 300
        print("%-44s %s HTTP %d %s" % (x["id"], "✓" if good else "✗", code,
                                       r.get("id") or r.get("error") or ""))
        if not good:
            print("   تفصيل:", json.dumps(r, ensure_ascii=False)[:300]); fail += 1
            if a.one:
                return 5
            idx["assets"] = sorted(idx["assets"], key=lambda z: z["id"])
            json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            break
        ok += 1
        x["ingested"] = {"id": r.get("id"), "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        if ok % 10 == 0:
            idx["assets"] = sorted(idx["assets"], key=lambda z: z["id"])
            json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not a.dry_run:
        idx["assets"] = sorted(idx["assets"], key=lambda z: z["id"])
        json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("نجح %d · فشل %d" % (ok, fail))
    return 0 if not fail else 1


if __name__ == "__main__":
    sys.exit(main())
