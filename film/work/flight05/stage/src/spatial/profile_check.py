"""Check the inset coordinates from the actual track and the rendered profile in each frame."""
import base64
import json
from pathlib import Path
import numpy as np
from embedded_source import embedded

ROOT=Path(__file__).resolve().parents[2]

def profile_points(manifest):
    # Re-derive the red cursor positions independently of the global exporter.
    source=json.loads(embedded('data.js')[len('window.FlightData='):-1])
    a=np.fromfile(ROOT/'work/path.bin','<f4').reshape(-1,24)[::2].astype(float)
    dist=json.load((ROOT/'work/track_speed.json').open())['distance']
    levels=np.frombuffer(base64.b64decode(source['jumps']['heights']),'<f4')
    centers=[(s['xl']+s['xr'])/2 for s in source['sets']]
    regions=((3542,3793),(3793,4050),(4050,4590))
    del source
    coords={}
    for row in manifest['profiles']:
        f,x,y,alpha,l,t,r,b=row
        assert f not in coords and 0<alpha<=1 and 0<=f<4881
        assert 738<l<r<1448 and 122<t<b<327 and r-l>5 and b-t>5,row
        assert abs(b-y+12)<.001
        if f<922:
            phase=min(1,dist[f]/dist[898])
            y0=284
        elif f<1242:
            phase=(f-898)/365
            y0=308-(a[f,1]-1.27)*156
        elif f<1480:
            i=min(198,max(0,f-1264))
            phase=i/198
            y0=308-float(levels[i])*.505
        elif f<2355:
            assert f>=1977
            phase=(f-1977)/377
            y0=308-(a[f,1]-277.75)*24
        elif f<3225:
            phase=(f-2355)/869
            y0=308-(a[f,1]-280.5)*72
        else:
            s,j=next((s,j) for s,(i,j) in enumerate(regions,1) if i+36<=f<j)
            scale=a[j-1,2]
            phase=a[f,2]/scale
            y0=262+(a[f,0]-centers[s])*554/scale
        assert abs(x-814-phase*554)<.01 and abs(y-y0)<.01,row
        coords[f]=row
    # Check the full-opacity interior of each animation, plus all three
    # launches and landings. Fades are tested separately from opaque images.
    for lo,hi in [(0,898),(940,1227),(1256,1464),(1989,2346),(2367,3216),
                  *[(i+47,j-10) for i,j in regions]]:
        assert all(coords[n][3]>.999 for n in range(lo,hi+1)),(lo,hi)
    return coords

def sample_profile(pix,info,offset):
    _,x,y,alpha,l,t,r,b=info
    if alpha<.9:
        return None
    i,j=round(x*.5),round(y*.5+offset)
    marker=pix[j-2:j+3,i-2:i+3].astype(np.int16)
    red=int(np.count_nonzero((marker[:,:,0]-marker[:,:,1]>53)&(marker[:,:,0]-marker[:,:,2]>65)))
    crop=pix[int(t*.5+offset):int(b*.5+offset+1),int(l*.5):int(r*.5+1)]
    figure=int(np.count_nonzero((crop[:,:,1]<133)&(crop[:,:,2]<160)))
    return red,figure

