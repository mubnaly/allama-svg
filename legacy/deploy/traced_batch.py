#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""traced_batch.py — دفعة `traced` بالمسار الإجباري كامل.

لكل صورة: تحويل + قياس. وبعدين **بيدوّر `review_sheet.py` أوتوماتيك** على كل
الأصول اللي محتاجة مراجعة بصرية، ويكتب `review-required.json`.
الأصل مايتحسبش جاهز غير لما حد يوافق عليه بـ`--approve`.

  python3 traced_batch.py --dir IMAGES --meta meta.json --out out/traced
  python3 traced_batch.py --dir ... --approve pho_x,pho_y     # بعد المراجعة

meta.json: {"<id>": {"license": "...", "source": "...", "author": "..."}}
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from traced_ingest import ingest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "out", "traced"))
    ap.add_argument("--approve", default="")
    a = ap.parse_args()
    meta = json.load(open(a.meta, encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    approved_path = os.path.join(a.out, "approved.json")
    approved = json.load(open(approved_path)) if os.path.exists(approved_path) else {}

    if a.approve:
        for aid in [x for x in a.approve.split(",") if x]:
            approved[aid] = True
        json.dump(approved, open(approved_path, "w"), ensure_ascii=False, indent=1)
        print("approved:", ",".join(sorted(approved)))
        return 0

    rows = []
    for f in sorted(os.listdir(a.dir)):
        if not f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            continue
        aid = os.path.splitext(f)[0]
        m = meta.get(aid) or {}
        if not m:
            print("SKIP %-28s مفيش بيانات ترخيص/مصدر" % aid)
            continue
        r = ingest(os.path.join(a.dir, f), a.out, aid, m.get("license", ""),
                   m.get("source", ""), m.get("author", ""))
        rows.append(r)
        print("%-28s %-22s usage=%-13s paths=%-5s psnr=%s" %
              (aid, r["status"], r.get("usage", "-"), r.get("paths", "-"), r.get("psnr", "-")))

    pending = [r["id"] for r in rows if r.get("status") == "pending_visual_review"]
    json.dump(rows, open(os.path.join(a.out, "batch-report.json"), "w"), ensure_ascii=False, indent=1)
    if pending:
        sheet = os.path.join(a.out, "review-sheet.png")
        subprocess.run([sys.executable, os.path.join(HERE, "review_sheet.py"), a.out, sheet], check=False)
        json.dump({"required": pending, "sheet": sheet,
                   "approved": sorted(approved)},
                  open(os.path.join(a.out, "review-required.json"), "w"), ensure_ascii=False, indent=1)
        print("\nمحتاج مراجعة بصرية: %d — الشيت: %s" % (len(pending), sheet))
        print("بعد ما تبص: --approve " + ",".join(pending))
    ready = [r["id"] for r in rows if r.get("status") == "accepted" or approved.get(r["id"])]
    print("جاهز للمكتبة: %d/%d" % (len(ready), len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
