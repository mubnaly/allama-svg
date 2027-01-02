# svg.allama.online + رفع الأصول — bundle جاهز

المحتوى: ١٠٠ رسمة SVG بعقد الستايل + `data/index.json` (الفهرس) + خدمة واحدة
بتقدّم الموقع والـAPI + سكربت رفع على `assets.allama.online`.

```
data/index.json        الفهرس (١٠٠ أصل، kind/animation لكل واحد)
svg/                   ١٠٠ ملف SVG
api_server.py          الخدمة (python3 stdlib فقط): / /health /manifest /search /asset/<id>
site.html              المعرض
install.sh             التركيب على السيرفر (systemd + location واحدة في nginx)
upload_assets.py       رفع الـ١٠٠ على assets.allama.online عبر POST /ingest
```

## ١) تركيب svg.allama.online على السيرفر (وكيل الرانرز)

```bash
tar xzf svg-bundle.tar.gz && cd deploy
sudo DOMAIN=svg.allama.online PORT=8100 ./install.sh
```

- بيحط الملفات في `/var/www/moodle/landing/svg.allama.online/` (قاعدة RULES.md رقم ٤)،
  والخدمة `allama-svg.service` على `127.0.0.1:8100`.
- بيضيف **ملف واحد جديد** في `/etc/nginx/conf.d/svg.allama.online.conf` — مفيش لمس لأي
  ملف قديم. الشهادة بتتقرأ من أول `ssl_certificate` في `sites-enabled`، ولو ملقاهاش
  بيقف من غير ما يلمس nginx.
- التحقق: `curl -s http://127.0.0.1:8100/health` → `{"status":"ok","total":100}`.

## ٢) رفع الـ١٠٠ على assets.allama.online

```bash
export ASSETS_TOKEN=$(sudo cat /etc/allama-assets/token)
python3 upload_assets.py --base https://assets.allama.online --dry-run   # تجربة
python3 upload_assets.py --base https://assets.allama.online             # رفع
```

كل أصل: `type=illustrations` · `license=OURS` · `source=urn:allama:svg/v1/<id>` ·
`author=Allama`. الـmultipart زي ما `API.md` بتاع المكتبة بيقول، والـdedupe تلقائي.

## ٣) الـAPI اللي المونتاج بيستخدمه

```
GET /search?q=دورق&group=علوم&kind=line&limit=40
GET /asset/<id>            ← الملف نفسه (image/svg+xml)
GET /asset/<id>/meta
GET /manifest              ← الفهرس كامل للعمل أوفلاين
GET /health
```

`kind:"line"` + `animation:"draw"`، و`kind:"traced"` + `animation:"fade"` — المونتاج
بيقرا الحقلين، مش بيخمّن الحركة.

## ٤) اللي لسه

- vhost/DNS: لسه محتاج كلاودفلير + الـvhost (شغل وكيل الرانرز).
- `line_ingest` على مكتبة فيديوسكرايب: مستني ملفات `/opt/assets/videoscribe` ترجع من الرانر.

## ٥) مكتبة فيديوسكرايب (لما الـRAR ترجع)

بعد فك `/opt/assets/videoscribe`:

```bash
python3 classify_svgs.py --root /opt/assets/videoscribe/unpacked \
        --json /tmp/vs-classify.json --csv /tmp/vs-classify.csv
```

بيطلع: كام ملف عدّى بوابة `line`، وكام فشل ولكل واحد سببه
(`filled_only` · `paths_gt_12` · `colors_gt_3` · `has_fill` · `malformed` …).
الملفين صغيرين وينفعع يتبعتوا زي ما هما.

**صور (لو دخلت صور في المستقبل):**
```bash
python3 line_ingest.py <مجلد الصور> /opt/allama-svg/ingested     # للرسم الخطي النضيف
python3 traced_ingest.py --in <صورة> --id <معرّف> --license CC0-1.0 \
        --source <URL> --author <اسم>                             # للصور
```
