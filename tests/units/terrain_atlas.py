"""Check all seams in the installed visual atlas without a source game APK."""
from pathlib import Path
from struct import unpack_from
import sys


def verify(atlas):
    columns, rows = 35, 19
    n = 65
    size = 6*n*n + 16*16
    start = 4*(1 + columns*rows)
    assert unpack_from('<I', atlas)[0] == 0x31524657
    offsets = unpack_from('<665I', atlas, 4)
    borders = []
    counts = [0] * 3
    empty = (0,) * (n*n)
    for t, offset in enumerate(offsets):
        if offset:
            assert offset == start, ('tile offset', t+1)
            start += size
            heights = unpack_from('<4225H', atlas, offset)
            levels = atlas[start-256:start]
            assert set(levels) <= {1, 2, 3}
            for lod in range(3):
                counts[lod] += 8192 - 16 * sum(v <= lod for v in levels)
        else:
            heights = empty
            counts = [v+2 for v in counts]
        if t % columns:
            assert borders[t-1][0] == heights[::n], ('west edge', t+1)
        if t >= columns:
            assert borders[t-columns][1] == heights[:n], ('north edge', t+1)
        borders.append((heights[n-1::n], heights[-n:]))
    assert start == len(atlas)
    assert counts[0] > counts[1] > counts[2] > 0
    print('PASS', rows*(columns-1) + columns*(rows-1), 'shared edges. LOD triangle counts', counts)


if __name__ == '__main__':
    verify(Path(sys.argv[1]).read_bytes())
