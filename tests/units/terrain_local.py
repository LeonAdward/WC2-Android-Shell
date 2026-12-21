"""Run the CI terrain shader checks directly against the installable overlay."""
import argparse
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile
import zlib

from playwright.sync_api import sync_playwright
from terrain_atlas import verify as verify_terrain

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overlay', type=Path)
    parser.add_argument('babylon', type=Path, help='Babylon 9.35.0 browser bundle')
    parser.add_argument('--chrome', default='/usr/bin/chromium')
    parser.add_argument('--out', type=Path, default=ROOT / 'renders')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    assert sha256(args.babylon.read_bytes()).hexdigest() == 'e7489b1ba1044cb296b6cad3a5732309cc18fdc6873fd009dc585de34e4388e2'
    with ZipFile(args.overlay) as overlay, sync_playwright() as driver:
        verify_terrain(overlay.read('assets/wc2-world3d/relief.bin'))
        errors = []

        def serve(route):
            path = urlsplit(route.request.url).path.lstrip('/')
            if path in ('test.html', 'terrain_test.js'):
                return route.fulfill(path=ROOT / path)
            if path == 'Code/babylon.js':
                return route.fulfill(path=args.babylon)
            if path in ('terrain-130.u16', 'terrain-294.u16'):
                data = zlib.decompress((ROOT / path).with_suffix('.ids').read_bytes())
            elif 'assets/' + path in overlay.NameToInfo:
                data = overlay.read('assets/' + path)
            else:
                errors.append('unexpected ' + path)
                return route.fulfill(status=404)
            mime = 'application/javascript' if path.endswith('.js') else 'application/octet-stream'
            return route.fulfill(body=data, content_type=mime)

        browser = driver.chromium.launch(executable_path=args.chrome, args=[
            '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
            '--disable-dev-shm-usage',
        ])
        page = browser.new_page(viewport={'width': 540, 'height': 300})
        page.route('**/*', serve)
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
        try:
            page.goto('http://localhost/test.html')
            page.add_script_tag(url='terrain_test.js')
            data = page.evaluate('() => terrainQA()')
            assert not errors, errors
            assert len(data['images']) == 6
            for name, encoded in data['images'].items():
                (args.out / (name + '.png')).write_bytes(b64decode(encoded))
            rows = json.dumps(data['rows'], indent=2)
            (args.out / 'terrain.json').write_text(rows)
            print(rows)
        finally:
            if errors:
                print(*errors, sep='\n')
            browser.close()


if __name__ == '__main__':
    main()
