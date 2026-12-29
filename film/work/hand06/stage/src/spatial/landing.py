"""Pack the contact field and an eye-relative motion capture for the interactive section."""
import base64
import sys
import tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'src'


def pack(a, dtype='<f4'):
    return base64.b64encode(np.ascontiguousarray(a,dtype).tobytes()).decode('ascii')


def field():
    raw = np.memmap(ROOT/'work/orig0.vtx',dtype='f',mode='r').reshape(-1,10)
    cols = int(np.flatnonzero(raw[:8192,2] != raw[0,2])[0])
    rows = int(np.flatnonzero(raw[::cols,8] != 1)[0])
    grid = raw[:cols*rows,:3].reshape(rows,cols,3)
    return grid


def clearances():
    from scipy.interpolate import RegularGridInterpolator
    path = np.fromfile(ROOT/'work/path.bin','<f4').reshape(-1,24)[::2]
    p = path[1264:1471]
    data = field()
    ground = RegularGridInterpolator((data[:,0,2],data[0,:,0]),data[:,:,1])
    levels = ground(p[:,[2,0]])
    above = p[:,1]-levels
    assert above.min() > 0
    return dict(first=1264,heights=pack(above))


def ground():
    grid = field()
    raw = np.memmap(ROOT/'work/orig0.vtx',dtype='f',mode='r').reshape(-1,10)
    rows,cols = grid.shape[:2]
    x,z = grid[0,:,0],grid[:,0,2]
    assert np.all(np.diff(x)>0) and np.all(np.diff(z)>0)

    def retain(a,lo,hi,spacing,anchor):
        result = []
        # Keep the central section sample exactly. Avoid float32 slivers.
        for i in np.flatnonzero((a>=lo)&(a<=hi)):
            if not result or a[i]-a[result[-1]] >= spacing[i]:
                result.append(i)
        last = int(np.argmin(np.abs(a-anchor)))
        return np.unique([j for j in result if abs(a[last]-a[j]) > .007]+[last])

    xx = retain(x,-81,81,np.interp(abs(x),[0,.6,1.1,2.4,5,12,24,64],
                                   [.021,.023,.039,.073,.125,.45,1.8,5.1]),0)
    zz = retain(z,2444,2616,np.interp(z,[2450,2480,2496,2508,2519,2524,2527,2528,2530,2534,2548,2600],
                                     [1.48,.97,.35,.27,.19,.062,.023,.016,.035,.16,.74,3.2]),2527.836)
    # Retain every real cell where boot tips and fingers brace on the
    # steep lip. Skipping even a single station there shifts some contacts.
    xx = np.union1d(xx,np.flatnonzero(abs(x)<=.68))
    zz = np.union1d(zz,np.flatnonzero((z>=2525.28)&(z<=2529.74)))
    # 1 mm elevation increments relative to the local 280 m lip.
    level = np.rint((grid[zz[:,None],xx,1]-280)*1000)
    assert abs(level).max() < 32767
    data = dict(x=pack(x[xx]),z=pack(z[zz]),y=pack(level,'<i2'))
    start = cols*rows
    if raw[start,8] == 9:
        end = start+int(np.flatnonzero(~np.isin(raw[start:start+1000000,8],[9,3]))[0])
        stones = raw[start:end].reshape(-1,13,10)
        px,_,pz = stones[:,0,:3].T
        size = np.ptp(stones[:,:,:3],axis=1).max(axis=1)
        # Keep the largest fragments on the chute and finer grains by the fingers.
        pick = (np.abs(px)<9)&(pz>2491)&(pz<2537)&(
            (size>.037)|((np.abs(px)<1.5)&(pz>2526.9)&(pz<2529.65)&(size>.018)))
        ids = np.flatnonzero(pick)
        if len(ids)>1700:
            ids = ids[np.argsort(-size[ids])[:1700]]
        pieces = np.rint((stones[ids,:,:3]-[0,280,2515])*1000)
        assert abs(pieces).max() < 32767
        data.update(grit=pack(pieces,'<i2'),material=pack(stones[ids,0,8],'u1'))
    print('Section',len(xx),'×',len(zz),'height range',level.min()/1000+280,level.max()/1000+280)
    return data


def capture():
    if str(SOURCE) not in sys.path:
        sys.path.insert(0,str(SOURCE))
    from blender_capture import Capture
    path = np.fromfile(ROOT/'work/path.bin','<f4').reshape(-1,24)[::2]
    # Use exact production poses throughout the protective block, the impact
    # and the entire climb. Interpolate only legacy fractional study frames.
    first, end = 1264, 2358
    # Sample the actual cloak panel, including the hem and shoulder folds.
    keep = [101179+153*i+j for i in range(0,129,8) for j in range(0,153,8)]
    sampled = np.r_[np.arange(first,1472),np.arange(1929,end)]
    with tempfile.TemporaryDirectory() as temp, Capture(temp) as sampler:
        poses,cloth = sampler.sample(path[sampled].copy(),keep)
    coords = np.rint(cloth[:,:,::-1]*8000)
    assert np.abs(coords).max()<32767
    data = {}
    for name, values in poses.items():
        xyz = np.rint(np.asarray(values)*10000)
        assert xyz.shape == (len(sampled),3) and np.abs(xyz).max()<32767,(name,xyz.shape)
        data[name] = pack(xyz[:,::-1],'<i2')
    print('Captured',len(data),'relative joints,',len(sampled),'poses')
    return dict(first=first,end=end,frames=sampled.tolist(),tracks=data,cloth=pack(coords,"<i2"))
