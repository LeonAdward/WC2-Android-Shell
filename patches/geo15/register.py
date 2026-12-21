"""Warp GMT earth_relief_10m_p (SRTM15+ v2.7) onto the existing WC2 atlas."""
import argparse
import ctypes as c
from ctypes.util import find_library
import hashlib
from pathlib import Path
import zipfile

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator

GRID_HASH = 'bf61348f617ae6c3d6df4f71192362f6eae6861eccabaa0c0334bf3686de8ec9'


def read_dem(path):
    # Pin dimensions, orientation, registration and scale via the file digest.
    if hashlib.sha256(path.read_bytes()).hexdigest() != GRID_HASH:
        raise ValueError('Expected GMT pixel-registered SRTM15+ v2.7 at 10 arc minutes')
    lib = find_library('netcdf')
    if not lib:
        raise RuntimeError('The netCDF C library is required')
    nc = c.CDLL(lib)
    fid, idx = c.c_int(), c.c_int()
    if nc.nc_open(bytes(path), 0, c.byref(fid)):
        raise OSError(f'Unable to open {path}')
    try:
        raw = np.empty((1080, 2160), dtype=np.float64)
        if (nc.nc_inq_varid(fid, b'z', c.byref(idx)) or
                nc.nc_get_var_double(fid, idx, c.c_void_p(raw.ctypes.data))):
            raise ValueError('Missing elevation variable')
        return raw * 0.5
    finally:
        nc.nc_close(fid)


def initial():
    # Thin-plate fit using unwrapped longitude across the Pacific.
    x, y, lon, lat = np.loadtxt(Path(__file__).with_name('control.txt')).T
    fit = RBFInterpolator(np.c_[x, y], np.c_[lon, lat], smoothing=300.)
    gy, gx = np.mgrid[0:701:10, 0:1601:10]
    pred = fit(np.c_[gx.ravel(), gy.ravel()]).T.reshape((2,) + gx.shape)
    return np.stack([(p + shift) * 6 - .5 for p, shift in zip(pred[::-1], (90, 180))])


def warp(g, h, w):
    scale = (np.array(g.shape[1:]) - 1) / [h - 1, w - 1]
    return np.stack([ndi.affine_transform(a, np.diag(scale), output_shape=(h, w),
                                          mode='nearest', order=3) for a in g])


def read_map(path):
    with zipfile.ZipFile(path) as apk:
        buf = apk.read('assets/wc2-world3d/height_world_units_f32.raw')
    return np.frombuffer(buf, '<f4').reshape(701, 1601)


def scan(z, grid):
    return ndi.map_coordinates(z, grid, order=1, mode='grid-wrap')


def refine(z, ref, g):
    # Register smoothed continental boundaries using a bounded update at
    # each scale. The game's mountain elevations are not fitting targets.
    tgt = (ref > .45).astype(float)
    coarse = (scan(z, warp(g, 701, 1601)) > 0).astype(float)
    coords = np.mgrid[:701:2, :1601:2].astype(float)
    dx = np.zeros_like(coords)
    for s, n in [(9, 4), (4, 4), (2, 4), (1, 3)]:
        t = ndi.gaussian_filter(tgt, s)[::2, ::2]
        reference = ndi.gaussian_filter(coarse, s)
        for _ in range(n):
            d = ndi.map_coordinates(reference, coords + dx, order=1, mode='nearest')
            gd = np.array(np.gradient(d, 2))
            u = (t-d)*gd / (np.sum(gd**2, axis=0) + ((t-d)/(s*1.65))**2 + .00001)
            dx += ndi.gaussian_filter(u, (0, 2+s*.35, 2+s*.35))
            dx = ndi.gaussian_filter(dx, (0, 1.1, 1.1))
    return dx


def corrected(g, dx, h, w):
    q = warp(dx, h, w)
    q[0] += np.linspace(0, 700, h)[:, None]
    q[1] += np.linspace(0, 1600, w)
    q /= 10
    out = np.array([ndi.map_coordinates(a, q, mode='nearest') for a in g])
    out[0] = out[0].clip(0, 1079)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['apk', 'grid', 'output']:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    z, ref = read_dem(args.grid), read_map(args.apk)
    g = initial()
    dx = refine(z, ref, g)
    land = ref > .45
    fit = scan(z, corrected(g, dx, *ref.shape)) > 0
    print('Land coverage %.2f%%, IoU %.2f%%' % (100*fit[land].mean(), 100*(fit & land).sum()/(fit | land).sum()))
    heights = scan(z, corrected(g, dx, 2401, 4436)).astype('<f4')
    if not np.isfinite(heights).all():
        raise ValueError('Invalid height field')
    np.save(args.output, heights)
    print('Registered height field SHA-256', hashlib.sha256(heights.tobytes()).hexdigest())


if __name__ == '__main__':
    main()
