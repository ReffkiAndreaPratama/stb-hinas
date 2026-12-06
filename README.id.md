# STB HiNAS Utility

[![Platform: Linux](https://img.shields.io/badge/platform-Linux%20(HiNAS%2FUbuntu%20armhf)-8df3ff)](https://www.linux.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-c9f45f)](LICENSE)

Paket untuk **EC6108V9C (Hi3798MV100, armv7)** setelah di-flash ke
**HiNAS (Ubuntu 20.04 armhf)**:

| Modul | Fungsi | Dijalankan di |
| --- | --- | --- |
| `dashboard/` | Jam + cuaca fullscreen untuk dapur (auto-start kiosk) | STB (browser) |
| `remote/` | Pemutar media mpv + remote dari HP | STB (mpv + Python) |
| `launcher/` | Pilih ROM dan jalankan RetroArch dari HP | STB (Python) |
| `setup/` | Skrip pemasangan otomatis di STB | STB |

Instruksi flashing STB-nya ada di folder `EC6108V9C/PANDUAN.md` (terpisah).

*English version: [README.md](README.md)*

## 1. Dashboard dapur (jam + cuaca)

Tampilan fullscreen: jam besar, tanggal Indonesia, cuaca sekarang (suhu, terasa,
kelembapan, angin), prakiraan 8 jam ke depan, dan 3 hari. Lokasi bisa diganti
dengan menekan nama kota di pojok.

- Sumber cuaca: **Open-Meteo** (gratis, tanpa API key, butuh internet di STB).
- Jam tetap jalan walau internet mati.
- Kursor otomatis disembunyikan (cocok untuk TV).

Pemasangan di STB:

```bash
sudo bash setup/install-dashboard.sh
```

Script ini memasang server web lokal (port 8080), kiosk Midori fullscreen, dan
auto-login tty1 → `startx` supaya langsung tampil saat STB menyala.

Untuk mencoba dashboard di PC dulu (tanpa STB): buka `dashboard/index.html`
lewat server kecil, mis.:

```powershell
python -m http.server 8090 --directory stb-hinas\dashboard
```

## 2. Media remote (mpv)

- `mpv_bridge.py` berjalan di STB: menjembatani mpv (IPC) ke HTTP, sekaligus
  menyajikan remote untuk HP.
- Remote di HP: play/pause, maju/mundur 10 dtk, seek bar, volume, stop, dan
  daftar file media yang bisa langsung diputar.
- File media disimpan di `/srv/media` (bisa diubah).

Pemasangan di STB:

```bash
sudo bash setup/install-media-remote.sh
```

Lalu buka `http://IP-STB:8750/` di HP. Salin film/musik ke `/srv/media`.

Kalau TV hitam, atur opsi mpv di `/etc/default/stb-remote`, mis.:

```
MPV_OPTS="--vo=gpu --gpu-context=drm --hwdec=auto-safe"
```

## 3. Retro console (RetroArch)

```bash
sudo bash setup/install-retroarch.sh
```

Memasang RetroArch + core NES, SNES, Game Boy, GBA, Genesis, dengan folder ROM
di `/srv/roms/<platform>`.

Ekspektasi realistis untuk box ini (quad Cortex-A7, 1 GB RAM):

| Aman dimainkan | Berat / kemungkinan lambat |
| --- | --- |
| NES, Game Boy, Game Boy Advance, Sega Genesis | PS1, Nintendo 64, PSP |

## 4. Launcher ROM di HP

Padanan remote untuk RetroArch: buka dari HP, pilih ROM, dan RetroArch langsung
jalan di STB dengan core yang tepat.

```bash
python3 launcher/rom_launcher.py     # di STB
```

- Salin ROM ke `/srv/roms/<platform>/` (mis. `nes/`, `snes/`, `gba/`).
- Buka `http://IP-STB:8760/` di HP.
- Atur path core di `launcher/launcher.json` (lihat contoh di bagian atas `rom_launcher.py`).
- Tombol **Hentikan** mematikan RetroArch dari HP.

## 5. STB lain (multi-model)

Semua skrip di `setup/` **tidak terikat model** - selama box menjalankan HiNAS/Linux
(semua box HiSilicon: EC6108V9, EC6108V9C, EC6108V9U, M101, dsb.), paket ini bisa dipakai:

- `stb-common.sh` - deteksi board (`/proc/device-tree/model`), display (`/dev/dri`, `/dev/fb0`),
  audio ALSA, pembukaan firewall ufw, dan peringatan HDMI.
- `check-stb.sh` - **jalankan pertama kali** di box: menampilkan model, RAM, display, audio,
  internet, dan rekomendasi apa yang akan berjalan.
- `uninstall-all.sh` - mencopot semua service yang dipasang (media & ROM tetap utuh).

Alur untuk STB apa pun:

```bash
bash check-stb.sh                 # lihat kemampuan box
sudo bash install-dashboard.sh    # pilih modul yang cocok
sudo bash install-media-remote.sh
sudo bash install-retroarch.sh
```

Perbedaan antar model umumnya di HDMI/kernel (bukan di skrip kami), jadi hasil
`check-stb.sh` yang menentukan modul mana yang akan tampil di TV.

## Batasan yang perlu diketahui

- **HDMI**: kernel HiNAS mungkin belum mengaktifkan output layar. Cek `/dev/fb0`
  atau `/dev/dri`. Kalau tidak ada, kiosk/emulator tidak akan tampil di TV -
  dashboard dan remote tetap bisa dibuka dari HP/PC di jaringan yang sama.
- **GPU**: akselerasi GLES di Hi3798 bergantung pada driver Mali di build HiNAS.
  Kalau RetroArch/mpv gagal tampil, coba lewat X (kiosk) atau vo alternatif.
- **Sudah diuji di PC**: dashboard (browser), bridge remote (dengan mpv palsu).
- **Belum bisa diuji tanpa perangkat**: skrip setup di STB, kiosk, mpv di HDMI,
  dan RetroArch. Jalankan dan lihat pesan error-nya; skrip dibuat defensif dengan
  peringatan jelas.

## Struktur

```
stb-hinas/
  dashboard/   index.html · style.css · app.js
  remote/      mpv_bridge.py · index.html · style.css · app.js
  launcher/    rom_launcher.py · index.html · style.css · app.js
  setup/       stb-common.sh · check-stb.sh
               install-dashboard.sh · install-media-remote.sh · install-retroarch.sh
               uninstall-all.sh
  test/        check_pages.py
```

## Lisensi

MIT - lihat [LICENSE](LICENSE).
