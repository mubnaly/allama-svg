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
# nginx on this host is the NPM container: its vhosts live under
# /srv/docker/npm/data/nginx/proxy_host, not /etc/nginx/conf.d. Read the port from
# whichever vhost actually names this domain, so a reinstall cannot move the service
# onto a port another service already holds.
for NPM in /srv/docker/npm/data/nginx/proxy_host/*.conf; do
  [ -f "$NPM" ] || continue
  grep -qE "server_name[[:space:]]+${DOMAIN};" "$NPM" 2>/dev/null || continue
  NP="$(grep -oE 'proxy_pass[[:space:]]+http://[0-9.]+:[0-9]+' "$NPM" | grep -oE '[0-9]+$' | head -1 || true)"
  [ -n "$NP" ] && { PORT="$NP"; echo "== NPM vhost · بيوجّه على بورت: $PORT"; }
done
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
  echo "== data: $(ls "$WEB/data/svg" 2>/dev/null | wc -l) رسمة + index.json"
fi
# requirements.txt مكانه app/ — النسخة القديمة كانت بتدور عليه في الجذر فتفشل
REQ="$SRC/app/requirements.txt"; [ -f "$REQ" ] || REQ="$SRC/requirements.txt"
if [ -f "$REQ" ]; then sudo cp "$REQ" "$WEB/requirements.txt"; else
  echo "!! مفيش requirements.txt — التحويل هيرجع missing_deps"; fi
sudo chown -R www-data:www-data "$WEB" "$APP" 2>/dev/null || true

echo "== بيئة بايثون (deps التحويل)"
if [ ! -x "$APP/venv/bin/python" ]; then sudo python3 -m venv "$APP/venv"; fi
sudo "$APP/venv/bin/pip" install --quiet --upgrade pip
[ -f "$WEB/requirements.txt" ] && sudo "$APP/venv/bin/pip" install --quiet -r "$WEB/requirements.txt" || {
  echo "!! pip فشل — الصفحة هتشتغل بتبويب المكتبة بس، والتحويل هيرجّع «مش متسطّب»"; }

echo "== الخدمة"
UNIT_FILE=/etc/systemd/system/allama-svg-page.service
if [ -f "$UNIT_FILE" ]; then
  echo "   اليونت موجود — مش هكتبه من جديد. اللي شغال: $(systemctl show -p ExecStart --value allama-svg-page 2>/dev/null)"
  echo "   (لو عايز تغيّر البورت، drop-in أو عدّل الملف بنفسك)"
else
sudo tee "$UNIT_FILE" >/dev/null <<UNIT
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
fi
# ملكية data/ — التوليد بيكتب في data/generated وdata/jobs، والديبلوي نسخهم بـroot قبل كده
sudo install -d -o www-data -g www-data -m 0755 "${WEB}/data" "${WEB}/data/generated" "${WEB}/data/jobs" \
  || echo "!! ملكية data/ فشلت — الـdrop-in هيحاول تاني عند كل قيام"
sudo chown -R www-data:www-data "${WEB}/data" || echo "!! chown فشل"
# الضمان بعد كل restart: drop-in بيملك data/ لـwww-data قبل ما الخدمة تقوم
sudo mkdir -p /etc/systemd/system/allama-svg-page.service.d || echo "!! مش قادر ينشئ مجلد الـdrop-in"
sudo tee /etc/systemd/system/allama-svg-page.service.d/10-data-owner.conf >/dev/null <<DROPIN
[Service]
ExecStartPre=+/usr/bin/install -d -o www-data -g www-data -m 0755 ${WEB}/data/generated
ExecStartPre=+/usr/bin/install -d -o www-data -g www-data -m 0755 ${WEB}/data/jobs
ExecStartPre=+/bin/chown -R www-data:www-data ${WEB}/data
DROPIN

sudo systemctl daemon-reload
# enable --now لا يعيد تشغيل خدمة شغالة، فالكود الجديد يفضل على الديسك والقديم في الذاكرة.
if systemctl is-active --quiet allama-svg-page; then
  sudo systemctl restart allama-svg-page && echo "   الخدمة كانت شغالة — اتعملها restart"
else
  sudo systemctl enable --now allama-svg-page
fi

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
