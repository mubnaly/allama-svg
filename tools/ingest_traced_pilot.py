#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ingest_traced_pilot.py — يرفع أصول traced-pilot على assets.allama.online.

العقد (من وكيل الأصول):
  POST /ingest · Authorization: Bearer <token> · multipart/form-data
  جزء `file` = ملف SVG · وإجباري: type · license · source_url · author
  الرد: 201 {id, deduped, url} — والرفع المتكرر آمن (200 deduped:true)
  ملاحظة: مفيش tags — الوسم اتشال بقرار، فـ/concept مش هيلاقيهم؛ /search بالاسم بس.

التوكن: من `/etc/allama-assets/token` على الهوست. **مطبوعش ولا بيتبعت في أي رسالة.**

  python3 ingest_traced_pilot.py --dir /tmp/tp/traced-pilot --dry-run
  python3 ingest_traced_pilot.py --dir /tmp/tp/traced-pilot
"""
import argparse, json, os, sys, urllib.request, uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
try:
    from arabic_name import arabic_for
except Exception:
    def arabic_for(x):
        return None

ACCEPTED = {"CC0-1.0", "PD", "MIT", "ISC", "Apache-2.0", "OFL-1.1",
            "CC-BY-4.0", "CC-BY-SA-4.0", "OURS"}


def multipart(fields, fname, fbytes):
    b = "----allama" + uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        if v is None:
            continue
        out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                    % (b, k, v)).encode())
    out.append(("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
                "Content-Type: image/svg+xml\r\n\r\n" % (b, fname)).encode())
    out.append(fbytes)
    out.append(("\r\n--%s--\r\n" % b).encode())
    return b"".join(out), "multipart/form-data; boundary=%s" % b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--base", default="https://assets.allama.online")
    ap.add_argument("--token-file", default="/etc/allama-assets/token")
    ap.add_argument("--manifest", default="manifest-traced-pilot.jsonl")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(os.path.join(a.dir, a.manifest), encoding="utf-8")]
    token = ""
    if not a.dry_run:
        with open(a.token_file) as f:
            token = f.read().strip()
        if not token:
            sys.exit("التوكن فاضي: " + a.token_file)

    ok = fail = 0
    for r in rows:
        lic = r.get("license")
        if lic not in ACCEPTED:
            print("تخطّي %s: ترخيص غير مقبول %r" % (r["id"], lic), file=sys.stderr)
            fail += 1
            continue
        if not r.get("source_url") or not r.get("author"):
            print("تخطّي %s: ناقص source_url/author" % r["id"], file=sys.stderr)
            fail += 1
            continue
        fields = {
            "type": r.get("type", "illustrations"),
            "license": lic,
            "source_url": r["source_url"],
            "author": r["author"],
            "name_en": r.get("name_en") or "",
            "name_ar": arabic_for(r.get("name_en")) or r.get("name_en") or "",
            # الوسم متشال: معاينة المفاهيم طلعت مضلّلة (brain → ذكاء-اصطناعي،
            # و١٢ من ٢٩ بلا وسم). الأصول بتترفع بالاسم بس؛ الوسم يتأجل.
            "meta": json.dumps(dict(r.get("meta") or {}, kind="traced",
                                    animation="fade", set=(r.get("meta") or {}).get("set", "traced-pilot")),
                               ensure_ascii=False),
        }
        if a.dry_run:
            print("%-26s %-16s %-22s %s" % (r["id"], fields["name_ar"], lic,
                                            fields["author"][:26]))
            ok += 1
            continue
        svg = open(os.path.join(a.dir, r["path"]), "rb").read()
        body, ctype = multipart(fields, r["id"] + ".svg", svg)
        req = urllib.request.Request(a.base.rstrip("/") + "/ingest", data=body,
                                     headers={"Authorization": "Bearer " + token,
                                              "Content-Type": ctype}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                res = json.loads(resp.read().decode())
            print("%-26s %s %s" % (r["id"], resp.status, res.get("id")))
            ok += 1
        except Exception as e:
            body_txt = ""
            try:
                body_txt = e.read().decode()[:200]
            except Exception:
                pass
            print("فشل %s: %r %s" % (r["id"], e, body_txt), file=sys.stderr)
            fail += 1

    print("\nالمتوقع %d · نجح %d · فشل %d" % (len(rows), ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
