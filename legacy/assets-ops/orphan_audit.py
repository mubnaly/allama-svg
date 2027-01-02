#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""orphan_audit.py — بيدوّر على أصول موجودة على القرص ومش في الفهرس.

الفكرة: إعادة البناء بتكتب فوق الفهرس، بس الملفات القديمة ممكن تكون لسه على
القرص. لو موجودة، ترجيعها = إعادة فهرسة مش تنزيل تاني.

  python3 orphan_audit.py --library /opt/allama-assets/library --base http://127.0.0.1:8099
"""
import argparse, json, os, sys, urllib.request


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", default="/opt/allama-assets/library")
    ap.add_argument("--base", default="http://127.0.0.1:8099")
    ap.add_argument("--out", default="/tmp/orphans.json")
    a = ap.parse_args()
    man = json.loads(urllib.request.urlopen(a.base.rstrip("/") + "/manifest", timeout=120).read())
    known = {x["path"] for x in man["assets"]}
    orphans = []
    for dp, _, fn in os.walk(a.library):
        for f in fn:
            p = os.path.relpath(os.path.join(dp, f), a.library)
            if p.startswith("index.db") or p.endswith("-wal") or p.endswith("-shm"):
                continue
            if p not in known:
                orphans.append({"path": p, "bytes": os.path.getsize(os.path.join(dp, f))})
    json.dump(orphans, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"library": a.library, "indexed": len(known), "orphans": len(orphans),
                      "orphan_bytes": sum(o["bytes"] for o in orphans),
                      "sample": orphans[:10], "out": a.out}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
