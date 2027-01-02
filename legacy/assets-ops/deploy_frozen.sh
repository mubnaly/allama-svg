#!/usr/bin/env bash
# نشر المكتبة ببيانات مجمّدة — ممنوع إعادة البناء على السيرفر.
# الاستخدام: sudo ./deploy_frozen.sh /path/library-data.tar.gz
set -euo pipefail
TAR="${1:?محتاج مسار library-data.tar.gz}"
DATA_DIR="${DATA_DIR:-/opt/allama-assets/library}"
SERVICE="${SERVICE:-allama-assets}"
HERE="$(cd "$(dirname "$0")" && pwd)"

echo "== نسخة احتياطية من الحالة الحالية"
STAMP="$(date +%Y%m%d-%H%M%S)"
sudo cp -a "$DATA_DIR" "/opt/allama-assets/backup-$STAMP" 2>/dev/null || echo "   (مفيش داتا قديمة)"
echo "   النسخة: /opt/allama-assets/backup-$STAMP"

echo "== وقف الخدمة"
sudo systemctl stop "$SERVICE" 2>/dev/null || true

echo "== فك البيانات المجمّدة فوق المكان"
sudo mkdir -p "$DATA_DIR"
sudo tar xzf "$TAR" -C "$(dirname "$DATA_DIR")"

echo "== تشغيل الخدمة"
sudo systemctl start "$SERVICE"

echo "== بوابة الفحص: العدد المتوقع مقابل الفعلي"
sleep 3
python3 "$HERE/verify_library.py" --base "${BASE:-http://127.0.0.1:8099}" --expected "$HERE/expected.json" || {
  echo "!! المكتبة مش مطابقة — الخدمة اتسابت شغالة محليًا بس، ومانفعش تفتح للعامة."
  exit 1
}
echo "== تمام"
