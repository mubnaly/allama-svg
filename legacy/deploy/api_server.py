#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""svg.allama.online — خدمة واحدة: الموقع + API البحث والجلب.

GET /                     المعرض (HTML)
GET /health               {status, total}
GET /manifest             الفهرس كامل
GET /search?q=&group=&kind=&tags=&limit=&offset=
GET /asset/<id>           الملف نفسه (image/svg+xml)
GET /asset/<id>/meta      بياناته
"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
SVGS = os.path.join(ROOT, "svg")
INDEX = json.load(open(os.path.join(DATA, "index.json"), encoding="utf-8"))
ASSETS = {a["id"]: a for a in INDEX["assets"]}
SITE = open(os.path.join(ROOT, "site.html"), encoding="utf-8").read()


def search(q="", group="", kind="", tags="", limit=40, offset=0):
    q = q.strip().lower()
    tagset = [t for t in tags.split(",") if t]
    out = []
    for a in INDEX["assets"]:
        if group and a["group"] != group:
            continue
        if kind and a.get("kind") != kind:
            continue
        if tagset and not all(t in a["tags_ar"] or t in (a["name_ar"] + a["name_en"]).lower()
                              for t in tagset):
            continue
        if q:
            hay = " ".join([a["id"], a["name_ar"], a["name_en"], " ".join(a["tags_ar"])]).lower()
            if q not in hay:
                continue
        out.append(a)
    total = len(out)
    return {"query": q, "total": total, "count": len(out[offset:offset + limit]),
            "assets": out[offset:offset + limit]}


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        p, qs = u.path, parse_qs(u.query)
        if p in ("/", "/index.html"):
            return self._send(200, SITE.encode(), "text/html; charset=utf-8")
        if p == "/health":
            return self._send(200, json.dumps({"status": "ok", "total": INDEX["count"]}).encode())
        if p == "/manifest":
            return self._send(200, json.dumps(INDEX, ensure_ascii=False).encode())
        if p == "/search":
            r = search(qs.get("q", [""])[0], qs.get("group", [""])[0], qs.get("kind", [""])[0],
                       qs.get("tags", [""])[0], int(qs.get("limit", ["40"])[0]),
                       int(qs.get("offset", ["0"])[0]))
            return self._send(200, json.dumps(r, ensure_ascii=False).encode())
        if p.startswith("/asset/"):
            rest = p[len("/asset/"):]
            if rest.endswith("/meta"):
                a = ASSETS.get(rest[:-5])
                return self._send(200, json.dumps(a, ensure_ascii=False).encode()) if a else self._send(404, b'{"error":"not_found"}')
            a = ASSETS.get(rest)
            if not a:
                return self._send(404, b'{"error":"not_found"}')
            f = os.path.join(SVGS, a["id"] + ".svg")
            if not os.path.exists(f):
                return self._send(404, b'{"error":"file_missing"}')
            return self._send(200, open(f, "rb").read(), "image/svg+xml")
        return self._send(404, b'{"error":"not_found"}')

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8100
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
