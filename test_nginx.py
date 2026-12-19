"""Run manually with python3 test_nginx.py [path/to/clean/index.html]."""
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen


def check():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        page = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else b'<body>test</body>'
        (folder / 'index.html').write_bytes(page)
        (folder / 'sample.json').write_text('{}')
        (folder / 'pi-fan.js').write_bytes(Path('pi-fan.js').read_bytes())
        routes = Path('pi-fan.conf').read_text().replace('/usr/local/share/mainsail-pi-fan', tmp)
        routes = routes.replace('/dev/shm/mainsail-pifan', tmp)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        config = f'''daemon off; master_process off; pid {tmp}/test.pid;
error_log stderr; events {{}}
http {{ access_log off; default_type text/html;
server {{ listen 127.0.0.1:{port}; root {tmp}; index index.html;
location / {{ try_files $uri $uri/ /index.html; }}
location = /index.html {{ {Path('inject.conf').read_text()} }}
{routes}
}} }}'''
        (folder / 'nginx.conf').write_text(config)
        proc = subprocess.Popen(['nginx', '-p', tmp, '-c', str(folder / 'nginx.conf'), '-e', 'stderr'])
        try:
            base = f'http://127.0.0.1:{port}'
            for _ in range(50):
                if proc.poll() is not None:
                    raise RuntimeError('nginx failed to start')
                try:
                    urlopen(base, timeout=1).close()
                    break
                except OSError:
                    time.sleep(0.04)
            tag = b'<script defer src="/pi-fan.js"></script>'
            for path in ('/', '/index.html', '/dashboard'):
                body = urlopen(base + path, timeout=2).read()
                assert body.count(tag) == 1 and body.replace(tag, b'') == page
            for route, name in [('pi-fan.json', 'sample.json'), ('pi-fan.js', 'pi-fan.js')]:
                assert urlopen(base + '/' + route, timeout=2).read() == (folder / name).read_bytes()
            assert (folder / 'index.html').read_bytes() == page
            print('Nginx injection, routes and original file OK')
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == '__main__':
    check()
