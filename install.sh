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
# The files live in app/ - the first version of this script copied them from the
# repo root and install.sh died with "cannot stat server.py", installed nothing,
# and the page kept answering from whatever was already on the box.
APPSRC="$SRC/app"
[ -d "$APPSRC" ] || APPSRC="$SRC"
# Every .py in app/, not a list. The list was missing arabic_name.py, and the
# service died on "ModuleNotFoundError: No module named 'arabic_name'" while
# looking perfectly installed.
sudo cp "$APPSRC"/*.py "$WEB/"
sudo cp "$APPSRC/index.html" "$WEB/"
sudo cp "$APPSRC/requirements.txt" "$WEB/"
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
Environment=SVG_DATA=${APP}
Environment=ASSETS_BASE=https://assets.allama.online
# البورت لازم يبقى عنوان يوصله منه كونتينر nginx. الافتراضي في server.py هو
# 0.0.0.0، بس الاعتماد على افتراضي في الكود بيقع بصمت أول ما حد يحط
# SVG_HOST=127.0.0.1 هنا — وده بالظبط اللي عمل 502 على api_server.py.
Environment=SVG_HOST=0.0.0.0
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
