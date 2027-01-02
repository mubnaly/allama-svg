#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يرفع أصول المكتبة على assets.allama.online عبر POST /ingest.

الاستخدام:
  ASSETS_TOKEN=... python3 upload_assets.py --base https://assets.allama.online [--dry-run] [--limit N]

كل أصل: type=illustrations · license=OURS · source=urn:allama:svg/v1/<id> · author=Allama.
بيرفع بالـmultipart زي ما API.md بيقول، وبيقبل 200 (حتى لو deduped).
"""
import argparse, json, mimetypes, os, sys, urllib.request, uuid

ROOT = os.path.dirname(os.path.abspath(__file__))
IDX = json.load(open(os.path.join(ROOT, "data", "index.json"), encoding="utf-8"))


def multipart(fields, file_field, filename, data, ctype):
    b = "----allama" + uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (b, k, v)).encode())
    out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                "Content-Type: %s\r\n\r\n" % (b, file_field, filename, ctype)).encode())
    out.append(data)
    out.append(("\r\n--%s--\r\n" % b).encode())
    return b"".join(out), "multipart/form-data; boundary=" + b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://assets.allama.online")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    token = os.environ.get("ASSETS_TOKEN", "")
    if not token and not a.dry_run:
        print("ASSETS_TOKEN مطلوب (من /etc/allama-assets/token على السيرفر)", file=sys.stderr)
        return 2
    assets = IDX["assets"][: a.limit or None]
    ok = fail = 0
    for x in assets:
        p = os.path.join(ROOT, "svg", x["id"] + ".svg")
        if not os.path.exists(p):
            print("MISSING", x["id"]); fail += 1; continue
        fields = {"type": "illustrations", "license": "OURS",
                  "source_url": "urn:allama:svg/v1/" + x["id"], "author": "Allama",
                  "name_ar": x["name_ar"], "name_en": x["name_en"],
                  "tags_ar": ",".join(x["tags_ar"]),
                  "tags_en": x["id"].replace("-", " ") + ",chalkboard,line"}
        if a.dry_run:
            ok += 1
            continue
        body, ct = multipart(fields, "file", x["id"] + ".svg",
                             open(p, "rb").read(), "image/svg+xml")
        req = urllib.request.Request(a.base.rstrip("/") + "/ingest", data=body,
                                     headers={"Authorization": "Bearer " + token,
                                              "Content-Type": ct})
        try:
            r = urllib.request.urlopen(req, timeout=60)
            j = json.loads(r.read().decode())
            ok += 1
            print("ok  %-26s %s%s" % (x["id"], j.get("id"), " (deduped)" if j.get("deduped") else ""))
        except Exception as e:
            fail += 1
            print("ERR %-26s %s" % (x["id"], repr(e)[:120]))
    print("\nuploaded %d · failed %d · total %d" % (ok, fail, len(assets)))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
