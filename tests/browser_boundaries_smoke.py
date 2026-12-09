"""Optional UI check with a temporary database/server and Playwright's bundled Node.

Run: python tests/browser_boundaries_smoke.py [--chromium-executable /path/to/chrome]
Requires the optional Playwright package and Chromium; no separate Node install.
The workshop database is never opened. The bundled Node runs the accompanying JS.
"""
import argparse
import importlib.util
import logging
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
from werkzeug.serving import make_server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium-executable', default='')
    args = parser.parse_args()
    spec = importlib.util.find_spec('playwright')
    if spec is None:
        parser.error('Install the optional Playwright package and Chromium first.')
    driver = Path(next(iter(spec.submodule_search_locations))) / 'driver'
    node = driver / ('node.exe' if sys.platform == 'win32' else 'node')
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with TemporaryDirectory(prefix='breachlab-boundaries-ui-') as temp:
        app = create_app({'TESTING': True, 'DATABASE': str(Path(temp) / 'lab.db')})
        server = make_server('127.0.0.1', 0, app)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run([str(node), str(Path(__file__).with_suffix('.js')),
                            f'http://127.0.0.1:{server.server_port}', str(driver / 'package'),
                            args.chromium_executable, str(Path(__file__).resolve().parents[1] / 'artifacts')],
                           check=True, timeout=180)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == '__main__':
    main()
