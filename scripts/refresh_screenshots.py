"""Refresh README screenshots from a temporary lab, preserving workshop data.

Install optional Playwright and Chromium, then run:
    python scripts/refresh_screenshots.py [--chromium-executable /path/to/chromium]
"""
import argparse
import importlib.util
import logging
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app
from werkzeug.serving import make_server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium-executable', default='')
    args = parser.parse_args()
    spec = importlib.util.find_spec('playwright')
    if spec is None:
        parser.error('Install Playwright and Chromium: python -m pip install playwright; '
                     'python -m playwright install chromium')
    driver = Path(next(iter(spec.submodule_search_locations))) / 'driver'
    node = driver / ('node.exe' if sys.platform == 'win32' else 'node')
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with TemporaryDirectory(prefix='breachlab-readme-capture-') as temp:
        folder = Path(temp)
        app = create_app({'TESTING': True, 'DATABASE': str(folder / 'capture.db')})
        try:
            server = make_server('127.0.0.1', 0, app)
        except OSError as error:
            parser.exit(1, f'Cannot start the temporary screenshot server: {error}. '
                        'Run this command locally where localhost sockets are allowed. '
                        'Existing screenshots were preserved.\n')
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run([str(node), str(Path(__file__).with_suffix('.js')),
                            f'http://127.0.0.1:{server.server_port}', str(driver / 'package'),
                            args.chromium_executable, str(folder)], check=True)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        names = ('mission-board.png', 'overview.png')
        for name in names:
            data = (folder / name).read_bytes()
            if not data.startswith(b'\x89PNG\r\n\x1a\n') or len(data) < 10000:
                raise RuntimeError(f'Invalid capture {name}; existing screenshots were preserved.')
        target = ROOT / 'docs' / 'images'
        target.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copy2(folder / name, target / name)
            print(f'Updated {target / name}')
    print('Review the images, then upload docs/images/ with the source. Workshop data was not opened.')


if __name__ == '__main__':
    main()
