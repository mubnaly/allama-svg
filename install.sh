#!/usr/bin/env bash
# svg.allama.online — صفحة التحويل والمكتبة. مابيلمسش nginx غير بـ--with-nginx.
set -euo pipefail
DOMAIN="${DOMAIN:-svg.allama.online}"
SRC="$(cd "$(dirname "$0")" && pwd)"
APP="/opt/allama-svg"
WEB="/var/www/moodle/landing/${DOMAIN}"
WITH_NGINX=0; [ "${1:-}" = "--with-nginx" ] && WITH_NGINX=1

# البورت: لو فيه vhost قديم، نستخدم البورت اللي بيوجّه عليه عشان الـ502 يتصلح
PORT="${PORT:-}"
if [ -z "$PORT" ]; then
  VH="/etc/nginx/conf.d/${DOMAIN}.conf"
  if [ -f "$VH" ]; then
    PORT="$(grep -oE 'proxy_pass[[:space:]]+http://127\.0\.0\.1:[0-9]+' "$VH" | grep -oE '[0-9]+$' | head -1 || true)"
    echo "== vhost موجود · بيوجّه على بورت: ${PORT:-غير معروف}"
  fi
  PORT="${PORT:-8100}"
fi
echo "== البورت: $PORT"

echo "== الملفات → $WEB و $APP"
sudo mkdir -p "$WEB" "$APP/jobs" "$APP/venv"
sudo cp "$SRC"/app/*.py "$SRC/index.html" "$WEB/" 2>/dev/null || \
  sudo cp "$SRC"/app/*.py "$WEB/"
sudo cp "$SRC/app/index.html" "$WEB/" 2>/dev/null || true
# بيانات المكتبة المحلية — من غيرها /api/generate بيرجع library_missing
if [ -d "$SRC/data" ]; then
  sudo mkdir -p "$WEB/data"
  sudo cp -r "$SRC/data/." "$WEB/data/"
  # النسخ بيحصل وانت root، فالملكية بتطلع root والخدمة شغالة بwww-data.
  # الـchown هنا جنب النسخ بالظبط: أي سطر بيفشل بعده (زي requirements.txt اللي
  # مكانه app/) كان بيوقف السكربت قبل الـchown اللي تحت، فالملكية تفضل root.
  sudo chown -R www-data:www-data "$WEB/data"
  bad="$(find "$WEB/data" -maxdepth 1 ! -user www-data | head -1)"
  if [ -n "$bad" ]; then
    echo "!! الملكية لسه مش www-data: $bad"; exit 1
  fi
  echo "== data: $(ls "$WEB/data/svg" 2>/dev/null | wc -l) رسمة + index.json"
fi
# requirements.txt عاش في جذر الريبو وبعدين اتنقل لـapp/. السطر ده كان بياخد
# الملف من مكان واحد، فلما اتنقل بقى cp بيفشل و set -e بيقتل السكربت هنا بالظبط:
# النسخ اللي فوق كان خلص (بملكية root) والـchown اللي تحت عمره ما اشتغل.
REQ="$SRC/requirements.txt"
[ -f "$REQ" ] || REQ="$SRC/app/requirements.txt"
sudo cp "$REQ" "$WEB/"
# اتقاس على coreutils 8.32: chown -R مش بيمشي على اللينكات اللي جوه الشجرة
# (بيتعامل مع اللينك نفسه). اللي بيمشي على اللينك هو لما اللينك يبقى argument،
# و $WEB و $APP مش لينكات. فالـ-R هنا سايبينه زي ما هو.
sudo chown -R www-data:www-data "$WEB" "$APP" 2>/dev/null || true

echo "== بيئة بايثون (deps التحويل)"
if [ ! -x "$APP/venv/bin/python" ]; then sudo python3 -m venv "$APP/venv"; fi
sudo "$APP/venv/bin/pip" install --quiet --upgrade pip
sudo "$APP/venv/bin/pip" install --quiet -r "$WEB/requirements.txt" || {
  echo "!! pip فشل — الصفحة هتشتغل بتبويب المكتبة بس، والتحويل هيرجّع «مش متسطّب»"; }

echo "== الخدمة"
sudo tee /etc/systemd/system/allama-svg-page.service >/dev/null <<UNIT
[Unit]
Description=Allama SVG page (${DOMAIN})
After=network.target
[Service]
Type=simple
WorkingDirectory=${WEB}
Environment=SVG_DATA=${WEB}/data
Environment=ASSETS_BASE=https://assets.allama.online
ExecStart=${APP}/venv/bin/python ${WEB}/server.py ${PORT}
Restart=always
User=www-data
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now allama-svg-page

if [ "$WITH_NGINX" = "1" ]; then
  CONF="/etc/nginx/conf.d/${DOMAIN}.conf"
  if [ -f "$CONF" ]; then echo "   vhost موجود — مش هلمسه: $CONF"; else
    CERT="${TLS_CERT:-$(grep -rhs 'ssl_certificate ' /etc/nginx/sites-enabled/ | head -1 | awk '{print $2}' | tr -d ';')}"
    KEY="${TLS_KEY:-$(grep -rhs 'ssl_certificate_key ' /etc/nginx/sites-enabled/ | head -1 | awk '{print $2}' | tr -d ';')}"
    [ -z "$CERT" ] && { echo "!! مفيش شهادة TLS"; exit 1; }
    sed -e "s|__CERT__|${CERT}|" -e "s|__KEY__|${KEY}|" -e "s|__PORT__|${PORT}|" \
        "$SRC/nginx/${DOMAIN}.conf" | sudo tee "$CONF" >/dev/null
    sudo nginx -t && sudo systemctl reload nginx
  fi
else
  echo "   nginx: متلمسش. الملف الجاهز: $SRC/nginx/${DOMAIN}.conf (__PORT__=${PORT})"
fi

echo "== تحقق"
sleep 2
curl -s "http://127.0.0.1:${PORT}/health" | head -c 300; echo
echo "== المكتبة اللي الخدمة بتقراها فعلاً: ${WEB}/data"
echo "   رسمة: $(ls "${WEB}/data/svg" 2>/dev/null | wc -l) · فهرس: $([ -f "${WEB}/data/index.json" ] && echo موجود || echo ناقص)"
curl -s -X POST "http://127.0.0.1:${PORT}/api/generate" -H 'Content-Type: application/json' \
  -d '{"desc":"ميكروسكوب"}' | head -c 200; echo
