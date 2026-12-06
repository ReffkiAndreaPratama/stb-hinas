# STB HiNAS Utility

[![Platform: Linux](https://img.shields.io/badge/platform-Linux%20(HiNAS%2FUbuntu%20armhf)-8df3ff)](https://www.linux.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-c9f45f)](LICENSE)

Toolkit for the **EC6108V9C (Hi3798MV100, armv7)** after flashing it to
**HiNAS (Ubuntu 20.04 armhf)**:

| Module | Purpose | Runs on |
| --- | --- | --- |
| `dashboard/` | Fullscreen clock + weather for the kitchen (auto-start kiosk) | STB (browser) |
| `remote/` | mpv media player + phone remote | STB (mpv + Python) |
| `launcher/` | Pick a ROM and launch RetroArch from the phone | STB (Python) |
| `setup/` | Automatic install scripts for the STB | STB |

The STB flashing instructions are in the `EC6108V9C/PANDUAN.md` folder (separate).

*Versi Bahasa Indonesia: [README.id.md](README.id.md)*

## 1. Kitchen dashboard (clock + weather)

Fullscreen display: big clock, Indonesian date, current weather (temperature,
feels like, humidity, wind), 8-hour forecast, and 3 days. Location can be changed
by tapping the city name in the corner.

- Weather source: **Open-Meteo** (free, no API key, needs internet on the STB).
- The clock keeps running even when the internet is down.
- Cursor is hidden automatically (TV friendly).

Install on the STB:

```bash
sudo bash setup/install-dashboard.sh
```

This script installs a local web server (port 8080), the Midori fullscreen kiosk,
and tty1 auto-login → `startx` so it appears as soon as the STB boots.

To try the dashboard on a PC first (without the STB), open `dashboard/index.html`
through a small server, e.g.:

```powershell
python -m http.server 8090 --directory stb-hinas\dashboard
```

## 2. Media remote (mpv)

- `mpv_bridge.py` runs on the STB: it bridges mpv (IPC) to HTTP and also serves
  the remote for the phone.
- Phone remote: play/pause, skip 10 s, seek bar, volume, stop, and a list of
  media files that can be played directly.
- Media files live in `/srv/media` (configurable).

Install on the STB:

```bash
sudo bash setup/install-media-remote.sh
```

Then open `http://STB-IP:8750/` on the phone. Copy movies/music to `/srv/media`.

If the TV stays black, set the mpv options in `/etc/default/stb-remote`, e.g.:

```
MPV_OPTS="--vo=gpu --gpu-context=drm --hwdec=auto-safe"
```

## 3. Retro console (RetroArch)

```bash
sudo bash setup/install-retroarch.sh
```

Installs RetroArch + NES, SNES, Game Boy, GBA, and Genesis cores, with ROM
folders in `/srv/roms/<platform>`.

Realistic expectations for this box (quad Cortex-A7, 1 GB RAM):

| Safe to play | Heavy / possibly slow |
| --- | --- |
| NES, Game Boy, Game Boy Advance, Sega Genesis | PS1, Nintendo 64, PSP |

## 4. Phone ROM launcher

The remote counterpart for RetroArch: open it from the phone, pick a ROM, and
RetroArch starts on the STB with the right core.

```bash
python3 launcher/rom_launcher.py     # on the STB
```

- Copy ROMs to `/srv/roms/<platform>/` (e.g. `nes/`, `snes/`, `gba/`).
- Open `http://STB-IP:8760/` on the phone.
- Set core paths in `launcher/launcher.json` (see the example at the top of `rom_launcher.py`).
- The **Stop** button kills RetroArch from the phone.

## 5. Other STBs (multi-model)

All scripts in `setup/` are **model independent** - as long as the box runs
HiNAS/Linux (every HiSilicon box: EC6108V9, EC6108V9C, EC6108V9U, M101, etc.),
this package works:

- `stb-common.sh` - detects the board (`/proc/device-tree/model`), display (`/dev/dri`, `/dev/fb0`),
  ALSA audio, opens the ufw firewall, and warns about HDMI.
- `check-stb.sh` - **run this first** on the box: shows model, RAM, display, audio,
  internet, and what is likely to work.
- `uninstall-all.sh` - removes every installed service (media & ROMs are left intact).

Workflow for any STB:

```bash
bash check-stb.sh                 # see what the box can do
sudo bash install-dashboard.sh    # pick the modules that fit
sudo bash install-media-remote.sh
sudo bash install-retroarch.sh
```

Differences between models are usually in HDMI/kernel (not in our scripts), so
the output of `check-stb.sh` decides which module will show up on the TV.

## Known limitations

- **HDMI**: the HiNAS kernel may not enable the display output yet. Check `/dev/fb0`
  or `/dev/dri`. If neither exists, the kiosk/emulator will not show on the TV -
  the dashboard and remote can still be opened from a phone/PC on the same network.
- **GPU**: GLES acceleration on Hi3798 depends on the Mali driver in the HiNAS build.
  If RetroArch/mpv fail to display, try through X (kiosk) or an alternative vo.
- **Tested on PC**: dashboard (browser), remote bridge (with a fake mpv).
- **Not testable without the device**: the setup scripts on the STB, the kiosk,
  mpv over HDMI, and RetroArch. Run them and read the error output; the scripts
  are written defensively with clear warnings.

## Structure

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

## License

MIT - see [LICENSE](LICENSE).
