#!/usr/bin/env python3
"""
mpv web bridge untuk STB (HiNAS / Ubuntu armhf).

Berjalan di STB, menghubungkan mpv (lewat IPC socket) dengan remote di HP.
Tanpa dependensi eksternal - hanya Python 3 standard library.

Variabel lingkungan:
  MPV_SOCKET  path IPC mpv        (default /tmp/mpv.sock)
  MEDIA_DIR   folder file media  (default ~/media)
  PORT        port web           (default 8750)

mpv harus dijalankan dengan:  mpv --input-ipc-server=/tmp/mpv.sock ...
"""
import json
import os
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

MPV_SOCKET = os.environ.get('MPV_SOCKET', '/tmp/mpv.sock')
MEDIA_DIR = os.path.abspath(os.path.expanduser(os.environ.get('MEDIA_DIR', '~/media')))
PORT = int(os.environ.get('PORT', '8750'))
WEB_DIR = os.path.dirname(os.path.abspath(__file__))

MEDIA_EXTS = {
    '.mp4', '.mkv', '.avi', '.mov', '.webm', '.ts', '.m4v', '.wmv', '.flv', '.mpg', '.mpeg',
    '.mp3', '.flac', '.m4a', '.wav', '.ogg', '.opus', '.aac', '.wma',
}

MIME = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.svg': 'image/svg+xml',
    '.png': 'image/png',
    '.json': 'application/json; charset=utf-8',
}


# ---------------------------------------------------------------- mpv IPC
def open_ipc(timeout):
    """Buka koneksi ke mpv. MPV_SOCKET bisa path unix socket atau tcp://host:port."""
    addr = MPV_SOCKET
    if addr.startswith('tcp://'):
        hostport = addr[len('tcp://'):]
        host, _, port = hostport.partition(':')
        return socket.create_connection((host or '127.0.0.1', int(port or '6600')), timeout=timeout)
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    sock.connect(addr)
    return sock


def mpv_call(payload, timeout=2.0):
    """Kirim satu perintah JSON ke mpv dan kembalikan respons pertama."""
    sock = open_ipc(timeout)
    try:
        sock.sendall((json.dumps(payload) + '\n').encode('utf-8'))
        buf = b''
        while b'\n' not in buf:
            chunk = sock.recv(65536)
            if not chunk:
                break
            buf += chunk
        line = buf.split(b'\n', 1)[0]
        return json.loads(line.decode('utf-8', 'replace'))
    finally:
        sock.close()


def mpv_command(*args):
    try:
        resp = mpv_call({'command': list(args)})
        return resp.get('error', 'error') == 'success'
    except OSError:
        return False


def mpv_get(name):
    try:
        resp = mpv_call({'command': ['get_property', name]})
        if resp.get('error') == 'success':
            return resp.get('data')
    except OSError:
        pass
    return None


def mpv_alive():
    if MPV_SOCKET.startswith('tcp://'):
        return True  # kegagalan koneksi ditangani di mpv_get/mpv_command
    return os.path.exists(MPV_SOCKET)


def status():
    if not mpv_alive():
        return {'ok': True, 'mpv': False, 'title': '', 'position': 0, 'duration': 0,
                'paused': True, 'volume': 0, 'idle': True, 'path': ''}
    props = {
        'title': 'media-title',
        'position': 'time-pos',
        'duration': 'duration',
        'paused': 'pause',
        'volume': 'volume',
        'idle': 'idle-active',
        'path': 'path',
    }
    data = {key: mpv_get(prop) for key, prop in props.items()}
    if data['title'] is None and data['path'] is None:
        return {'ok': True, 'mpv': False, 'title': '', 'position': 0, 'duration': 0,
                'paused': True, 'volume': 0, 'idle': True, 'path': ''}
    return {
        'ok': True,
        'mpv': True,
        'title': data['title'] or os.path.basename(data['path'] or '') or '',
        'position': float(data['position'] or 0),
        'duration': float(data['duration'] or 0),
        'paused': bool(data['paused']),
        'volume': float(data['volume'] or 0),
        'idle': bool(data['idle']),
        'path': data['path'] or '',
    }


# ---------------------------------------------------------------- file media
def list_files():
    items = []
    if os.path.isdir(MEDIA_DIR):
        for base, dirs, files in os.walk(MEDIA_DIR):
            dirs[:] = sorted(d for d in dirs if not d.startswith('.'))
            for name in files:
                if os.path.splitext(name)[1].lower() not in MEDIA_EXTS:
                    continue
                full = os.path.join(base, name)
                try:
                    st = os.stat(full)
                except OSError:
                    continue
                items.append({
                    'path': os.path.relpath(full, MEDIA_DIR).replace(os.sep, '/'),
                    'size': st.st_size,
                    'mtime': int(st.st_mtime),
                })
    items.sort(key=lambda x: x['path'].lower())
    return {'ok': True, 'dir': MEDIA_DIR, 'count': len(items), 'files': items[:1000]}


def resolve_media(rel):
    """Pastikan path tetap di dalam MEDIA_DIR."""
    full = os.path.abspath(os.path.join(MEDIA_DIR, rel))
    if os.path.commonpath([full, MEDIA_DIR]) != MEDIA_DIR:
        raise ValueError('Path di luar folder media')
    if not os.path.isfile(full):
        raise ValueError('File tidak ditemukan')
    return full


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = 'ToolboxRemote/1.0'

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

    def _static(self, path):
        if path == '/':
            path = '/index.html'
        rel = unquote(path).lstrip('/')
        full = os.path.abspath(os.path.join(WEB_DIR, rel))
        if os.path.commonpath([full, WEB_DIR]) != WEB_DIR or not os.path.isfile(full):
            self._send(404, b'Not found', 'text/plain; charset=utf-8')
            return
        ext = os.path.splitext(full)[1].lower()
        with open(full, 'rb') as fh:
            body = fh.read()
        self._send(200, body, MIME.get(ext, 'application/octet-stream'))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/status':
            self._json(status())
        elif path == '/api/files':
            self._json(list_files())
        else:
            self._static(path)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length else b''
        try:
            payload = json.loads(raw.decode('utf-8')) if raw else {}
        except (ValueError, UnicodeDecodeError):
            self._json({'ok': False, 'message': 'Body bukan JSON valid'}, 400)
            return

        try:
            if path == '/api/command':
                self._json(self.handle_command(payload))
            elif path == '/api/open':
                full = resolve_media(str(payload.get('file', '')))
                ok = mpv_command('loadfile', full)
                self._json({'ok': ok, 'message': '' if ok else 'mpv tidak merespons'})
            else:
                self._json({'ok': False, 'message': 'Tidak ada'}, 404)
        except ValueError as err:
            self._json({'ok': False, 'message': str(err)}, 400)

    def handle_command(self, payload):
        cmd = payload.get('cmd')
        value = payload.get('value')
        if cmd == 'play_pause':
            ok = mpv_command('cycle', 'pause')
        elif cmd == 'stop':
            ok = mpv_command('stop')
        elif cmd == 'seek':
            ok = mpv_command('seek', float(value or 0), 'absolute')
        elif cmd == 'volume':
            ok = mpv_command('set_property', 'volume', float(value or 0))
        elif cmd == 'next':
            ok = mpv_command('playlist-next')
        elif cmd == 'prev':
            ok = mpv_command('playlist-prev')
        else:
            return {'ok': False, 'message': 'Perintah tidak dikenal: %s' % cmd}
        return {'ok': ok, 'message': '' if ok else 'mpv tidak merespons'}


def main():
    os.makedirs(MEDIA_DIR, exist_ok=True)
    server = ThreadingHTTPServer(('0.0.0.0', PORT), Handler)
    print('Remote media siap:')
    print('  HP   : http://<IP-STB>:%d/' % PORT)
    print('  mpv  : %s' % MPV_SOCKET)
    print('  media: %s' % MEDIA_DIR)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
