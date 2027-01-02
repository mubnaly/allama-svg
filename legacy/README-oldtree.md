# أرشيف svgproj — الشجرة اللي قبل allama-svg

النسخة القديمة من خدمة المكتبة وأدواتها. **مفيش git هنا قبل كده** — ده أول تسجيل ليها،
عشان أي حاجة شغالة على السيرفر يكون لها نسخة وتاريخ ورجوع.

**`deploy/api_server.py`** — السيرفر القديم (standalone):
`/` · `/health` · `/manifest` · `/search` · `/asset/<id>` · `/asset/<id>/meta` · بورت افتراضي 8100.
**اتجاوزه** `allama-svg/app/server.py` (نفس الدور + `/api/convert` · `/api/library` · `/api/generate` · `/api/compose`).

**٧ أدوات CLI** (مش خدمات): `classify_svgs` · `line_ingest` · `review_sheet` · `stroke_convert` ·
`traced_batch` · `traced_ingest` · `upload_assets`.
لكل واحدة بديل أحدث في `allama-svg/tools/`: `recolour_batch` · `ingest_library` · `colour_check` · `vs_pipeline`.

**قرار:** أي خدمة شغالة لازم تبقى في git. الخدمة على 8100 بتشغّل `api_server.py` من هنا —
مش من الريبو الجديد. مصيرها قرار مالك الهوست.

## إضافة (٢ يناير): `gen/` و`assets-ops/` و`svgapp/`
اتضافوا بعد ما اتلقّى إن فيهم كود مش في git:
- **`gen/`** — **مولّد الـ١٠٨ رسمة المرسومة** في المكتبة (`build.py` بيبني ويتحقق ويعمل تقرير، و`shapes*.py` و`prim.py` هي الأشكال). **ده مصدر أصولنا المرسومة — من غيره الرسم مش قابل لإعادة التوليد.**
- **`assets-ops/`** — `verify_library.py` (بوابة قبل ما المكتبة تفتح) · `orphan_audit.py` · `legacy_resolver.py` · `deploy_frozen.sh`.
- **`svgapp/`** — نسخة أقدم من صفحة الموقع (`index.html` + `install-svg-page.sh` + ٣ سكربتات).

**مش متضمّن:** `out/` (٣٧١ ملف مخرجات، فيها نسخ مكررة من `tools/` و`gen/` — `out/bundle*`) · `samples/` · `vtest/` · `vtest10/` (مخرجات اختبار) · أي `data/`.
