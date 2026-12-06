#!/usr/bin/env bash
# ============================================================
# Fungsi bersama untuk semua STB yang menjalankan HiNAS (Ubuntu armhf).
# Di-source oleh skrip lain:
#   SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
#   . "$SRC_DIR/stb-common.sh"
#
# Tidak bergantung pada model tertentu - paket ini bekerja di semua box
# HiSilicon (Hi3798M dsb.) selama HiNAS/Linux berjalan.
# ============================================================

require_linux() {
  if [ "$(uname -s)" != "Linux" ]; then
    echo "Skrip ini untuk STB/Linux, bukan $(uname -s)." >&2
    exit 1
  fi
}

require_root() {
  if [ "$(id -u)" -ne 0 ]; then
    echo "Jalankan sebagai root: sudo bash $0" >&2
    exit 1
  fi
}

# Nama board/model dari device-tree atau cpuinfo
detect_board() {
  local model="" f
  for f in /sys/firmware/devicetree/base/model /proc/device-tree/model; do
    if [ -r "$f" ]; then model="$(tr -d '\0' < "$f")"; break; fi
  done
  if [ -z "$model" ] && [ -r /proc/cpuinfo ]; then
    model="$(grep -m1 -i 'hardware' /proc/cpuinfo | cut -d: -f2- | sed 's/^ *//')"
  fi
  [ -n "$model" ] || model="Tidak dikenal"
  echo "$model"
}

# Perangkat tampilan yang tersedia: drm, fb0, keduanya, atau none
detect_display() {
  local out=""
  [ -e /dev/dri ] && out="drm"
  [ -e /dev/fb0 ] && out="${out:+$out+}fb0"
  [ -n "$out" ] || out="none"
  echo "$out"
}

# Kartu audio pertama yang terdeteksi ALSA
detect_audio() {
  if command -v aplay >/dev/null 2>&1; then
    aplay -l 2>/dev/null | grep -m1 '^card' || echo "tidak ada kartu audio"
  else
    echo "alsa-utils belum terpasang"
  fi
}

# Buka port di ufw (hanya jika ufw aktif)
ufw_open() {
  local port="$1"
  if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active"; then
    ufw allow "$port/tcp" >/dev/null 2>&1 || true
    echo "    firewall: port $port dibuka di ufw"
  fi
}

# Ringkasan singkat perangkat (dipakai skrip pasang/diagnosa)
print_board_summary() {
  echo "    Model   : $(detect_board)"
  echo "    Arsitektur: $(uname -m) · $(uname -r)"
  echo "    Display : $(detect_display)"
  echo "    RAM     : $(free -h 2>/dev/null | awk '/Mem:/{print $2}')"
  echo "    IP      : $(hostname -I 2>/dev/null | awk '{print $1}')"
}

# Peringatan standar jika layar tidak tersedia
warn_if_no_display() {
  local disp
  disp="$(detect_display)"
  if [ "$disp" = "none" ]; then
    echo "!!  Tidak ada /dev/fb0 atau /dev/dri - output TV kemungkinan belum aktif"
    echo "    di kernel STB ini. Aplikasi tetap terpasang dan bisa dibuka dari"
    echo "    HP/PC di jaringan yang sama."
  fi
}

# Cek perintah & pasang paket yang belum ada (minimalis)
ensure_packages() {
  local missing=()
  for pkg in "$@"; do
    if ! dpkg -s "$pkg" >/dev/null 2>&1; then missing+=("$pkg"); fi
  done
  if [ ${#missing[@]} -gt 0 ]; then
    echo "==> Memasang paket: ${missing[*]}"
    apt-get update -y
    apt-get install -y --no-install-recommends "${missing[@]}"
  fi
}
