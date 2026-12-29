"""Bundle the actual white sets, camera keys and synchronized movie reference for offline use."""
import base64,json,numpy as np,os,sys,subprocess
from pathlib import Path
from hashlib import sha256
from scipy.interpolate import RegularGridInterpolator
import landing
from embedded_source import content,archive
here=Path(__file__).resolve().parent
root=here.parents[1]; os.chdir(root)
wk=Path('work/orbits');wk.mkdir(exist_ok=True)
lib=Path(os.getenv('NODE_PATH',str(Path.home()/'projects/icg-studio-vr/node_modules')))
def blob(v): return base64.b64encode(v).decode('ascii')
def pack(a,t='f'):return blob(np.ascontiguousarray(a,dtype=t).tobytes())
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def mesh(d,mask,material_ids=False):
    faces=d['tri'][mask]
    ind,remap=np.unique(faces.ravel(),return_inverse=True)
    out=[pack(d['v'][ind][:,::-1]),pack(remap,'I')]
    if material_ids:
        m=np.zeros(len(ind),dtype='u1')
        m[remap.ravel()]=d['mat'][mask].repeat(3)
        out.append(pack(m,'B'))
    return out
def canyon_extent():
    """Use the actual travel envelope, not the old uniform metres/frame step."""
    path=np.fromfile('work/path.bin','<f4').reshape(-1,24)[::2]
    points=path[path[:,7]==3,:3].astype(float)
    assert len(points)>48 and np.isfinite(points).all()
    x,_,z=points.T
    dx=max(525.,.098*np.ptp(z))
    before=max(105.,abs(z[24]-z[0]))
    after=max(120.,abs(z[-1]-z[-29]))
    width=float(np.clip(6.45*(np.ptp(z)/2300.)**.36,6.45,9.1))
    return ('峡谷',int(np.floor(x.min()-dx)),int(np.ceil(x.max()+dx)),
            int(np.floor(z.min()-before)),int(np.ceil(z.max()+after)),0,width)
def geography():
    # bounds in metres, including the camera runway and the neighbouring relief.
    sets=[]
    for n,(name,xl,xr,zl,zr,bottom,w) in enumerate([
        ('极地冰原',-2050,2050,-430,7500,0,9.7),
        ('草原',-540,620,-103,1477,0,5.25),
        ('海岸',-683,683,-120,1785,0,5.55),
        canyon_extent(),
        ('云顶',-1210,1210,-855,1240,1024,3.63),
        ('近地轨道',-249000,249000,-115000,465000,0,4.46)]):
        d=dict(np.load(f'work/block{n}.npz'))
        s=dict(name=name,xl=xl,xr=xr,zl=zl,zr=zr,bottom=bottom,w=w)
        x=np.linspace(xl,xr,[114,92,108,188,48,59][n])
        z=np.linspace(zl,zr,[236,143,163,292,42,66][n])
        if n==0:
            x=np.unique(np.r_[x,np.linspace(-32,32,34),np.linspace(-4,4,21),np.linspace(-3.2,3.2,49),np.linspace(-389,389,51)])
            z=np.unique(np.r_[z,np.linspace(-28,60,58),np.linspace(61,560,86),np.linspace(2460,2590,58),np.linspace(2491,2534,135),np.linspace(2521,2538,27)])
            # Prevent near-coincident stations from becoming thin vertical
            # slivers when the denser landing corridor is packed as float32.
            x,z=np.unique(x.astype('f')),np.unique(z.astype('f'))
        if n==2:z=np.unique(np.r_[z,np.arange(385,492,2.)])
        X,Z=np.meshgrid(x,z)
        if n==0:
            field=landing.field()
            actual=RegularGridInterpolator((field[:,0,2],field[0,:,0]),field[:,:,1])
            H=actual((Z,X))
            # Continue the snow field beyond the display stand, sharing its
            # exact boundary vertices. Head and follow views can turn around.
            s['range']=[]
            for axis,lo,hi in [('x',-9820,xl),('x',xr,9820),('z',-7640,zl),('z',zr,11200)]:
                vals=np.linspace(lo,hi,45)
                u,v=(vals,z) if axis=='x' else (np.unique(np.r_[np.linspace(-9820,xl,45),x,np.linspace(xr,9820,45)]),vals)
                ux,vz=np.meshgrid(u,v)
                s['range'].append([pack(u),pack(v),pack(actual((vz,ux)))])
        elif n<=2:
            t=d['tri'][d['mat']==[1,20,24,30][n]]
            v=d['v'][:t.max()+1]
            a=np.where(np.diff(v[:,2])!=0)[0][0]+1
            v=v.reshape(-1,a,3).astype(float)
            if n==2:v=v[:np.where(np.diff(v[:,0,2])<=0)[0][0]+1]
            U=v[:,0,2]; idx=np.r_[True,np.diff(U)>0]; v=v[idx];U=U[idx]
            M=np.array([np.interp(x,r[:,0],r[:,1]) for r in v])
            H=RegularGridInterpolator((U,x),M,bounds_error=False,fill_value=None)((Z,X))
            if n==2:H=np.maximum(H,0.)
            # Extend the exact tabletop edge into the far distance. The
            # water and the meadow use the same material on both sides.
            s['apron']=[]
            for outer,inner in [(-11600.,xl),(11600.,xr)]:
                u=np.linspace(inner,outer,55)
                U,V=np.meshgrid(u,z)
                edge=H[:,0 if inner==xl else -1,None]
                low=0. if n==2 else (.11*np.abs(np.sin(.0029*V))+.077)*73.
                level=low+(edge-low)*np.exp(-abs(U-inner)/125.)
                s['apron'].append([pack(u),pack(z),pack(level)])
            u=np.unique(np.r_[np.linspace(-11600,xl,55),x,np.linspace(xr,11600,55)])
            for outer,inner in [(-11600.,zl),(11600.,zr)]:
                v=np.linspace(inner,outer,54)
                U,V=np.meshgrid(u,v)
                side=H[0 if inner==zl else -1]
                level=np.interp(u,x,side)[None,:]
                rim=0. if n==2 else (.11*abs(np.sin(.0029*inner))+.077)*73.
                edge=rim+(level-rim)*np.exp(-abs(u-u.clip(xl,xr))/125.)
                low=0. if n==2 else 32.+17.*np.cos(.0017*V+.0024*U)*np.sin(.003*V)
                level=low+(edge-low)*np.exp(-abs(V-inner)/280.)
                s['apron'].append([pack(u),pack(v),pack(level)])
        elif n==3:
            H=np.full_like(X,-47.)
            # Keep both banks all the way to the distant plateau. The global
            # tabletop alone clips a duplicate to its compact display bounds.
            s['cliffs']=mesh(d,d['mat']==30)
        elif n==4:
            H=np.full_like(X,bottom)
        else:
            H=np.sqrt(6371000.**2-X**2-Z**2)-6371000.
            s['marble']='data:image/jpeg;base64,'+blob(Path('assets/land_ocean_ice_cloud_2048.jpg').read_bytes())
        s.update(h=pack(H),x=pack(x),z=pack(z))
        if n==0:
            v=d['v'][d['tri'][:,0]]
            # Remove the obsolete flat landing debris from the simplified set.
            s['ice']=mesh(d,np.isin(d['mat'],[2,3,4])&(v[:,2]<2400))
            s['hills']=mesh(d,d['mat']==5)
            s['ship']=mesh(d,(d['mat']>=10)&(d['mat']<15),True)
            s['deck']=mesh(d,d['mat']==15)
        if n==1:
            valid=d['v'][d['tri'],2].max(axis=1)<zr
            s['stems']=mesh(d,valid&(d['mat']==22))
            s['tops']=mesh(d,valid&(d['mat']==21))
        if n==2:
            m=np.abs(d['v'][d['tri'],0]).max(axis=1)<xr
            s['ice']=mesh(d,m&(d['mat']==25))
        if n==3:s['arch']=mesh(d,np.isin(d['mat'],[31,32]))
        sets.append(s)
    return sets
if 'quick' not in sys.argv or not ((wk/'data.js').exists() or archive.is_file()):
    data=json.load(open('work/track_speed.json'))
    data.update(sets=geography(),inset=pack(np.fromfile('work/path_insert.bin','<f4').reshape(-1,24)[::2]),keys=pack(np.fromfile('work/path.bin','<f4').reshape(-1,24)[::2]),
        score=json.load(open('work/score.json')))
    data.update(landing=landing.ground(),bones=landing.capture(),jumps=landing.clearances())
    if 'compact' not in sys.argv and (here/'suit.py').is_file():
        from suit import build as full_suit
        data['suit']=full_suit()
    from bake_herd import bake
    data['herd']=bake(data['sets'][1])
    (wk/'data.js').write_text('window.FlightData='+j(data)+';')
if 'data' in sys.argv:sys.exit(0)
subprocess.run([str(lib/'.bin/esbuild'),str(here/'view.js'),'--bundle','--minify','--legal-comments=inline','--format=iife','--outfile='+str(wk/'app.js')],check=True,env={**os.environ,'NODE_PATH':str(lib)})
source=(here/'view.html').read_text()
source=source.replace('/*STYLE*/',(here/'style.css').read_text()).replace('/*DATA*/',content(wk/'data.js').decode('utf-8')).replace('/*APP*/',(wk/'app.js').read_text().replace('</script>','<\\/script>'))
source+='<!-- '+(lib/'three/LICENSE').read_text()+' -->\n'
revision=sha256(source.encode('utf-8')).hexdigest()[:10]
source=source.replace('<head>','<head>\n<meta name="flight-revision" content="'+revision+'">',1)
print('Trajectory revision',revision)
# The review consumes a muted, clock-driven instance. No second video in this frame.
if 'standalone' not in sys.argv:
    embed=source.replace('<html lang="zh-Hans">','<html lang="zh-Hans" data-studio>').replace('<body class="compare">','<body class="studio">')
    embed=embed.replace('</style>',(here/'studio.css').read_text()+'</style>',1).replace('/*MOVIE*/','')
    (wk/'embed.html').write_text(embed,encoding='utf-8')
    del embed
    if 'embed' in sys.argv:sys.exit(0)
source=source.replace('/*MOVIE*/',blob(content(wk/'big.mp4')))
out=Path('delivery/FirstFlight_Trajectory.html')
out.with_suffix('.writing').write_text(source,encoding='utf-8')
out.with_suffix('.writing').replace(out)
print(out, out.stat().st_size)

