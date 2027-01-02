# عمليات مكتبة الأصول — النشر المجمّد، بوابة الفحص، راوت التوافق

## المشكلة اللي اتكشفت
المكتبة الشغالة اتعاد بناؤها وقت النشر (`generated_at` = 2026-12-31T12:17:55+0100)،
مش اتنقلت مجمّدة. إعادة البناء:
- بتنزّل صور Wikimedia من جديد، وأي صورة تفشل أو ترخيصها مش نضيف بتتسيب → **١٠٣ → ٦٦**
- بتولّد الرسومات من `chalk_shapes.py` الحالي → **٨٠ → ٧٣**
- مابتعرّفش الأصوات والفيديو اللي اتضافوا وقت التشغيل → **٢ → ٠** و**١ → ٠**

النتيجة: **٤٧ أصل ناقص** في كل نشر، ومفيش أي إشارة.

## ١) النشر بالبيانات المجمّدة
```bash
sudo ./deploy_frozen.sh /path/library-data.tar.gz
```
بيعمل نسخة احتياطية، بيفك البيانات المجمّدة، بيشغّل الخدمة، وبعدين **بيشغّل بوابة الفحص**.
لو الفحص فشل، السكربت بيخرج بـ1 وبيقول إن المكتبة ماتفتحش.

## ٢) بوابة الفحص
```bash
python3 verify_library.py --base https://assets.allama.online
```
بيطابق الإجمالي + كل نوع + كل ترخيص مع `expected.json`، وبيطبع كل فرق.
**أي فرق = exit 1.** مخرجه على الشغال دلوقتي:
`متوقع 8463 · فعلي 8416` — photos −37 · illustrations −7 · audio −2 · video −1.

## ٣) استرجاع الـ٤٧ (لو الملفات لسه على القرص)
```bash
python3 orphan_audit.py --library /opt/allama-assets/library --base http://127.0.0.1:8099
```
بيطلّع كل ملف موجود على القرص ومش في الفهرس. لو الأربعينات موجودين، ترجيعهم =
إعادة فهرسة، مش تنزيل تاني.

## ٤) راوت التوافق للروابط القديمة
```bash
python3 legacy_resolver.py 8198       # ثم nginx/legacy.conf جوه بلوك assets
```
- **مطابقة بالاسم بالظبط** (`/<type>/<name>.<ext>` → نفس الاسم في المكتبة) → **302** على
  `https://assets.allama.online/asset/<id>`.
- مفيش مطابقة → **404** ومعاه `candidates` (للمطوّر بس). **مستحيل يرجّع أصل غلط.**
- التطبيع الوحيد المسموح: حالة الحروف، والشرطة/الشرطة السفلية، والامتداد.

جرّبته على المكتبة الحقيقية:
```
illustrations/laboratory-flask.svg → 302 /asset/ilu_laboratory-flask
backgrounds/black-chalkboard.png   → 302 /asset/bg_black-chalkboard
icons/school.svg                   → 302 /asset/ico_school
photos/atom-model.png              → 302 /asset/pho_atom-model
illustrations/education_learning.svg → 404 + candidates: []
illustrations/laboratory-flask-2.svg → 404 + 5 اقتراحات
```
