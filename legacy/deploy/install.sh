#!/usr/bin/env bash
# تركيب svg.allama.online — ملفات + خدمة بس. nginx مابيتلمسش غير بـ--with-nginx.
# RULES.md رقم ٤: /var/www/moodle/landing/<name>/ للصفحة، والبيانات في /opt/<name>.
set -euo pipefail
DOMAIN="${DOMAIN:-svg.allama.online}"
PORT="${PORT:-8100}"
WITH_NGINX=0
[ "${1:-}" = "--with-nginx" ] && WITH_NGINX=1
SRC="$(cd "$(dirname "$0")" && pwd)"
WEB="/var/www/moodle/landing/${DOMAIN}"
DATA="/opt/allama-svg"

echo "== الملفات → $WEB"
sudo mkdir -p "$WEB/data" "$DATA"
sudo cp -r "$SRC/svg" "$WEB/svg"
sudo cp "$SRC/data/index.json" "$WEB/data/index.json"
sudo cp "$SRC/api_server.py" "$WEB/api_server.py"
sudo cp "$SRC/site.html" "$WEB/site.html"
sudo chown -R www-data:www-data "$WEB" 2>/dev/null || true

echo "== الخدمة allama-svg.service على 127.0.0.1:${PORT}"
sudo tee /etc/systemd/system/allama-svg.service >/dev/null <<UNIT
[Unit]
Description=Allama SVG library (${DOMAIN})
After=network.target
[Service]
Type=simple
WorkingDirectory=${WEB}
ExecStart=/usr/bin/python3 ${WEB}/api_server.py ${PORT}
Restart=always
User=www-data
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now allama-svg

if [ "$WITH_NGINX" = "1" ]; then
  echo "== nginx (بأمر صريح)"
  CONF="/etc/nginx/conf.d/${DOMAIN}.conf"
  if [ -f "$CONF" ]; then echo "   موجود بالفعل — مش هلمسه: $CONF"; else
    CERT="${TLS_CERT:-$(grep -rhs 'ssl_certificate ' /etc/nginx/sites-enabled/ | head -1 | awk '{print $2}' | tr -d ';')}"
    KEY="${TLS_KEY:-$(grep -rhs 'ssl_certificate_key ' /etc/nginx/sites-enabled/ | head -1 | awk '{print $2}' | tr -d ';')}"
    [ -z "$CERT" ] && { echo "!! مفيش شهادة TLS — وقفت"; exit 1; }
    sed -e "s|__CERT__|${CERT}|" -e "s|__KEY__|${KEY}|" "$SRC/nginx/${DOMAIN}.conf" | sudo tee "$CONF" >/dev/null
    sudo nginx -t && sudo systemctl reload nginx
  fi
else
  echo "== nginx: متلمسش. الملف الجاهز: $SRC/nginx/${DOMAIN}.conf"
  echo "   لما تقولي: sudo TLS_CERT=... TLS_KEY=... ./install.sh --with-nginx"
fi

echo "== تحقق محلي"
curl -s "http://127.0.0.1:${PORT}/health"; echo
