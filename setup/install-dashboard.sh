#!/usr/bin/env bash
# ============================================================
# Pasang dashboard dapur (jam + cuaca) fullscreen & auto-start
# untuk STB HiNAS (Ubuntu 20.04 armhf).
#
# Jalankan DI STB:  sudo bash install-dashboard.sh
#
# Hasil:
#   - /opt/stb-dashboard        file dashboard
#   - stb-dashboard.service     server web lokal (port 8080)
#   - auto-login tty1 + startx  kiosk fullscreen (midori)
# ============================================================
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/stb-common.sh
. "$SRC_DIR/stb-common.sh"

require_linux
require_root

DASHBOARD_SRC="$SRC_DIR/../dashboard"
DEST=/opt/stb-dashboard
KIOSK_USER="${KIOSK_USER:-root}"

echo "==> Perangkat:"
print_board_summary

echo "==> Memasang paket (bisa lama di STB)…"
apt-get update -y
apt-get install -y --no-install-recommends \
  python3 xserver-xorg xinit matchbox-window-manager midori unclutter x11-xserver-utils

echo "==> Menyalin dashboard ke $DEST"
mkdir -p "$DEST"
cp -f "$DASHBOARD_SRC/index.html" "$DASHBOARD_SRC/style.css" "$DASHBOARD_SRC/app.js" "$DEST/"

echo "==> Service server dashboard (port 8080)"
cat >/etc/systemd/system/stb-dashboard.service <<'EOF'
[Unit]
Description=Dashboard dapur - server web lokal
After=network.target

[Service]
ExecStart=/usr/bin/python3 -m http.server 8080 --directory /opt/stb-dashboard
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now stb-dashboard.service

echo "==> Kiosk: auto-login tty1 + startx"
mkdir -p /etc/systemd/system/getty@tty1.service.d
cat >/etc/systemd/system/getty@tty1.service.d/autologin.conf <<EOF
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin $KIOSK_USER --noclear %I \$TERM
EOF
systemctl daemon-reload

if [ "$KIOSK_USER" = "root" ]; then
  PROFILE="$HOME/.bash_profile"
else
  PROFILE="$(getent passwd "$KIOSK_USER" | cut -d: -f6)/.bash_profile"
fi

if ! grep -q "stb-kiosk-startx" "$PROFILE" 2>/dev/null; then
  cat >>"$PROFILE" <<'EOF'
# stb-kiosk-startx: jalankan kiosk sekali di tty1 (hapus baris ini untuk menonaktifkan)
if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
  exec startx
fi
EOF
fi

if [ "$KIOSK_USER" = "root" ]; then
  XINITRC="$HOME/.xinitrc"
else
  XINITRC="$(getent passwd "$KIOSK_USER" | cut -d: -f6)/.xinitrc"
fi
cat >"$XINITRC" <<'EOF'
#!/bin/sh
# Kiosk dashboard dapur
xset s off
xset -dpms
xset s noblank
unclutter -idle 3 -root &
matchbox-window-manager -use_titlebar no &
exec midori -e Fullscreen -a http://localhost:8080/
EOF
chmod +x "$XINITRC"

if [ -e /dev/fb0 ] || [ -e /dev/dri ]; then
  echo "==> Perangkat tampilan terdeteksi."
else
  echo "!!  Tidak ada /dev/fb0 atau /dev/dri - HDMI mungkin tidak aktif di kernel STB ini."
  echo "    Kiosk tetap terpasang, tapi layar mungkin kosong. Lihat README bagian batasan."
fi

ufw_open 8080

echo
echo "Selesai. Reboot untuk mencoba:  sudo reboot"
echo "Nonaktifkan kiosk: hapus baris 'stb-kiosk-startx' dari $PROFILE dan reboot."
