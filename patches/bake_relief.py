"""Bake the visual atlas only. The simulation's original height map is immutable."""
import argparse
import struct
import zipfile
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

NX, NZ, N = 35, 19, 64
WIDTH, HEIGHT = 35480, 19200
STEP = .0144 * 16
MAGIC = 0x31524657


def axis(size):
    """The last 1024-pixel tile is cropped but still has 64 cells."""
    full, rem = divmod(size, 1024)
    return np.r_[np.arange(full*N)*16, full*1024+np.linspace(0, rem, N+1)]


def shape_map(apk):
    # Heights on shared edges must be byte-identical. A four-vertex tile can
    # represent either a flat interior or open water.
    base = np.full((NZ*N+1, NX*N+1), -1, dtype=np.float32)
    for t in range(NX*NZ):
        data = apk.read(f'assets/wc2-world3d/terrain/tile_{t+1}.bin')
        magic, nv, ni, version = struct.unpack_from('<4I', data)
        assert magic == 0x43324357 and nv in (4, 4225) and version == 17
        h = np.frombuffer(data, '<f4', nv*3, 16)[1::3]
        if nv == 4:
            assert np.ptp(h) == 0
        z, x = (t//NX)*N, (t%NX)*N
        dest = base[z:z+N+1, x:x+N+1]
        value = h[0] if nv == 4 else h.reshape(dest.shape)
        assert np.all((dest < 0) | (abs(dest-value) < .0001))
        dest[:] = value
    return np.maximum(0, base-.045)


def smooth(t):
    x = np.clip(t, 0, 1)
    return x*x*(3-2*x)


def build(apk, dem):
    original = shape_map(apk)
    land = original >= .57999
    x, z = axis(WIDTH), axis(HEIGHT)
    assert dem.shape == (2401, 4436) and np.isfinite(dem).all()
    elev = nd.map_coordinates(dem, np.meshgrid(z/8, x/8, indexing='ij'), order=1)
    # The game coastline is authoritative, including the smallest islands.
    # Suppress remapped seabed and keep a low transition near the shore.
    distance = nd.distance_transform_edt(land).astype('f')
    elev = np.clip(elev, 0, 6500)
    elev[~land] = 0
    low = nd.gaussian_filter(elev, 1.05)
    ridges = low-nd.gaussian_filter(low, 4.2)
    # Compress plateaus, retain river valleys and emphasize local ridgelines.
    rise = np.clip(.000235*low+.00021*ridges+.00007*(elev-low), 0, 1.49)
    rise *= smooth(distance/5)
    # Locally ease the surface around real standing and construction anchors.
    # Shared control points are averaged, never snapped to one province.
    areas = np.frombuffer(apk.read('assets/wc2/expanded/area1.bin'), '<i4', offset=4).reshape(-1, 11)
    points = areas[areas[:,10]==0, 4:10].reshape(-1,2)
    valid = (points>0).all(1) & (points[:,0]<WIDTH) & (points[:,1]<HEIGHT)
    xs, zs = points[valid].T
    pad = np.zeros_like(rise)
    pad[np.searchsorted(z+np.gradient(z)*.5,zs), np.searchsorted(x+np.gradient(x)*.5,xs)] = 1
    pad *= land
    support = nd.gaussian_filter(pad, 1.6)
    deck = nd.gaussian_filter(pad*rise, 1.6)/np.maximum(support, 1e-6)
    blend = .78*smooth(support/.048)*smooth((distance-1)/3)
    rise += (deck-rise)*blend
    # Bound the steepest changes toward the coast and around registration
    # discontinuities. Do not erode the original land/sea silhouette.
    for _ in range(12):
        rise = np.minimum(rise, nd.minimum_filter(rise, 3)+.103)
    rise = nd.gaussian_filter(rise, .65)*smooth(distance/2)
    # Differentiate sandy and rocky coasts without crossing the original
    # shader's political colour threshold (.375..380 in tile coordinates).
    f = np.minimum(1, original/.58)
    coast = nd.gaussian_filter(low, 3)
    transition = smooth((coast-50)/420)
    bevel = f + (transition-.5)*.16*np.sin(np.pi*f)*np.sin(np.pi*(f-.57))
    bevel = np.where((original>.32)&(original<.35), f, bevel)
    h = np.where(land, .58+rise, np.clip(bevel, 0, 1)*.58)
    assert np.array_equal(original>=.335, h>=.335)
    h = np.round(h*10000).astype('<u2')
    return h, light(h.astype('f')*.0001, x, z)


def light(h, x, z):
    # Directional occlusion toward the north-west. Short shadows are soft,
    # long shadows only appear where a higher ridge obstructs the sky.
    dz, dx = np.gradient(nd.gaussian_filter(h, .70), z*.0144, x*.0144)
    normal = np.stack((-dx,np.ones_like(h),-dz), axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    shade = np.zeros_like(h)
    for i in (1,2,3,5,8,12):
        slope = (h[:-i,:-i]-h[i:,i:])/(STEP*np.sqrt(2)*i)
        np.maximum(shade[i:,i:],smooth((slope-.09)/.45),out=shade[i:,i:])
    concavity = (nd.gaussian_filter(h, 2.4)-h)*7+(nd.gaussian_filter(h, 6)-h)*2
    occ = nd.gaussian_filter(np.clip(.67*shade+np.maximum(0,concavity),0,1),.85)
    rgba = np.empty(h.shape+(4,),np.uint8)
    rgba[:,:,:3] = np.rint(normal*127+128)
    rgba[:,:,3] = np.rint(occ*255)
    rgba[h==0] = [128,255,128,0]
    return rgba


def levels(grid):
    # In each 4x4 patch, the reduced mesh retains all 16 rim vertices
    # and its centre. Check the exact height change at the eight skipped
    # nodes. The fan's inner nodes fall halfway along centre-to-rim lines.
    center = grid[2::4,2::4].astype('i')
    error = np.zeros_like(center)
    for j in range(3):
        for i in range(3):
            rim = grid[j*2:j*2+64:4, i*2:i*2+64:4]
            inner = grid[j+1:j+65:4, i+1:i+65:4].astype('i')
            error = np.maximum(error, abs(center+rim-2*inner))
    blocks = np.lib.stride_tricks.sliding_window_view(grid,(5,5))[::4,::4]
    # Preserve the shoreline at every zoom.
    coastal = (blocks.min((2,3))<5800)&(blocks.max((2,3))>0)
    return np.where(coastal,3,np.where(error<=100,1,np.where(error<=480,2,3))).astype('u1')


def bake(apk, dem):
    h, rgba = build(apk,dem)
    out = bytearray(4*(1+NX*NZ))
    struct.pack_into('<I',out,0,MAGIC)
    counts = np.zeros(3,dtype=int)
    for i in range(NX*NZ):
        z,x = i//NX*N,i%NX*N
        grid = h[z:z+65,x:x+65]
        if not grid.any():
            counts += 2
            continue
        struct.pack_into('<I',out,(i+1)*4,len(out))
        out += grid.tobytes()
        out += rgba[z:z+65,x:x+65].tobytes()
        lod = levels(grid)
        out += lod.tobytes()
        counts += [8192-16*np.count_nonzero(lod<=j) for j in range(3)]
    print('near/middle/far triangles',counts.tolist(),'height',h.max()/10000,'bytes',len(out))
    return bytes(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('apk')
    parser.add_argument('dem')
    parser.add_argument('out')
    args = parser.parse_args()
    with zipfile.ZipFile(args.apk) as src:
        Path(args.out).write_bytes(bake(src,np.load(args.dem)))
