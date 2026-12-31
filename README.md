# allama-svg

صفحة واحدة مفتوحة: تحوّل صورة لـSVG بعقد الستايل بتاعنا، وتعرض مكتبة الـSVG
اللي عندنا مع البحث. **مفيش توكنز، ومفيش اعتماد على `mutms` ولا `dashy45`.**
الريبو ده مستقل بالكامل: بيقرا من `assets.allama.online` (API عام) وبس.

- **الصفحة:** https://svg.allama.online
- **المكتبة اللي بتقرا منها:** https://assets.allama.online

## الأرقام اللي بتظهر في الصفحة
| | |
|---|---:|
| إجمالي SVG | ٨٣٣٤ |
| **بتاعتنا (ترخيص OURS)** | **٧٣** |
| مرخّصة من Lucide/Tabler | ٨٢٦١ |

الصفحة بتجيب الأرقام من `/manifest` بتاع المكتبة كل ١٠ دقايق، فبتفضل صح لوحدها.

## الطريقة اللي بنشتغل بيها

### ١) تصنيف الأصل: `line` ولا `traced`
كل صورة بتدخل من مسارين، والفرق مش شكلي — ده اللي بيحدد الحركة في المونتاج.

**`line` — رسم خطي نضيف، بيتـرسم تدريجيًا (`animation: draw`)**
- حبر → هيكل (`skeletonize`) → قص الأطراف الميتة → مسارات خط.
- البوابة: تغطية الهيكل ≥ **٠.٨٥** · تطابق الحبر IoU ≥ **٠.٦٠** ·
  مسارات أقصر من ٢٥ وحدة ≤ **١٥٪**.
- السقف: طول حبر ≤ **٢٢٠٠** وحدة · ≤ **١٠٠** مسار.
- السقف ده محسوب من ٨ ثواني: وسيط رسماتنا ١١٢٢ وحدة حبر، والسقف ضعفها.

**`traced` — صورة أو حفر، بتظهر بـfade (`animation: fade`)**
- vtracer بإعداد `color_precision=7 · layer_difference=20 · filter_speckle=16 ·
  max_colors=32`.
- ≤ **٤٠٠** مسار وPSNR ≥ **٢٤.٥** → `usage: illustration`.
- ≤ **٢٠٠٠** مسار (حفر) → `usage: background` + مراجعة بصرية إجبارية.
- **مفيش حد PSNR للحفر** — PSNR بيقيس تشغيل البكسل، والحفر لما تتحول لمتجهات
  مفروض تبان مختلفة. الرقم بيوهم بالدقة.

### ٢) ليه `0/11` على الصور الحقيقية
جرّبنا مسار `line` على ١١ صورة حقيقية (اسكتشات وحفر): **صفر عدّت البوابة**.
ونفس الكود على رسوماتنا النضيفة: **٣/٣ عدّت** (الدورق في ٥ مسارات، IoU ٠.٨١).
يعني الأداة شغالة والمدخل هو الغلط — فالصور بتروح `traced` بالرفض، وده التصميم.

### ٣) الحماية
سقف حجم **٢٠ ميجا**، وسقف **٣٠ تحويل في الساعة لكل IP** (`MAX_PER_HOUR`).
مفيش تسجيل دخول ومفيش توكن — الحماية للديسك بس.

## التشغيل محليًا
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r app/requirements.txt
SVG_DATA=./data python3 app/server.py 8100
# http://127.0.0.1:8100
```

## التنصيب على السيرفر
```bash
sudo DOMAIN=svg.allama.online ./install.sh              # ملفات + خدمة فقط
sudo DOMAIN=svg.allama.online ./install.sh --with-nginx # وnginx كمان
```
- الملفات: `/var/www/moodle/landing/svg.allama.online/` · البيانات: `/opt/allama-svg/`
- الخدمة: `allama-svg-page.service` على البورت اللي الـvhost بيوجّه عليه
  (السكربت بيقراه من `/etc/nginx/conf.d/<domain>.conf` لو موجود).
- **الـvhost الافتراضي مايتلمسش**: لو الملف موجود، السكربت بيقوله ويسيبه.

## الـAPI
```
GET  /health
POST /api/convert        multipart: image=<file>   → {ok, mode, paths, psnr, svg_url, png_url}
GET  /api/jobs           آخر التحويلات (محفوظة على الديسك)
GET  /api/jobs/<id>
GET  /jobs/<id>.svg      الملف
GET  /jobs/<id>.png      المعاينة
GET  /api/library?q=     بحث + الأعداد
```

## حالات معروفة
- **التحويل محتاج بايثون + numpy/pillow/vtracer/resvg-py/scikit-image/scipy.**
  لو مش متسطّبين، تبويب المكتبة بيفضل شغال، والتحويل بيرجّع رسالة «مش متسطّب»
  بالحزم الناقصة بالاسم — **مش بيفشل بصمت**.
- أسماء عربية جوه مكتبة الأصول فيها أخطاء (مثلاً `ico_a-b-off` اسمه «تجربة»).
  دي جاية من قاموس الترجمة في المكتبة، مش من الصفحة.

## توليد من وصف (بدون موديل)

`app/describe.py` — وصف عربي/إنجليزي → أقرب رسمة من مكتبتنا عبر مطابقة
`name_ar`/`name_en`/`tags_ar`. مفيش توليد حر: الوصف اللي مالوش مطابقة كافية
بيترفض ومعاه أقرب ٣ اقتراحات.

`app/gate.py` — الستة نقاط كفلتر أوتوماتيك، بتشتغل قبل أي حفظ:
1. `viewBox` مربّع 512
2. مفيش `text`/`image`/`filter`/`gradient`/`transform`/`use`
3. سقف المسارات — `line-icon` ١٢ · `line-illustration` ٤٠٠ · `traced` ٢٠٠٠
   (`traced`: أي نسبة أبعاد، أقصى ضلع 1024 — الباقي مربّع 512)
4. `stroke` لكل شكل و`fill="none"` للـ`line`
5. سقف الألوان (٣ للـ`line` · ٣٢ للـ`traced`)
6. مفيش مسار فاضي (أقل من نقطتين)

### الـAPI
- `POST /api/generate` — `{"desc": "..."}` → رسمة + نتيجة النقاط الستة، وبتتحفظ في `data/generated/` مع الوصف
- `POST /api/gate` — `{"svg": "...", "kind": "line|traced"}` → النقاط الستة بس
- `GET /api/generated` · `GET /generated/<id>.svg`

### تحويل صورة
`app/strokepath.py::raster_to_line_svg(image, ...)` — صورة → SVG خطي، أو رفض برقم.

## سلم السُمك (`strokepath.STROKE_512`)

| الكادر | 1024 (مقاس) | 512 (المستخدم) |
|---|---|---|
| `character` شخصية كاملة | ٦–٩ | ٣.٨ |
| `body` نص الجسم | ٨–١١ | ٤.٨ |
| `portrait` بورتريه مقرّب | ١٥ | ٧.٥ |
| `foreground` إيد/أداة في المقدمة | ٢٢ | ١١ |
| `icon` / `icon-med` / `icon-thick` (أصولنا) | ٨ / ١٢ / ١٦ | ٤ / ٦ / ٨ |

الكادر هو اللي بيحدد السُمك، مش الوصف.

القيمة الافتراضية من الكود حسب `role`، مش من الوصف.

## التتبع بدقة أعلى

`raster_to_line_svg(..., work=3, tol=0.5)` — التتبع على `work×` الدقة ثم قسمة
الإحداثيات. `work=1` بيدي وش بلا عين وإيد كتلة؛ `work=3` بيرجّع العين والإبهام.
`tol` مش هو الرافعة: من ٠.٣ لـ١.٦ على `work=1` نفس الـ٣٤ مسار بالظبط.

## ستايل المكتبة (chalk)

`app/chalkstyle.py` — نفس ستايل `assets-library/tools/chalk.py` بالحرف:
`<style>` بكلاسات `s1..s6` (stroke) و`f1..f6` (fill) على متغيرات
`--chalk`/`--accent*`، و`<defs><filter id="chalk">` بـ`feTurbulence`
(fractalNoise · baseFrequency 0.9 · 3 octaves · seed 4) + `feDisplacementMap`
(scale 2.4 · R/G). كل مسار: `class="s1"` و`fill="none"`. مفيش لون hex في المخرج.

الفلتر الوحيد المسموح في العقد: `filter id="chalk"` بعنصرين دول بالظبط.
أي id تاني أو primitive تاني → رفض.

> `resvg` مش بيفكّ `var(--x,#hex)` — المعاينة السريعة لازم تفك المتغيرات الأول.
> المتصفح بيفكها عادي.

## التركيب

`app/compose.py` + `POST /api/compose` — خطة أجزاء (id · x · y · scale · z ·
anchor · mirror) → SVG واحد. التحويل في بايثون، مفيش `<g transform>`.
`anchor`: center · bottom-center · top-center · left-center · right-center.
`real_size` لسه مش منفّذ — محتاج مقاس حقيقي لكل جزء.
