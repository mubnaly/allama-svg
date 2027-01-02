#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_live.py — تحقق من برّه من svg.allama.online (مفيش وصول للصندوق).

  python3 tools/verify_live.py [--base https://svg.allama.online] [--image PATH]

بيتحقق من: عدد الفهرس · تحويل حقيقي + المسار · إصلاح اللون (رندر resvg من غير themes).
الحكم على الحبر الأصلي **مش** من هنا — ده جوه strokepath/convert مش راوت.
"""
import argparse, io, json, os, sys, urllib.request, uuid
import numpy as np
from PIL import Image
import resvg_py

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Cloudflare بيمنع 1010 لو الـUA مش بتاع متصفح — أي عميل HTTP لازم يبعت واحد
BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")


def get(url, timeout=90, bust=True):
    """bust=True: بيلزق ?v=<عشوائي> عشان نتخطى كاش الحافة.

    الدرس (١ يناير): نسخة قديمة ٢٣٠٥ بايت فضلت تتخدم من كاش Cloudflare
    (max-age=14400) والملف على القرص والريبو ٢٥٦٢ — الفحص اللي بيعدّي على
    نسخة مكاشة مش فحص.
    """
    if bust:
        url = url + ("&" if "?" in url else "?") + "v=" + uuid.uuid4().hex[:12]
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA,
                                               "Cache-Control": "no-cache, no-store",
                                               "Pragma": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(), {k.lower(): v for k, v in r.headers.items()}


def edge_note(h):
    """cf-cache-status + age — HIT بعمر > ٠ معناه النسخة مش من الديبلوي."""
    st = h.get("cf-cache-status", "-")
    age = h.get("age", "0")
    try:
        old = int(age) > 0
    except ValueError:
        old = True
    warn = " · ⚠ نسخة مكاشة قديمة" if (st == "HIT" and old) else ""
    return "cf-cache-status %s · age %s%s" % (st, age, warn)


def post_image(base, path, timeout=180):
    data = open(path, "rb").read()
    b = "----vf" + uuid.uuid4().hex
    body = (("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
             "Content-Type: image/png\r\n\r\n" % (b, os.path.basename(path))).encode()
            + data + ("\r\n--%s--\r\n" % b).encode())
    req = urllib.request.Request(base.rstrip("/") + "/api/convert", data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=%s" % b,
                                          "User-Agent": BROWSER_UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"_raw": body[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://svg.allama.online")
    ap.add_argument("--image", default="/downloads/ill_compass-7388e42d.png")
    a = ap.parse_args()
    print("== ١) /health")
    st, raw, _h = get(a.base + "/health")
    h = json.loads(raw); lib = h.get("library", {})
    print("   HTTP %d · svg_total %s · ours %s · index.count %s · index.ok %s" % (
        st, lib.get("svg_total"), lib.get("ours"), (lib.get("index") or {}).get("count"),
        (lib.get("index") or {}).get("ok")))
    print("   ours_by_kind %s" % (lib.get("ours_by_kind")))
    print("   by_source %s" % (lib.get("by_source")))

    print("== ٢) تحويل حقيقي: %s" % os.path.basename(a.image))
    code, job = post_image(a.base, a.image)
    print("   HTTP %d · ok=%s · mode=%s · paths=%s · psnr=%s" % (
        code, job.get("ok"), job.get("mode"), job.get("paths"), job.get("psnr")))
    if job.get("error") or job.get("rejected"):
        print("   رفض: %s %s" % (job.get("error"), job.get("rejected")))
    if job.get("svg_url"):
        c2, svg, h2 = get(a.base + job["svg_url"])
        print("   %s → HTTP %d · %d بايت · %s" % (job["svg_url"], c2, len(svg), edge_note(h2)))

    print("== ٣) إصلاح اللون: رندر resvg من غير themes.apply")
    c3, svg, h3 = get(a.base + "/svg/person-standing.svg")
    import hashlib
    print("   %s · %d بايت · sha256 %s" % (edge_note(h3), len(svg), hashlib.sha256(svg).hexdigest()[:8]))
    import tempfile
    fd, p = tempfile.mkstemp(suffix=".svg"); os.close(fd)
    open(p, "wb").write(svg)
    b = resvg_py.svg_to_bytes(svg_path=p, width=300, height=300); os.unlink(p)
    im = Image.open(io.BytesIO(bytes(b))).convert("RGBA")
    bg = Image.new("RGB", (300, 300), (34, 46, 51)); bg.paste(im, mask=im.split()[3])
    ink = int((np.abs(np.asarray(bg.convert("RGB")).astype(int) - np.array([34, 46, 51])).sum(2) > 60).sum())
    print("   /svg/person-standing.svg → HTTP %d · حبر ظاهر %d بكسل (قبل الإصلاح: ٠)" % (c3, ink))
    return 0


if __name__ == "__main__":
    sys.exit(main())
