#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""legacy_resolver.py — راوت توافق للروابط القديمة `/<type>/<name>.svg`.

**مطابقة بالاسم بالظبط، مش تقريبية.** لو مفيش مطابقة تامة → 404 ومعاه اقتراحات
للمطوّر بس (عشان يصلّح الرابط)، ومستحيل يرجّع أصل غلط.

  GET /illustrations/laboratory-flask.svg   → 302 /asset/ilu_laboratory-flask
  GET /illustrations/education_learning.svg → 404 {"candidates": [...]}
"""
import json, os, re, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = os.environ.get("ASSETS_BASE", "https://assets.allama.online")
REFRESH = int(os.environ.get("REFRESH_SECONDS", "600"))
TYPES = ("icons", "illustrations", "photos", "backgrounds", "music", "sfx", "audio", "video")

_state = {"by_slug": {}, "by_id": {}, "loaded": 0.0}
_lock = threading.Lock()


def slug(s):
    s = (s or "").strip().lower()
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"[^a-z0-9\u0600-\u06FF-]", "", s)
    return re.sub(r"-+", "-", s).strip("-")


UA = {"User-Agent": "allama-legacy-resolver/1.0 (+https://allama.online)"}


def load():
    req = urllib.request.Request(UPSTREAM + "/manifest", headers=UA)
    man = json.loads(urllib.request.urlopen(req, timeout=120).read())
    by_slug, by_id = {}, {}
    for a in man["assets"]:
        by_id[a["id"]] = a
        cands = {slug(a.get("name_en")), slug(a["id"].split("_", 1)[-1]),
                 slug(a.get("name_ar"))}
        for c in cands:
            if c:
                by_slug.setdefault((a["type"], c), a)
                by_slug.setdefault(("*", c), a)
    with _lock:
        _state.update(by_slug=by_slug, by_id=by_id, loaded=time.time())
    return len(man["assets"])


def ensure():
    if not _state["loaded"] or time.time() - _state["loaded"] > REFRESH:
        try:
            load()
        except Exception:
            if not _state["loaded"]:
                raise


def suggest(name, typ):
    """اقتراحات للمطوّر — مش بتُستخدم في الرد الناجح."""
    n = set(slug(name).split("-")) - {"", "svg"}
    out = []
    with _lock:
        items = list({a["id"]: a for a in _state["by_slug"].values()}.values())
    for a in items:
        hay = set(slug(a.get("name_en")).split("-")) | set(slug(a["id"]).split("-"))
        score = len(n & hay)
        if score:
            out.append((score, a["id"], a["type"], a.get("name_en")))
    out.sort(reverse=True)
    return [{"id": i, "type": t, "name_en": e, "url": "%s/asset/%s" % (UPSTREAM, i)}
            for _, i, t, e in out[:5]]


class H(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = self.path.split("?", 1)[0].strip("/")
        parts = p.split("/")
        if p == "health":
            return self._json(200, {"status": "ok", "assets": len(_state["by_id"]),
                                    "loaded_ago_s": round(time.time() - _state["loaded"], 1)})
        if len(parts) != 2:
            return self._json(404, {"error": "not_found"})
        typ, fn = parts
        if typ not in TYPES:
            return self._json(404, {"error": "unknown_type", "types": list(TYPES)})
        base = os.path.splitext(fn)[0]
        ensure()
        key = slug(base)
        with _lock:
            hit = _state["by_slug"].get((typ, key)) or _state["by_slug"].get(("*", key))
            exact_id = _state["by_id"].get(base)
        target = hit or exact_id
        if target:
            self.send_response(302)
            self.send_header("Location", "%s/asset/%s" % (UPSTREAM, target["id"]))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        return self._json(404, {"error": "no_exact_match", "asked": "%s/%s" % (typ, fn),
                                "note": "المطابقة بالاسم بالظبط بس — مفيش تخمين",
                                "candidates": suggest(base, typ)})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8198
    load()
    print("resolver on :%d · %d assets · upstream %s" % (port, len(_state["by_id"]), UPSTREAM))
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
