#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""svg.allama.online — صفحة تحويل + مكتبة.

GET  /                     الصفحة
GET  /health
POST /api/convert          multipart: image=<file>  → يحوّل ويحفظ الحالة
GET  /api/jobs             آخر التحويلات
GET  /api/jobs/<id>        نتيجة تحويل واحدة
GET  /jobs/<id>.svg        الملف
GET  /jobs/<id>.png        المعاينة
GET  /api/library?q=       بحث في مكتبة الأصول (assets.allama.online) + الأعداد
POST /api/generate         JSON {"desc": "..."}  → رسمة من الوصف (بدون موديل) + الستة نقاط
POST /api/plan           JSON {"desc":"..."} → خطة تركيب حتمية + SVG
POST /api/compose        JSON {"parts":[{id,x,y,scale,z,anchor,mirror}]} → SVG واحد
POST /api/gate             JSON {"svg": "...", "kind": "line|traced"} → الستة نقاط بس
GET  /api/generated        اللي اتولّد واتحفظ
GET  /generated/<id>.svg   ملف رسمة متولّدة
"""
import getpass, json, os, pwd, re, sys, threading, time, urllib.request, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arabic_name import arabic_for
import gate as gate_mod
import vs_schema
import compose as compose_mod
import themes as themes_mod
import plan as plan_mod
import describe as describe_mod
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
def _data_dir():
    """data/ جنب السكربت (النشر) أو في جذر الريبو (التشغيل من المصدر)."""
    for c in (os.path.join(HERE, "data"), os.path.join(os.path.dirname(HERE), "data")):
        if os.path.isdir(c):
            return c
    return os.path.join(HERE, "data")


DATA = os.environ.get("SVG_DATA") or _data_dir()
JOBS = os.path.join(DATA, "jobs")
GEN = os.path.join(DATA, "generated")
GEN_INDEX = os.path.join(DATA, "generated.json")
VS = os.path.join(DATA, "vs")
VS_INDEX = os.path.join(VS, "records.json")
INDEX_FILE = os.path.join(DATA, "index.json")
SVG_DIR = os.path.join(DATA, "svg")
ASSETS = os.environ.get("ASSETS_BASE", "https://assets.allama.online")
UA = {"User-Agent": "allama-svg-app/1.0 (+https://allama.online)"}
PAGE = os.path.join(HERE, "index.html")
_lock = threading.Lock()
_cache = {"manifest": None, "at": 0.0, "index": None, "index_at": None, "index_err": None}
# حماية ديسك بس: سقف حجم (٢٠ ميجا) + سقف تحويلات في الساعة لكل IP.
MAX_PER_HOUR = int(os.environ.get("MAX_PER_HOUR", "30"))
_hits = {}


def _owner(path):
    """اسم مالك المسار — عشان الخطأ يقول مين مالك المجلد مش بس «مرفوض»."""
    try:
        return pwd.getpwuid(os.stat(path).st_uid).pw_name
    except Exception:
        return "?"


def _perm(path):
    try:
        return oct(os.stat(path).st_mode & 0o777)
    except Exception:
        return "?"


def _writable(path):
    return os.path.isdir(path) and os.access(path, os.W_OK)


def write_error(e, target):
    """رد واضح بدل 500 مبهم: المسار والمالك والوضع واليوزر."""
    return {"error": "data_not_writable", "path": getattr(e, "filename", None) or target,
            "data_dir": DATA, "dir_owner": _owner(DATA), "dir_mode": _perm(DATA),
            "run_as": getpass.getuser(),
            "hint": "data/ و data/generated لازم يكونوا ملك يوزر الخدمة (www-data) وmode 0755"}


def allowed(ip):
    now = time.time()
    with _lock:
        q = [t for t in _hits.get(ip, []) if now - t < 3600]
        if len(q) >= MAX_PER_HOUR:
            _hits[ip] = q
            return False
        q.append(now)
        _hits[ip] = q
        return True


def load_manifest():
    with _lock:
        if _cache["manifest"] and time.time() - _cache["at"] < 600:
            return _cache["manifest"]
    req = urllib.request.Request(ASSETS + "/manifest", headers=UA)
    man = json.loads(urllib.request.urlopen(req, timeout=120).read())
    with _lock:
        _cache["manifest"] = man
        _cache["at"] = time.time()
    return man


def load_index():
    """فهرس مكتبتنا — data/index.json. بيرجع list أو None (مع السبب في _cache)."""
    try:
        st = os.stat(INDEX_FILE)
    except OSError as e:
        with _lock:
            _cache["index"], _cache["index_at"] = None, None
            _cache["index_err"] = "مش موجود (%s)" % (e.strerror or e)
        return None
    with _lock:
        if _cache["index"] is not None and _cache["index_at"] == st.st_mtime:
            return _cache["index"]
    try:
        idx = json.load(open(INDEX_FILE, encoding="utf-8"))
        assets = idx.get("assets") or []
    except Exception as e:
        with _lock:
            _cache["index"], _cache["index_at"] = None, st.st_mtime
            _cache["index_err"] = "مش مقروء: %s" % repr(e)[:120]
        return None
    with _lock:
        _cache["index"], _cache["index_at"] = assets, st.st_mtime
        _cache["index_err"] = None
    return assets


def local_entry(a):
    """أصل من فهرستنا بشكل يشبه مدخل المانيفست، عشان الصفحة تشتغل على الاتنين."""
    return {"id": a["id"], "type": "illustrations", "mime": "image/svg+xml",
            "name_ar": a.get("name_ar"), "name_en": a.get("name_en"),
            "tags_ar": a.get("tags_ar") or [], "tags_en": a.get("tags_en") or [],
            "license": a.get("license") or "OURS", "kind": a.get("kind"),
            "group": a.get("group"), "paths": a.get("paths"),
            "url": "/svg/" + a["id"] + ".svg", "local": True, "source": "index"}


def catalogue(man=None):
    """فهرستنا + مانيفست مكتبة الأصول. عند تعارض نفس الـid فهرسنا بيكسب."""
    if man is None:
        man = load_manifest()
    out, seen = [], set()
    for a in (load_index() or []):
        e = local_entry(a)
        out.append(e)
        seen.add(e["id"])
    for a in (man.get("assets") or []):
        if a.get("mime") != "image/svg+xml" or a.get("id") in seen:
            continue
        e = dict(a)
        e["local"] = False
        e["source"] = "manifest"
        out.append(e)
        seen.add(e["id"])
    return out


def library_stats(man=None):
    cat = catalogue(man)
    ours = [a for a in cat if a.get("local") or a.get("license") == "OURS"]
    lic = [a for a in cat if a.get("license") in ("MIT", "ISC")]
    kinds = {}
    for a in cat:
        if a.get("local"):
            k = a.get("kind") or "?"
            kinds[k] = kinds.get(k, 0) + 1
    idx = load_index()
    st = {"svg_total": len(cat), "ours": len(ours), "licensed": len(lic),
          "traced": kinds.get("traced", 0) + kinds.get("color", 0),
          "line": kinds.get("line", 0) + kinds.get("line-icon", 0),
          "ours_by_kind": kinds,
          "by_type": {"illustrations": sum(1 for a in cat if a.get("type") == "illustrations"),
                      "icons": sum(1 for a in cat if a.get("type") == "icons")},
          "sources": {"index": len(idx or []), "manifest": sum(1 for a in cat if a.get("source") == "manifest")},
          "index": {"ok": idx is not None, "count": len(idx or []), "path": INDEX_FILE}}
    if _cache.get("index_err"):
        st["index"]["error"] = _cache["index_err"]
    return st


def search_library(q, limit=60):
    man = load_manifest()
    cat = catalogue(man)
    st = library_stats(man)
    ql = (q or "").strip().lower()
    scored = []
    for a in cat:
        name = " ".join([a["id"], a.get("name_ar") or "", a.get("name_en") or ""]).lower()
        tags = " ".join((a.get("tags_ar") or []) + (a.get("tags_en") or [])).lower()
        if ql and ql not in name and ql not in tags:
            continue
        # ترتيب: الاسم أهم من الوسم، وأصولنا أهم من المرخّص
        score = (10 if ql and ql in name else 0) + (5 if ql and ql in tags else 0)
        ours = bool(a.get("local")) or a.get("license") == "OURS"
        en = a.get("name_en") or a["id"].split("_", 1)[-1].replace("-", " ")
        # الاسم العربي: لأصولنا بنثق في الاسم المحرَّر، ولغيرنا بنولّده من الإنجليزي.
        # لو التوليد مش متأكد، بنعرض الإنجليزي — الإنجليزي الغلط أهون من العربي الغلط.
        title = (a.get("name_ar") or en) if ours else (arabic_for(en) or en)
        scored.append((score + (3 if ours else 0),
                       {"id": a["id"], "type": a["type"], "title": title, "sub": en,
                        "name_ar": a.get("name_ar"), "name_en": en,
                        "license": a.get("license"), "ours": ours, "url": a.get("url"),
                        "kind": a.get("kind"), "group": a.get("group")}))
    scored.sort(key=lambda kv: -kv[0])
    out = [x for _, x in scored[:limit]]
    return {"query": ql, "count": len(out), "total": len(scored), "stats": st, "assets": out}


def save_job(job):
    os.makedirs(JOBS, exist_ok=True)
    p = os.path.join(JOBS, job["id"] + ".json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(job, fh, ensure_ascii=False, indent=1)


def list_jobs(limit=30):
    if not os.path.isdir(JOBS):
        return []
    fs = [f for f in os.listdir(JOBS) if f.endswith(".json")]
    fs.sort(reverse=True)
    out = []
    for f in fs[:limit]:
        try:
            out.append(json.load(open(os.path.join(JOBS, f), encoding="utf-8")))
        except Exception:
            pass
    return out


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode())

    def do_GET(self):
        try:
            return self._get()
        except Exception as e:
            import traceback
            traceback.print_exc()
            return self._json(500, {"error": "unhandled", "detail": repr(e)[:300]})

    def _get(self):
        u = urlparse(self.path)
        p, qs = u.path, parse_qs(u.query)
        if p in ("/", "/index.html"):
            return self._send(200, open(PAGE, "rb").read(), "text/html; charset=utf-8")
        if p == "/health":
            try:
                st = library_stats(load_manifest())
            except Exception as e:
                st = {"error": repr(e)[:80]}
            return self._json(200, {"status": "ok", "jobs": len(list_jobs(1000)), "library": st})
        if p == "/api/jobs":
            return self._json(200, {"jobs": list_jobs()})
        m = re.match(r"^/api/jobs/([A-Za-z0-9-]+)$", p)
        if m:
            f = os.path.join(JOBS, m.group(1) + ".json")
            if not os.path.exists(f):
                return self._json(404, {"error": "no_such_job"})
            return self._json(200, json.load(open(f, encoding="utf-8")))
        m = re.match(r"^/jobs/([A-Za-z0-9-]+)\.(svg|png)$", p)
        if m:
            f = os.path.join(JOBS, m.group(1) + "." + m.group(2))
            if not os.path.exists(f):
                return self._json(404, {"error": "no_file"})
            ct = "image/svg+xml" if m.group(2) == "svg" else "image/png"
            return self._send(200, open(f, "rb").read(), ct)
        if p == "/api/vs-records":
            try:
                with open(VS_INDEX, encoding="utf-8") as f:
                    return self._json(200, {"items": json.load(f)})
            except Exception:
                return self._json(200, {"items": []})
        if p == "/api/themes":
            return self._json(200, {"themes": [{"id": k, "label_ar": v["label_ar"],
                                                "bg": v["bg"], "chalk": v["chalk"]}
                                               for k, v in themes_mod.THEMES.items()],
                                    "default": themes_mod.DEFAULT})
        if p == "/api/generated":
            return self._json(200, {"items": self._gen_list()})
        m = re.match(r"^/generated/([A-Za-z0-9._-]+)\.svg$", p)
        if m:
            fp = os.path.join(GEN, m.group(1) + ".svg")
            if os.path.exists(fp):
                return self._send(200, open(fp, "rb").read(), "image/svg+xml; charset=utf-8")
            return self._json(404, {"error": "not_found"})
        if p == "/data/index.json":
            try:
                with open(INDEX_FILE, "rb") as f:
                    return self._send(200, f.read(), "application/json; charset=utf-8")
            except OSError as e:
                return self._json(404, {"error": "no_index", "path": INDEX_FILE,
                                        "detail": e.strerror or repr(e)})
        m = re.match(r"^/svg/([A-Za-z0-9._-]+)\.svg$", p)
        if m:
            fp = os.path.join(SVG_DIR, m.group(1) + ".svg")
            if os.path.exists(fp):
                return self._send(200, open(fp, "rb").read(), "image/svg+xml; charset=utf-8")
            return self._json(404, {"error": "no_svg", "id": m.group(1)})
        if p == "/api/library":
            try:
                return self._json(200, search_library(qs.get("q", [""])[0],
                                                      int(qs.get("limit", ["60"])[0])))
            except Exception as e:
                return self._json(503, {"error": "library_unreachable", "detail": repr(e)[:120]})
        return self._json(404, {"error": "not_found"})

    def _gen_list(self):
        try:
            with open(GEN_INDEX, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _read_json(self, maxb=400000):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > maxb:
            return None
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return None

    def _do_gate(self):
        d = self._read_json() or {}
        svg = d.get("svg") or ""
        if not svg.strip():
            return self._json(400, {"error": "no_svg"})
        return self._json(200, gate_mod.check(svg, d.get("kind") or "line-illustration"))

    def _do_generate(self):
        d = self._read_json() or {}
        desc = (d.get("desc") or "").strip()
        if not desc:
            return self._json(400, {"error": "no_desc"})
        ip = self.headers.get("CF-Connecting-IP") or self.client_address[0]
        if not allowed(ip):
            return self._json(429, {"error": "rate_limited", "per_hour": MAX_PER_HOUR})
        try:
            r = describe_mod.describe(desc, DATA)
        except Exception as e:
            return self._json(500, {"error": "describe_crashed", "detail": repr(e)[:200]})
        if not r.get("ok"):
            return self._json(200, {"ok": False, "reason": r.get("reason"),
                                    "reason_code": r.get("reason_code"),
                                    "suggestions": r.get("suggestions", [])})
        g = gate_mod.check(r["svg"], "line-icon")
        th = (d.get("theme") or themes_mod.DEFAULT)
        if th not in themes_mod.names():
            return self._json(400, {"error": "bad_theme", "themes": themes_mod.names()})
        r["svg"] = themes_mod.apply(r["svg"], th)
        res = {"ok": bool(g["ok"]), "id": r["id"], "name_ar": r["name_ar"],
               "name_en": r["name_en"], "score": r["score"], "why": r["why"],
               "gate": g, "desc": desc, "kind": "line-icon",
               "theme": th, "bg": themes_mod.background(th)}
        if not g["ok"]:
            res["reason"] = "الرسمة رسبت في الستة نقاط"
            return self._json(200, res)
        gid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        try:
            os.makedirs(GEN, exist_ok=True)
            with open(os.path.join(GEN, gid + ".svg"), "w", encoding="utf-8") as f:
                f.write(r["svg"])
            items = self._gen_list()
            items.insert(0, {"id": gid, "asset": r["id"], "name_ar": r["name_ar"],
                             "name_en": r["name_en"], "desc": desc,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                             "paths": next((x["value"] for x in g["points"]
                                            if x["name"] == "سقف المسارات"), 0)})
            with _lock:
                with open(GEN_INDEX, "w", encoding="utf-8") as f:
                    json.dump(items[:500], f, ensure_ascii=False, indent=1)
        except OSError as e:
            return self._json(500, write_error(e, GEN))
        res["generated_id"] = gid
        res["svg_url"] = "/generated/%s.svg" % gid
        res["svg"] = r["svg"]
        return self._json(200, res)

    def _do_vs_import(self):
        """يستقبل JSONL خام أو {"records":[...]} — يتحقق قبل أي تخزين."""
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > 4 * 1024 * 1024:
            return self._json(400, {"error": "bad_size", "max_mb": 4})
        raw = self.rfile.read(n).decode("utf-8", "replace")
        recs = []
        try:
            d = json.loads(raw)
            recs = d.get("records") if isinstance(d, dict) else d
        except Exception:
            for line in raw.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    recs.append(json.loads(line))
                except Exception:
                    pass
        if not isinstance(recs, list) or not recs:
            return self._json(400, {"error": "no_records"})
        results, kept = [], []
        for r in recs:
            res = vs_schema.check(r)
            results.append({"id": res["id"], "ok": res["ok"], "family": res["family"],
                            "failed": [{"name": p["name"], "why": p["why"]}
                                       for p in res["points"] if p["pass"] is False],
                            "points": res["points"]})
            if res["ok"]:
                kept.append(dict(r, family=res["family"]))
        if kept:
            os.makedirs(VS, exist_ok=True)
            old = []
            try:
                with open(VS_INDEX, encoding="utf-8") as f:
                    old = json.load(f)
            except Exception:
                pass
            by_id = {x["id"]: x for x in old}
            for k in kept:
                by_id[k["id"]] = k
            with _lock:
                with open(VS_INDEX, "w", encoding="utf-8") as f:
                    json.dump(sorted(by_id.values(), key=lambda x: x["id"]), f,
                              ensure_ascii=False, indent=1)
        return self._json(200, {"received": len(recs), "kept": len(kept),
                                "rejected": len(recs) - len(kept), "results": results})

    def _do_plan(self):
        d = self._read_json() or {}
        desc = (d.get("desc") or "").strip()
        if not desc:
            return self._json(400, {"error": "no_desc"})
        ip = self.headers.get("CF-Connecting-IP") or self.client_address[0]
        if not allowed(ip):
            return self._json(429, {"error": "rate_limited", "per_hour": MAX_PER_HOUR})
        try:
            pl = plan_mod.plan(desc, DATA)
        except Exception as e:
            return self._json(500, {"error": "plan_crashed", "detail": repr(e)[:200]})
        if not pl.get("ok"):
            return self._json(200, pl)
        r = compose_mod.compose({"parts": pl["parts"], "size": pl.get("size", 512)}, DATA,
                                require_anchor=False)
        if not r.get("ok"):
            return self._json(200, {"ok": False, "plan": pl, "error": r.get("error")})
        g = gate_mod.check(r["svg"], "line-illustration")
        out = {"ok": bool(g["ok"]), "plan": pl, "paths": r["paths"], "gate": g}
        if g["ok"]:
            gid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
            os.makedirs(GEN, exist_ok=True)
            with open(os.path.join(GEN, gid + ".svg"), "w", encoding="utf-8") as f:
                f.write(r["svg"])
            out.update(generated_id=gid, svg_url="/generated/%s.svg" % gid, svg=r["svg"])
        return self._json(200, out)

    def _do_compose(self):
        d = self._read_json() or {}
        if not (d.get("parts") or []):
            return self._json(400, {"error": "no_parts"})
        ip = self.headers.get("CF-Connecting-IP") or self.client_address[0]
        if not allowed(ip):
            return self._json(429, {"error": "rate_limited", "per_hour": MAX_PER_HOUR})
        th = (d.get("theme") or themes_mod.DEFAULT)
        if th not in themes_mod.names():
            return self._json(400, {"error": "bad_theme", "themes": themes_mod.names()})
        r = compose_mod.compose(d, DATA)
        if not r.get("ok"):
            return self._json(200, {"ok": False, "error": r.get("error")})
        r["svg"] = themes_mod.apply(r["svg"], th)
        g = gate_mod.check(r["svg"], "line-illustration")
        res = {"ok": bool(g["ok"]), "parts": r["parts"], "missing": r["missing"],
               "paths": r["paths"], "gate": g, "theme": th,
               "bg": themes_mod.background(th)}
        if not g["ok"]:
            res["error"] = "الرسمة رسبت في الستة نقاط"
            return self._json(200, res)
        gid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        os.makedirs(GEN, exist_ok=True)
        with open(os.path.join(GEN, gid + ".svg"), "w", encoding="utf-8") as f:
            f.write(r["svg"])
        res["generated_id"] = gid
        res["svg_url"] = "/generated/%s.svg" % gid
        res["svg"] = r["svg"]
        return self._json(200, res)

    def do_POST(self):
        try:
            return self._post()
        except Exception as e:                      # مفيش رد فاضي ولا HTML
            import traceback
            traceback.print_exc()
            return self._json(500, {"error": "unhandled", "detail": repr(e)[:300]})

    def _post(self):
        u = urlparse(self.path)
        if u.path == "/api/plan":
            return self._do_plan()
        if u.path == "/api/compose":
            return self._do_compose()
        if u.path == "/api/vs-import":
            return self._do_vs_import()
        if u.path == "/api/gate":
            return self._do_gate()
        if u.path == "/api/generate":
            return self._do_generate()
        if u.path != "/api/convert":
            return self._json(404, {"error": "not_found"})
        ctype = self.headers.get("Content-Type", "")
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > 20 * 1024 * 1024:
            return self._json(400, {"error": "bad_size", "max_mb": 20})
        ip = self.headers.get("CF-Connecting-IP") or self.client_address[0]
        if not allowed(ip):
            return self._json(429, {"error": "rate_limited", "per_hour": MAX_PER_HOUR})
        body = self.rfile.read(length)
        m = re.search(r'boundary="?([^";]+)"?', ctype)
        if "multipart/form-data" not in ctype or not m:
            return self._json(400, {"error": "need_multipart"})
        boundary = ("--" + m.group(1)).encode()
        parts = body.split(boundary)
        data = None
        for part in parts:
            if b"filename=" in part:
                idx = part.find(b"\r\n\r\n")
                if idx > 0:
                    data = part[idx + 4:].rstrip(b"\r\n--")
                    break
        if not data:
            return self._json(400, {"error": "no_file"})
        job_id = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        job = {"id": job_id, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "bytes_in": len(data)}
        try:
            sys.path.insert(0, HERE)
            import convert as conv
            res = conv.convert(data, JOBS, job_id)
        except Exception as e:
            res = {"ok": False, "error": "crash", "detail": repr(e)[:200]}
        job.update(res)
        if res.get("ok"):
            job["svg_url"] = "/jobs/%s.svg" % job_id
            job["png_url"] = "/jobs/%s.png" % job_id
        save_job(job)
        if not res.get("ok"):
            return self._json(200 if res.get("error") == "missing_deps" else 422, job)
        return self._json(200, job)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8100
    for d in (JOBS, GEN):
        try:
            os.makedirs(d, exist_ok=True)
        except OSError as e:
            print("!! مجلد مش قابل للإنشاء: %s (%s) — التوليد هيفشل" % (d, e))
    if not _writable(DATA):
        print("!! %s مش قابل للكتابة لـ%s (مالكه %s, mode %s) — التوليد هيفشل"
              % (DATA, getpass.getuser(), _owner(DATA), _perm(DATA)))
    print("svg.allama.online on :%d · data %s" % (port, DATA))
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
