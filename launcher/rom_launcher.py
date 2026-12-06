#!/usr/bin/env python3
"""
Launcher ROM RetroArch untuk STB - dibuka dari HP.

Menjalankan RetroArch di STB dengan core sesuai jenis ROM, lalu bisa dihentikan
dari HP. Hanya standard library.

Config: launcher.json (lihat config contoh di bawah), atau env:
  ROM_DIR   folder ROM (default /srv/roms)
  PORT      port web (default 8760)

launcher.json:
{
  "port": 8760,
  "rom_dir": "/srv/roms",
  "command": ["retroarch", "-L", "{core}", "{rom}"],
  "cores": {
    "nes": "/usr/lib/arm-linux-gnueabihf/libretro/nestopia_libretro.so",
    "snes": "/usr/lib/arm-linux-gnueabihf/libretro/snes9x_libretro.so",
    "gb": "/usr/lib/arm-linux-gnueabihf/libretro/gambatte_libretro.so",
    "gba": "/usr/lib/arm-linux-gnueabihf/libretro/mgba_libretro.so",
    "genesis": "/usr/lib/arm-linux-gnueabihf/libretro/genesis_plus_gx_libretro.so"
  }
}
"""
import json
import os
import subprocess
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
COVER_DIR = os.path.join(HERE, '.covers')

DEFAULT_CONFIG = {
    'port': 8760,
    'rom_dir': '/srv/roms',
    'command': ['retroarch', '-L', '{core}', '{rom}'],
    'cores': {
        'nes': '',
        'snes': '',
        'gb': '',
        'gbc': '',
        'gba': '',
        'genesis': '',
        'psx': '',
        'n64': '',
    },
}

EXT_PLATFORM = {
    '.nes': 'nes', '.fds': 'nes',
    '.sfc': 'snes', '.smc': 'snes',
    '.gb': 'gb', '.gbc': 'gbc',
    '.gba': 'gba',
    '.md': 'genesis', '.gen': 'genesis', '.smd': 'genesis',
    '.cue': 'psx', '.chd': 'psx', '.pbp': 'psx',
    '.z64': 'n64', '.n64': 'n64', '.v64': 'n64',
}

MIME = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.js': 'application/javascript; charset=utf-8', '.svg': 'image/svg+xml',
        '.png': 'image/png'}

# Nama sistem di database libretro-thumbnails
THUMB_SYSTEMS = {
    'nes': 'Nintendo_-_Nintendo_Entertainment_System',
    'snes': 'Nintendo_-_Super_Nintendo_Entertainment_System',
    'gb': 'Nintendo_-_Game_Boy',
    'gbc': 'Nintendo_-_Game_Boy_Color',
    'gba': 'Nintendo_-_Game_Boy_Advance',
    'genesis': 'Sega_-_Mega_Drive_-_Genesis',
    'n64': 'Nintendo_-_Nintendo_64',
    'psx': 'Sony_-_PlayStation',
}

THUMB_BASE = 'https://raw.githubusercontent.com/libretro-thumbnails/{system}/master/Named_Boxarts/{name}.png'


def clean_thumb_name(filename):
    """Aturan penamaan libretro-thumbnails (best effort)."""
    name = os.path.splitext(os.path.basename(filename))[0]
    for char in ['&', '/', ':', '*', '`', '<', '>', '?', '\\', '|', '"']:
        name = name.replace(char, '_')
    return name


def get_cover(rel_rom):
    """Unduh (sekali) & kembalikan bytes cover, atau None."""
    if not rel_rom:
        return None
    platform = platform_for(rel_rom)
    system = THUMB_SYSTEMS.get(platform)
    if not system:
        return None

    clean = clean_thumb_name(rel_rom)
    cache_name = (system + '__' + clean + '.png').replace('/', '_').replace('\\', '_')
    cache_path = os.path.join(COVER_DIR, cache_name)
    if os.path.isfile(cache_path):
        with open(cache_path, 'rb') as fh:
            return fh.read()

    url = THUMB_BASE.format(system=system, name=urllib.request.quote(clean))
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'STB-Rom-Launcher/1.0'})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = resp.read()
        if not data:
            return None
        os.makedirs(COVER_DIR, exist_ok=True)
        with open(cache_path, 'wb') as fh:
            fh.write(data)
        return data
    except Exception:  # noqa: BLE001 - 404/timeout: tampilkan placeholder
        return None

CONFIG = dict(DEFAULT_CONFIG)
CONFIG_PATH = os.path.join(HERE, 'launcher.json')
RUNNING = {'proc': None, 'rom': ''}


def load_config():
    global CONFIG
    CONFIG = json.loads(json.dumps(DEFAULT_CONFIG))
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8-sig') as fh:
                user = json.load(fh)
            for key, value in user.items():
                if key == 'cores':
                    CONFIG['cores'].update(value or {})
                else:
                    CONFIG[key] = value
        except (ValueError, OSError) as err:
            print('Peringatan: launcher.json tidak terbaca: %s' % err, file=sys.stderr)
    if os.environ.get('ROM_DIR'):
        CONFIG['rom_dir'] = os.environ['ROM_DIR']
    if os.environ.get('PORT'):
        CONFIG['port'] = int(os.environ['PORT'])


def platform_for(name):
    ext = os.path.splitext(name)[1].lower()
    return EXT_PLATFORM.get(ext, 'lainnya')


def list_roms():
    root = CONFIG['rom_dir']
    items = []
    if not os.path.isdir(root):
        return items
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.'))
        for name in sorted(files):
            ext = os.path.splitext(name)[1].lower()
            if ext in ('.txt', '.md', '.json', '.xml', '.dat', '.sav', '.state', '.log'):
                continue
            full = os.path.join(base, name)
            try:
                size = os.path.getsize(full)
            except OSError:
                continue
            rel = os.path.relpath(full, root).replace(os.sep, '/')
            platform = platform_for(name)
            if platform == 'lainnya' and '/' in rel:
                first = rel.split('/')[0].lower()
                if first in CONFIG['cores']:
                    platform = first
            items.append({'rom': rel, 'platform': platform, 'size': size})
    return items


def resolve_rom(rel):
    root = os.path.abspath(CONFIG['rom_dir'])
    full = os.path.abspath(os.path.join(root, rel))
    if os.path.commonpath([full, root]) != root:
        raise ValueError('Path di luar folder ROM')
    if not os.path.isfile(full):
        raise ValueError('ROM tidak ditemukan')
    return full


def play(rel):
    full = resolve_rom(rel)
    platform = platform_for(rel)
    core = CONFIG['cores'].get(platform) or ''
    if not core:
        raise ValueError('Core untuk platform "%s" belum diatur di launcher.json' % platform)

    stop()
    command = [part.replace('{core}', core).replace('{rom}', full) for part in CONFIG['command']]
    proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    RUNNING['proc'] = proc
    RUNNING['rom'] = rel
    return {'pid': proc.pid, 'command': command}


def stop():
    proc = RUNNING.get('proc')
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
    RUNNING['proc'] = None
    RUNNING['rom'] = ''
    return True


def status():
    proc = RUNNING.get('proc')
    running = proc is not None and proc.poll() is None
    if not running:
        RUNNING['proc'] = None
        RUNNING['rom'] = ''
    return {'running': running, 'rom': RUNNING['rom']}


class Handler(BaseHTTPRequestHandler):
    server_version = 'STBRomLauncher/1.0'

    def log_message(self, fmt, *args):
        sys.stderr.write('%s - %s\n' % (self.address_string(), fmt % args))

    def _send(self, code, body=b'', ctype='application/json; charset=utf-8'):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode('utf-8'))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/roms':
            self._json({'ok': True, 'rom_dir': CONFIG['rom_dir'], 'roms': list_roms(), 'status': status()})
            return
        if path == '/api/status':
            self._json({'ok': True, **status()})
            return
        if path == '/api/cover':
            query = urlparse(self.path).query
            rom = ''
            for pair in query.split('&'):
                key, _, value = pair.partition('=')
                if key == 'rom':
                    rom = unquote(value)
            data = get_cover(rom)
            if data:
                self._send(200, data, 'image/png')
            else:
                self._json({'ok': False, 'message': 'Cover tidak ditemukan'}, 404)
            return
        self._static(path)

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(length) if length else b''
        try:
            payload = json.loads(raw.decode('utf-8')) if raw else {}
        except (ValueError, UnicodeDecodeError):
            self._json({'ok': False, 'message': 'Body bukan JSON valid'}, 400)
            return
        try:
            if path == '/api/play':
                result = play(str(payload.get('rom', '')))
                self._json({'ok': True, **result})
            elif path == '/api/stop':
                stop()
                self._json({'ok': True})
            else:
                self._json({'ok': False, 'message': 'Tidak ada'}, 404)
        except ValueError as err:
            self._json({'ok': False, 'message': str(err)}, 400)
        except FileNotFoundError as err:
            self._json({'ok': False, 'message': 'Perintah tidak ditemukan: %s' % err.filename}, 400)

    def _static(self, path):
        if path == '/':
            path = '/index.html'
        rel = unquote(path).lstrip('/')
        full = os.path.abspath(os.path.join(HERE, rel))
        if os.path.commonpath([full, HERE]) != HERE or not os.path.isfile(full):
            self._send(404, b'Not found', 'text/plain; charset=utf-8')
            return
        ext = os.path.splitext(full)[1].lower()
        with open(full, 'rb') as fh:
            body = fh.read()
        self._send(200, body, MIME.get(ext, 'application/octet-stream'))


def main():
    load_config()
    server = ThreadingHTTPServer(('0.0.0.0', int(CONFIG['port'])), Handler)
    print('Launcher ROM siap: http://<IP-STB>:%s/  (ROM: %s)' % (CONFIG['port'], CONFIG['rom_dir']))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        stop()
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
