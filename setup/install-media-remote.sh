#!/usr/bin/env bash
# ============================================================
# Pasang media player (mpv) + remote dari HP untuk STB HiNAS.
#
# Jalankan DI STB:  sudo bash install-media-remote.sh
#
# Hasil:
#   - mpv-stb.service       pemutar di TV (HDMI)
#   - stb-remote.service    web remote untuk HP (port 8750)
#   - folder media         /srv/media
# ============================================================
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/stb-common.sh
. "$SRC_DIR/stb-common.sh"

require_linux
require_root

REMOTE_SRC="$SRC_DIR/../remote"
DEST=/opt/stb-remote
MEDIA_DIR="${MEDIA_DIR:-/srv/media}"

echo "==> Perangkat:"
print_board_summary

echo "==> Memasang mpv & python3…"
apt-get update -y
apt-get install -y --no-install-recommends mpv python3

echo "==> Menyalin remote ke $DEST"
mkdir -p "$DEST" "$MEDIA_DIR"
cp -f "$REMOTE_SRC"/mpv_bridge.py "$REMOTE_SRC"/index.html "$REMOTE_SRC"/style.css "$REMOTE_SRC"/app.js "$DEST/"

# Opsi mpv bisa diubah tanpa menyentuh service:
#   MPV_OPTS="--vo=gpu --gpu-context=drm --ao=alsa --audio-device=alsa/hdmi"
cat >/etc/default/stb-remote <<'EOF'
# Opsi tambahan mpv. Contoh:
#   MPV_OPTS="--vo=gpu --gpu-context=drm --hwdec=auto-safe"
#   MPV_OPTS="--ao=alsa --audio-device=alsa/sysdefault:CARD=HDMI"
MPV_OPTS="--hwdec=auto-safe"
MEDIA_DIR=/srv/media
EOF

cat >/etc/systemd/system/mpv-stb.service <<'EOF'
[Unit]
Description=mpv player untuk STB
After=network.target sound.target
EnvironmentFile=/etc/default/stb-remote

[Service]
ExecStartPre=-/bin/rm -f /tmp/mpv.sock
ExecStart=/usr/bin/mpv --idle=yes --input-ipc-server=/tmp/mpv.sock \
  --keep-open=yes --force-window=no --fullscreen $MPV_OPTS
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

cat >/etc/systemd/system/stb-remote.service <<'EOF'
[Unit]
Description=Remote media dari HP (mpv bridge)
After=mpv-stb.service
EnvironmentFile=/etc/default/stb-remote

[Service]
Environment=MPV_SOCKET=/tmp/mpv.sock
Environment=PORT=8750
ExecStart=/usr/bin/python3 /opt/stb-remote/mpv_bridge.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now mpv-stb.service
systemctl enable --now stb-remote.service

if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
  ufw allow 8750/tcp
fi

warn_if_no_display

IP="$(hostname -I | awk '{print $1}')"
echo
echo "Selesai."
echo "  Remote di HP : http://${IP}:8750/"
echo "  Media folder : ${MEDIA_DIR}  (salin film/musik ke sini)"
echo
echo "Kalau layar TV hitam: coba ubah MPV_OPTS di /etc/default/stb-remote,"
echo "  mis. --vo=gpu --gpu-context=drm  atau  --vo=x11 (kalau X jalan)."
echo "  Lalu: sudo systemctl restart mpv-stb"
