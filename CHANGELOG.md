# Changelog

All notable changes to STB HiNAS Utility are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project uses [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-06

### Added

- Kitchen dashboard: fullscreen clock, Indonesian date, Open-Meteo weather,
  8-hour and 3-day forecast, changeable location.
- Media remote: `mpv_bridge.py` (mpv IPC to HTTP) plus a phone UI
  (play/pause, seek, volume, file browser).
- Retro console installer: RetroArch with NES, SNES, Game Boy, GBA, and Genesis cores.
- Phone ROM launcher: pick a ROM and start RetroArch with the right core.
- Multi-model setup scripts: board/display/audio detection, `check-stb.sh`
  diagnostics, per-module installers, and `uninstall-all.sh`.
- English and Indonesian README, MIT license, changelog, and CI.
- CI: shellcheck for shell scripts, Python syntax check, page asset test,
  and html-validate for the web pages.

### Fixed

- Mojibake (double-encoded UTF-8) in console messages of the setup scripts.
- Missing heading break before the RetroArch install snippet in the README.
