# legacy/ — الشجرة اللي قبل allama-svg

كود قديم كان شغّال على السيرفر ومكانش في git. **اتحط هنا بقصد** عشان يبقى في نفس ريبو
المكتبة اللي هو ولّدها، مش في أرشيف منفصل.

| المجلد | إيه ده | الحالة |
|---|---|---|
| `gen/` | **مولّد الـ١٠٨ رسمة المرسومة** (`build.py` · `shapes*.py` · `prim.py`) | **حيوي** — من غيره الـ١٠٨ مش قابلة لإعادة التوليد |
| `deploy/` | `api_server.py` (السيرفر القديم، ٨١٠٠) + ٧ أدوات CLI | متجاوز بـ`app/server.py` و`tools/` |
| `assets-ops/` | `verify_library.py` · `orphan_audit.py` · `legacy_resolver.py` · `deploy_frozen.sh` | أدوات تشغيل على المخزن |
| `svgapp/` | نسخة أقدم من صفحة الموقع | متجاوزة بـ`app/` |

**`gen/` مش أرشيف — ده مصدر.** أي تعديل على الـ١٠٨ رسمة (سماكة، لون، إضافة) لازم يبدأ من هنا،
مش من الـSVG المحفوظ في `data/svg/`.

**مفيش حاجة في `legacy/` بتتستورد من الخدمة.** `install.sh` بينسخ `app/*.py` بس،
و`server.py` بيستورد `gate · vs_schema · compose · themes · plan · describe · convert`.
