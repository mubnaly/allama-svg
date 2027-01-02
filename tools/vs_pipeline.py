#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vs_pipeline.py — صورة → SVG، ملف لكل صورة، بتقرير لكل ملف. مفيش تخطي صامت.

مصدرين:
  --service URL   يبعت الصورة لـPOST /api/convert (multipart) ويجيب /jobs/<id>.svg
  (بدون --service) يترسم محليًا بـvtracer (نفس اللي عملناه للأصول clr_*)

المقياس: ink IoU مقابل حبر الصورة الأصلية (مش أي mask متخن) — نفس مقياس المكتبة.

  python3 tools/vs_pipeline.py --in /downloads --glob 'ill_*.png' --out /tmp/out
  python3 tools/vs_pipeline.py --in /downloads --glob 'ill_*.png' --out /tmp/out --service https://svg.allama.online

الخروج: 0 لو كل الملفات نجحت · 1 لو فيه ملف فشل · 2 لو خطأ إعداد.
"""
import argparse, glob, io, json, os, re, sys, time, urllib.request, uuid
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Cloudflare بيمنع 1010 لو الـUA مش بتاع متصفح — أي عميل HTTP لازم يبعت واحد
BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
sys.path.insert(0, os.path.join(ROOT, "app"))
import resvg_py
import strokepath as sp

CFG = {"mode": "spline", "hierarchical": "stacked", "clustering": "color-cluster",
       "filter_speckle": 6, "color_precision": 6, "layer_difference": 16,
       "corner_threshold": 60, "length_threshold": 4.0, "splice_threshold": 45,
       "path_precision": 2, "optimize": 1}


def ink_of_image(path, size=512, thr=235):
    im = sp.flatten_on_white(Image.open(path)).convert("L").resize((size, size), Image.LANCZOS)
    return np.asarray(im) < thr


def ink_of_svg(svg_text, size=512, thr=235):
    import tempfile
    fd, p = tempfile.mkstemp(suffix=".svg"); os.close(fd)
    open(p, "w", encoding="utf-8").write(svg_text)
    try:
        b = resvg_py.svg_to_bytes(svg_path=p, width=size, height=size)
    finally:
        os.unlink(p)
    im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
    bg = Image.new("RGB", (size, size), (255, 255, 255))
    bg.paste(im, mask=im.split()[3])
    return np.asarray(bg.convert("L")) < thr


def iou(a, b):
    return float(np.logical_and(a, b).sum()) / max(1, np.logical_or(a, b).sum())


def trace_local(path, size=1024):
    import vtracer
    pre = "/tmp/vsp_%s.png" % uuid.uuid4().hex[:8]
    Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS).save(pre)
    out = pre + ".svg"
    c = vtracer.Config()
    for k, v in CFG.items():
        setattr(c, k, v)
    t0 = time.time()
    vtracer.convert_file(pre, out, c)
    dt = time.time() - t0
    txt = open(out, encoding="utf-8").read()
    txt = re.sub(r'width="\d+" height="\d+"',
                 'width="%d" height="%d" viewBox="0 0 %d %d"' % (size, size, size, size), txt, count=1)
    for p in (pre, out):
        try: os.unlink(p)
        except OSError: pass
    return txt, dt


def post_service(base, path, timeout=120):
    """POST /api/convert (multipart) → نص الـSVG من /jobs/<id>.svg"""
    data = open(path, "rb").read()
    b = "----vsp" + uuid.uuid4().hex
    body = (("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
             "Content-Type: image/png\r\n\r\n" % (b, os.path.basename(path))).encode()
            + data + ("\r\n--%s--\r\n" % b).encode())
    req = urllib.request.Request(base.rstrip("/") + "/api/convert", data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=%s" % b,
                                          "User-Agent": BROWSER_UA, "Accept": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        job = json.loads(r.read().decode("utf-8"))
    if not job.get("ok"):
        return None, time.time() - t0, job
    with urllib.request.urlopen(base.rstrip("/") + job["svg_url"], timeout=timeout) as r:
        return r.read().decode("utf-8"), time.time() - t0, job


def ingest_one(base, svg_text, meta, author, license_, atype, token, dry=False, timeout=120):
    """POST /ingest — multipart: file + type/license/source_url/author + الاسم والوسوم."""
    import xml.etree.ElementTree as ET
    stem = meta["_stem"]
    fields = {"type": atype, "license": license_,
              "source_url": "urn:allama:svg/" + stem, "author": author,
              "name_ar": meta.get("name_ar", ""), "name_en": meta.get("name_en", ""),
              "tags_ar": ",".join(meta.get("tags_ar") or []),
              "tags_en": ",".join(meta.get("tags_en") or [])}
    try:
        vb = ET.fromstring(svg_text).get("viewBox", "")
        nums = [float(x) for x in re.split(r"[ ,]+", vb.strip()) if x]
        if len(nums) == 4:
            fields["width"], fields["height"] = int(nums[2]), int(nums[3])
    except Exception:
        pass
    if dry:
        return {"dry_run": True, "fields": fields, "bytes": len(svg_text.encode())}
    if not token:
        return {"error": "no_token", "detail": "متغير البيئة ALLAMA_ASSETS_TOKEN فاضي — مفيش رفع"}
    b = "----vsp" + uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        if v == "":
            continue
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (b, k, v)).encode()
    body += ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s.svg\"\r\n"
             "Content-Type: image/svg+xml\r\n\r\n" % (b, stem)).encode()
    body += svg_text.encode() + ("\r\n--%s--\r\n" % b).encode()
    req = urllib.request.Request(base.rstrip("/") + "/ingest", data=body, method="POST",
                                 headers={"Content-Type": "multipart/form-data; boundary=%s" % b,
                                          "Authorization": "Bearer " + token, "User-Agent": BROWSER_UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"error": "http_%d" % e.code, "detail": e.read().decode("utf-8", "replace")[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="indir", required=True)
    ap.add_argument("--glob", default="*.png")
    ap.add_argument("--out", required=True)
    ap.add_argument("--service", default=None, help="base URL لـsvg.allama.online")
    ap.add_argument("--min-iou", type=float, default=0.35, help="حد القبول على الحبر الأصلي")
    ap.add_argument("--ingest", action="store_true", help="يرفع الأصول على assets.allama.online كمان")
    ap.add_argument("--meta", default=None, help="JSON: {اسم الملف بلا امتداد: {name_ar,name_en,tags_ar,tags_en}}")
    ap.add_argument("--author", default="Allama")
    ap.add_argument("--license", default="OURS")
    ap.add_argument("--asset-type", default="illustrations")
    ap.add_argument("--assets-base", default="https://assets.allama.online")
    ap.add_argument("--dry-run", action="store_true", help="يطبع اللي هيتبعت من غير ما يبعت")
    a = ap.parse_args()

    meta_all = {}
    if a.meta:
        meta_all = json.load(open(a.meta, encoding="utf-8"))
    token = os.environ.get("ALLAMA_ASSETS_TOKEN", "")
    files = sorted(glob.glob(os.path.join(a.indir, a.glob)))
    if not files:
        print("مفيش ملفات تطابق %s في %s" % (a.glob, a.indir)); return 2
    os.makedirs(a.out, exist_ok=True)
    rows, failed = [], 0
    for f in files:
        stem = os.path.splitext(os.path.basename(f))[0]
        row = {"file": os.path.basename(f), "svg": os.path.join(a.out, stem + ".svg")}
        try:
            if a.service:
                svg, secs, job = post_service(a.service, f)
                row["via"] = "service"
                if svg is None:
                    row.update(ok=False, rejected=(job.get("error") or "service_refused"),
                               detail=str(job)[:200])
            else:
                svg, secs = trace_local(f)
                row["via"] = "local-vtracer"
            row["seconds"] = round(secs, 2)
            if svg:
                open(row["svg"], "w", encoding="utf-8").write(svg)
                row["paths"] = len(re.findall(r"<path", svg))
                row["bytes"] = len(svg.encode())
                row["ink_iou"] = round(iou(ink_of_image(f), ink_of_svg(svg)), 3)
                row["ok"] = row["ink_iou"] >= a.min_iou
                if not row["ok"]:
                    row["rejected"] = "ink_iou_below_min"
                if a.ingest and row["ok"]:
                    m = meta_all.get(stem)
                    if not m:
                        row["ok"] = False
                        row["rejected"] = "no_metadata"
                        row["detail"] = "مفيش مدخل في --meta لـ" + stem
                    else:
                        mm = dict(m); mm["_stem"] = stem
                        r = ingest_one(a.assets_base, svg, mm, a.author, a.license,
                                       a.asset_type, token, dry=a.dry_run)
                        row["ingest"] = r
                        if r.get("error"):
                            row["ok"] = False
                            row["rejected"] = "ingest_" + r["error"]
                            row["detail"] = r.get("detail")
        except Exception as e:                      # فشل صريح لكل ملف، مش تخطي
            row.update(ok=False, rejected="exception", detail=repr(e)[:200])
        if not row.get("ok"):
            failed += 1
        rows.append(row)
        if row.get("ingest"):
            ig = row["ingest"]
            row["ingest_id"] = ig.get("id") or ("dry" if ig.get("dry_run") else None)
        print("%-42s %-5s %-16s مسارات %-4s IoU %-6s %ss %s" % (
            row["file"], "✓" if row.get("ok") else "✗", row.get("rejected") or "-",
            row.get("paths", "-"), row.get("ink_iou", "-"), row.get("seconds", "-"),
            ("→ " + str(row.get("ingest_id"))) if row.get("ingest_id") else ""))
        if row.get("detail"):
            print("    تفصيل: %s" % row["detail"])
    def _plain(v):
        if isinstance(v, (np.bool_,)): return bool(v)
        if isinstance(v, (np.integer,)): return int(v)
        if isinstance(v, (np.floating,)): return float(v)
        return v
    rows = [{k: _plain(v) for k, v in r.items()} for r in rows]
    summary = {"total": len(rows), "ok": int(len(rows) - failed), "failed": int(failed),
               "min_iou": float(a.min_iou), "via": rows[0].get("via"), "rows": rows}
    with open(os.path.join(a.out, "_report.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    print("\nالخلاصة: %d/%d نجح · %d فشل · التقرير %s" % (
        summary["ok"], summary["total"], failed, os.path.join(a.out, "_report.json")))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
