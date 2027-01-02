#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يعيد حساب count/by_kind/by_group من الملفات — الأرقام متتكتبش بإيد.

  python3 app/reindex.py            # يتحقق ويعيد الحساب ويكتب
  python3 app/reindex.py --check    # يتحقق بس، ويفشل (exit 1) لو فيه عدم تطابق
"""
import collections, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "data", "index.json")
SVG = os.path.join(ROOT, "data", "svg")


def main():
    check_only = "--check" in sys.argv
    idx = json.load(open(IDX, encoding="utf-8"))
    assets = idx["assets"]
    on_disk = {f[:-4] for f in os.listdir(SVG) if f.endswith(".svg")}
    ids = [a["id"] for a in assets]
    dup = [k for k, v in collections.Counter(ids).items() if v > 1]
    no_file = sorted(set(ids) - on_disk)
    not_indexed = sorted(on_disk - set(ids))
    by_kind = collections.Counter(a.get("kind", "line") for a in assets)
    by_group = collections.Counter(a.get("group", "عام") for a in assets)
    by_source = collections.Counter(a.get("source", "?") for a in assets)
    new = {"count": len(assets), "by_kind": dict(sorted(by_kind.items())),
           "by_group": dict(sorted(by_group.items())), "by_source": dict(sorted(by_source.items()))}
    drift = {k: (idx.get(k), v) for k, v in new.items() if idx.get(k) != v}
    print("count=%d · by_kind=%s · by_group=%s · by_source=%s" % (
        new["count"], new["by_kind"], new["by_group"], new["by_source"]))
    print("على الديسك %d · في الفهرس %d · بلا ملف %d · مش في الفهرس %d · مكرر %d"
          % (len(on_disk), len(assets), len(no_file), len(not_indexed), len(dup)))
    if no_file or not_indexed or dup:
        print("مشكلة:", {"بلا ملف": no_file[:5], "مش في الفهرس": not_indexed[:5], "مكرر": dup[:5]})
    if drift:
        print("اختلاف عن المكتوب:", drift)
    if check_only:
        return 0 if not (drift or no_file or not_indexed or dup) else 1
    idx.update(new)
    idx["assets"] = sorted(assets, key=lambda a: a["id"])
    json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
