#!/usr/bin/env bash
# ============================================================
# Pasang RetroArch + core emulator klasik untuk STB HiNAS.
#
# Jalankan DI STB:  sudo bash install-retroarch.sh
#
# Catatan: STB ini quad Cortex-A7 + 1 GB RAM.
#   Aman  : NES, SNES, Game Boy/GBA, Sega Genesis/Master System
#   Berat : PlayStation 1, Nintendo 64 (kemungkinan besar lambat)
# ============================================================
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/stb-common.sh
. "$SRC_DIR/stb-common.sh"

require_linux
require_root

echo "==> Perangkat:"
print_board_summary
warn_if_no_display

echo "==> Memasang RetroArch & core…"
apt-get update -y
# Jika salah satu paket tidak tersedia di distro ini, apt akan berhenti.
# Hapus baris paket yang tidak ada lalu jalankan ulang.
apt-get install -y --no-install-recommends \
  retroarch \
  libretro-nestopia \
  libretro-snes9x \
  libretro-gambatte \
  libretro-mgba \
  libretro-genesisplusgx

ROM_DIR="${ROM_DIR:-/srv/roms}"
mkdir -p "$ROM_DIR"/{nes,snes,gb,gba,genesis}

cat >/etc/default/retroarch-stb <<'EOF'
# Konfigurasi contoh untuk STB (Hi3798 + Mali-450).
# Jika layar hitam, coba berganti driver:
#   kms + GLES : --appendconfig dengan video_driver="gl", video_context_driver="kms"
#   X11 (kiosk): video_driver="gl", video_context_driver="x"
EOF

IP="$(hostname -I | awk '{print $1}')"
echo
echo "Selesai."
echo "  ROM folder : ${ROM_DIR}/nes, /snes, /gb, /gba, /genesis"
echo "  Jalankan   : retroarch"
echo
echo "Tampilan: RetroArch butuh GPU/DRM yang jalan. Kalau TV hitam,"
echo "  coba dengan X kiosk (lihat install-dashboard.sh) lalu jalankan di dalamnya,"
echo "  atau ubah video_context_driver di pengaturan RetroArch (Settings > Driver)."
echo
echo "Kontrol dari HP (opsional): aktifkan Settings > Network > Network Command Interface,"
echo "  lalu kirim perintah dari HP:"
echo "    echo 'PAUSE_TOGGLE' | netcat -u ${IP} 55355"
