#!/usr/bin/env bash
# ============================================================
# Copot semua yang dipasang paket stb-hinas dari STB.
#
# Jalankan DI STB:  sudo bash uninstall-all.sh
# (File media & ROM tidak dihapus.)
# ============================================================
set -uo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/stb-common.sh
. "$SRC_DIR/stb-common.sh"

require_linux
require_root

echo "==> Menghentikan & menonaktifkan service…"
for unit in stb-dashboard.service mpv-stb.service stb-remote.service; do
  systemctl disable --now "$unit" 2>/dev/null || true
  rm -f "/etc/systemd/system/$unit"
done
systemctl daemon-reload

echo "==> Menghapus file aplikasi (media & ROM tetap)…"
rm -rf /opt/stb-dashboard /opt/stb-remote
rm -f /etc/default/stb-remote /etc/default/retroarch-stb

echo "==> Menghapus auto-login & startx kiosk…"
rm -f /etc/systemd/system/getty@tty1.service.d/autologin.conf
rmdir /etc/systemd/system/getty@tty1.service.d 2>/dev/null || true
for profile in /root/.bash_profile /home/*/.bash_profile; do
  [ -f "$profile" ] || continue
  # hapus blok kiosk (penanda stb-kiosk-startx sampai akhir blok if)
  sed -i '/# stb-kiosk-startx/,/^fi$/d' "$profile"
done
rm -f /root/.xinitrc /home/*/.xinitrc 2>/dev/null || true
systemctl daemon-reload

echo
echo "Selesai. Paket sistem (mpv, retroarch, midori, xorg) TIDAK dihapus otomatis."
echo "Kalau ingin bersih total:  sudo apt-get remove mpv retroarch midori matchbox-window-manager xinit xserver-xorg"
echo "Folder media /srv/media dan ROM /srv/roms tetap utuh."
