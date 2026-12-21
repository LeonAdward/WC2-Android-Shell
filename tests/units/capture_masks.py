"""Offline numeric test fixture generator. Needs Pillow and the Babylon 7 GUI APK."""
import io
from pathlib import Path
import sys
from zipfile import ZipFile
import zlib

from PIL import Image


def sample(archive, tile):
    # A four-cell margin surrounds the 500x500 playable square. Keep only
    # nearest-neighbour IDs and the one-bit sea test. Discard border metadata.
    raw = archive.read(f'assets/wc2-zone-ids/hd_{tile}.png')
    with Image.open(io.BytesIO(raw)) as img:
        assert img.size == (508, 508) and img.mode == 'RGBA'
        ids = img.crop((4, 4, 504, 504)).resize((128, 128), Image.Resampling.NEAREST)
    sample = bytearray()
    for r, g, b, _ in zip(*[iter(ids.tobytes())]*4):
        key = r + 256 * (g & 31)
        assert 0 < key <= 8192
        sample.extend((key + (0 if b & 31 else 0x8000)).to_bytes(2, 'little'))
    return zlib.compress(sample, 9)


if __name__ == '__main__':
    with ZipFile(sys.argv[1]) as archive:
        for tile in (294, 130):
            out = Path(__file__).with_name(f'terrain-{tile}.ids')
            out.write_bytes(sample(archive, tile))
