#!/usr/bin/env bash
# ============================================================
# Diagnosa STB: cek dukungan sebelum memasang dashboard/player/emulator.
#
# Jalankan DI STB:  bash check-stb.sh
# ============================================================
set -u

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/stb-common.sh
. "$SRC_DIR/stb-common.sh"

require_linux

echo
echo "== Diagnosa STB =="
print_board_summary
echo "    Kernel : $(uname -s) $(uname -r)"
echo "    Audio  : $(detect_audio)"
echo "    Disk / :"
df -h / 2>/dev/null | tail -1 | sed 's/^/      /'
echo

display="$(detect_display)"
echo "== Rekomendasi =="
if [ "$display" = "none" ]; then
  echo "  ✗ Layar TV belum aktif (tidak ada /dev/fb0 atau /dev/dri)."
  echo "    - Dashboard kiosk / RetroArch / mpv tidak akan tampil di TV."
  echo "    - Media remote tetap bisa dipakai dari HP (kontrol lewat jaringan)."
  echo "    - Cek HDMI di PANDUAN-HiNAS / forum bbs.histb.com untuk kernel yang mendukung output."
else
  echo "  ✓ Display terdeteksi ($display) - kiosk dashboard & emulator punya peluang tampil."
fi

ram_mb="$(free -m 2>/dev/null | awk '/Mem:/{print $2}')"
if [ -n "$ram_mb" ] && [ "$ram_mb" -lt 1500 ]; then
  echo "  • RAM ${ram_mb} MB - jalankan satu aplikasi tampilan sekaligus (kiosk ATAU RetroArch ATAU mpv)."
else
  echo "  • RAM cukup untuk dashboard kiosk + media remote bersamaan."
fi

arch="$(uname -m)"
case "$arch" in
  armv7l|armv6l) echo "  • Arsitektur $arch - paket armhf tersedia (retroarch, mpv, midori)." ;;
  aarch64) echo "  • Arsitektur 64-bit - hampir semua paket tersedia dalam versi arm64." ;;
  *) echo "  • Arsitektur $arch tidak dikenal untuk paket armhf - sesuaikan daftar paket." ;;
esac

echo "  • Internet: $(ping -c 1 -W 2 1.1.1.1 >/dev/null 2>&1 && echo tersedia || echo TIDAK tersedia) (dibutuhkan untuk cuaca & apt)."
echo
echo "Langkah berikutnya:"
echo "  sudo bash install-dashboard.sh    # jam + cuaca fullscreen"
echo "  sudo bash install-media-remote.sh # mpv + remote HP"
echo "  sudo bash install-retroarch.sh    # RetroArch + core"
echo
