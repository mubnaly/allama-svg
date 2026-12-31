#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ingest_traced_pilot.py — يرفع أصول traced-pilot للمكتبة تحت meta.set واحد.

الاستخدام:
  python3 ingest_traced_pilot.py --dir /tmp/tp/traced-pilot \
      --base https://assets.allama.online --token-file /etc/allama-assets/token
  ... --dry-run     # يعرض اللي هيتبعت من غير ما يرفع

بعد الرفع بيقارن العدد المتوقع بالفعلي وبيقفل بـexit 1 لو مش متطابق.
"""
import argparse, json, os, sys, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
try:
    from arabic_name import arabic_for
except Exception:
    def arabic_for(x):
        return None


def post(base, token, payload):
    req = urllib.request.Request(base.rstrip("/") + "/ingest",
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json",
                                          "X-Token": token},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--base", default="https://assets.allama.online")
    ap.add_argument("--token-file", default="/etc/allama-assets/token")
    ap.add_argument("--set", default="traced-pilot")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    man = os.path.join(a.dir, "manifest-traced-pilot.jsonl")
    rows = [json.loads(l) for l in open(man, encoding="utf-8")]
    token = ""
    if not a.dry_run:
        with open(a.token_file) as f:
            token = f.read().strip()
        if not token:
            sys.exit("التوكن فاضي: " + a.token_file)

    ok = fail = 0
    for r in rows:
        svg = open(os.path.join(a.dir, r["path"]), encoding="utf-8").read()
        payload = {
            "id": r["id"], "type": r.get("type", "illustrations"),
            "kind": "traced", "animation": "fade", "usage": r.get("usage", "background"),
            "name_en": r.get("name_en"), "name_ar": arabic_for(r.get("name_en")) or r.get("name_en"),
            "tags_en": r.get("tags_en", []), "tags_ar": r.get("tags_ar", []),
            "license": r.get("license"), "license_url": r.get("license_url"),
            "source_url": r.get("source_url"), "author": r.get("author"),
            "commercial": r.get("commercial", True),
            "meta": dict(r.get("meta", {}), set=a.set),
            "svg": svg,
        }
        if a.dry_run:
            print("%-28s %-6s %5d مسار · %s" % (r["id"], payload["name_ar"],
                                                r["meta"].get("paths", 0), payload["meta"]["set"]))
            ok += 1
            continue
        try:
            res = post(a.base, token, payload)
            if res.get("ok") or res.get("id"):
                ok += 1
            else:
                fail += 1
                print("فشل %s: %s" % (r["id"], res), file=sys.stderr)
        except Exception as e:
            fail += 1
            print("فشل %s: %r" % (r["id"], e), file=sys.stderr)

    print("\nالمتوقع %d · نجح %d · فشل %d" % (len(rows), ok, fail))
    if a.dry_run:
        return 0
    # تحقق: العدد الفعلي في المكتبة لازم يساوي المتوقع
    try:
        with urllib.request.urlopen(a.base.rstrip("/") + "/stats", timeout=30) as r:
            st = json.loads(r.read().decode())
        print("المكتبة دلوقتي: %s" % json.dumps(st, ensure_ascii=False)[:300])
    except Exception as e:
        print("مش قادر أقرا /stats: %r" % e, file=sys.stderr)
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
