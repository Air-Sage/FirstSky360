#!/usr/bin/env python3
"""Prepare the two real hand meshes and one offline 3-D comparison page.

Requires Python, NumPy, and a C++17 compiler on the build Mac. The resulting
page needs only WebGL2 and the browser's own gzip decoder. No network access,
third-party JS, local server or sidecar file is needed to manipulate either mesh.
For example, in film/work/hand06/stage/work/showcase:
    python3 -B build.py --new ../hand/gamma/hands.bin \
      --aux ../hand/gamma/skin.npz --out review.html
The previous geometry always passes through the archived production 05 code.
"""
from pathlib import Path
import argparse, base64, ctypes, gzip, hashlib, html, json, os, re, shutil, struct
import subprocess as sp
import sys, tempfile, time
import numpy as np

HERE=Path(__file__).resolve().parent
PREV=HERE.parents[3]/'flight05/stage'
DEFL=PREV/'assets/wardrobe/hands.bin'
def read(file):
    with Path(file).open('rb') as f:
        n,m,s,ver=struct.unpack('<4I',f.read(16))
        if ver!=1 or not(256<=n<=800_000 and 1000<=m<=1_700_000 and 1<=s<=128):
            raise ValueError((n,m,s,ver))
        faces=np.fromfile(f,'<u4',m*3).reshape(m,3)
        rest=np.fromfile(f,'<f4',n*3).reshape(n,3)
        bank=np.fromfile(f,'<f4').reshape(2,s+1,n,6)
    if int(faces.max())>=n or not(np.isfinite(bank).all() and np.isfinite(rest).all()):
        raise ValueError('Nonfinite poses or invalid triangle indices')
    return faces,rest,bank
def native(cwd,src):
    cxx=shutil.which('clang++') or shutil.which('c++')
    if not cxx:raise RuntimeError('A local C++17 compiler is required')
    env=dict(os.environ,TMPDIR=str(cwd),CLANG_MODULE_CACHE_PATH=str(cwd/'modules'))
    def run(*args):sp.run([cxx,'-std=c++17','-O3',*args],check=True,cwd=cwd,env=env)
    run('-I',str(src.resolve()),str(HERE/'legacy.cpp'),'-o','actor05')
    run('-ffast-math','-dynamiclib' if sys.platform=='darwin' else '-shared','-fPIC','-pthread',str(HERE/'ambient.cpp'),'-o','ambient.so')
    lib=ctypes.CDLL(str(cwd/'ambient.so'))
    lib.irradiance.restype=None
    lib.irradiance.argtypes=6*[ctypes.c_int]+3*[ctypes.c_void_p]
    return lib
def legacy(tmp,file,steps,spread):
    path=tmp/'assets/wardrobe/hands.bin';path.parent.mkdir(exist_ok=True,parents=True)
    path.symlink_to(file.resolve())
    buf=sp.check_output([str(tmp/'actor05'),str(steps),str(spread)],cwd=tmp)
    n,m=struct.unpack_from('<2I',buf)
    tri=np.frombuffer(buf,'<u4',m*3,offset=8).reshape(m,3)
    data=np.frombuffer(buf,'<f4',n*10,offset=8+m*12).reshape(n,10)
    poses=np.frombuffer(buf,'<f4',offset=8+m*12+n*40).reshape(steps+1,-1,6).copy()
    sleeve=np.zeros((n,12),np.float32)
    sleeve[:,:2]=data[:,6:8]*[1,1000]
    sleeve[:,6]=-2.
    cloth=data[None,:,:6].copy();cloth[:,:,:3]*=1000
    return poses,(tri,sleeve,cloth)
def normal(v):
    return v/np.maximum(1.e-9,np.linalg.norm(v,axis=-1,keepdims=True))
def soft(a,b,t):
    t=np.clip((t-a)/(b-a),0,1);return t*t*(3-2*t)
def sample(bank,spread,wr):
    pose=bank[0]+spread*(bank[1]-bank[0])
    pose[:,:,:3]*=1000
    pose[:,:,3:]=normal(pose[:,:,3:])
    if wr:
        # Actor::hand, with the wrist and forearm axes aligned. The final
        # lerp in body.hpp weights the contraction by "join" a second time.
        z=pose[:,:,2]
        join=soft(29,-3,z);under=soft(-6,-31,z)
        scale=1-(.083*join+.154*under)*join
        pose[:,:,:2]*=scale[:,:,None]
    return pose
def auxfields(rest,path):
    x,y,z=rest.T
    data=np.zeros((len(rest),12),'f')
    data[:,:3]=rest;data[:,4]=.5;data[:,6]=-1.
    shift=np.select([x<-48.2,x< -22.45,x<.54,x<23.36],[4,0,1,2],default=3)
    data[:,6]=np.where((z>87)|((x<-47)&(z>32)),shift,-1)
    fields={}
    if path:
        with np.load(path,allow_pickle=False) as f:
            for k in ('nail','blush','crease','digit','ao','albedo'):
                if k in f:
                    attr=f[k].astype('f')
                    if not np.all(np.isfinite(attr)):raise ValueError(k)
                    fields[k]=attr
    for i,k in [(3,'nail'),(4,'blush'),(5,'crease'),(6,'digit')]:
        if k in fields:data[:,i]=fields[k].reshape(len(rest))
    data[:,3:6]=data[:,3:6].clip(0,1)
    if 'albedo' in fields:data[:,9:12]=fields['albedo'].reshape(-1,3).clip(0,1)
    # Nail coordinates are computed on the neutral surface. They travel with
    # each distal phalanx, including the thumb, as the fist closes.
    data[:,7:9]=6.
    for j,(cx,cy,end,diam) in enumerate([(-34.1,4.1,169,12.1),(-10.8,6.3,180,12.65),(12.65,4.2,171,11.95),(33.4,-.7,146.8,10.7),(-62,-17,78,15.5)]):
        assigned=(data[:,6]==j) if 'digit' in fields else shift==j
        tip=assigned & (data[:,3]>.52)
        if 'nail' in fields and tip.sum()>6:
            nail=rest[tip]
            cen=nail.mean(0)
            axes=np.linalg.svd(nail-cen,full_matrices=False)[2]
            up=axes[-1]
            # Use the bone direction to resolve ambiguous nail orientations.
            d=normal(np.array([-.22,.21,.94]) if j==4 else np.array([0.,0.,1.]))
            d=normal(d-up*(d@up))
            across=np.cross(d,up)
            ab=np.stack([across,d],axis=1)
            l,h=np.percentile((nail-cen)@ab,[1.,99.],axis=0)
            coord=((rest-cen)@ab-(h+l)/2)/np.maximum((h-l)/2,1)
            data[assigned,7:9]=coord[assigned].clip(-8,8)
        else:
            if j!=4:
                dx=(x-cx+.052*(z-end+9))/(diam*.501)
                dz=(z-end+9.8)/(diam*.604)
                valid=assigned & (y>cy+2) & (z>100)
            else:
                d=normal(np.array([-6.,8.,27.]))
                b=np.array([-62.,-17.,78.]);N=normal(np.array([-.9,.36,0.]))
                N=normal(N-d*(N@d));across=normal(np.cross(N,d))
                dx=((rest-b)@across)/7.78;dz=(((rest-b)@d)-16.25)/8.18
                valid=assigned & (((rest-b)@N)>2) & (z>49.)
            data[valid,7]=dx[valid].clip(-8,8);data[valid,8]=dz[valid].clip(-8,8)
    return data,fields
def occlusion(lib,tri,poses,quality,threads):
    count,n,_=poses.shape
    ao=np.ones((count,n),dtype='f')
    if quality>0:
        xyz=np.ascontiguousarray(poses,dtype='<f4')
        ix=np.ascontiguousarray(tri,dtype='<i4')
        width=256 if quality<28 else 352 if quality<80 else 448
        lib.irradiance(n,len(tri),count,quality,width,threads,xyz.ctypes.data,ix.ctypes.data,ao.ctypes.data)
    return ao
def pack(tri,data,poses,ao,source,custom,quality):
    count,n,_=poses.shape
    if data.shape!=(n,12) or tri.max()>=n:raise ValueError('Topology and attributes are inconsistent')
    if not np.isfinite(poses).all() or np.max(abs(poses[:,:,:3]))>=327.67:raise ValueError('Coordinates exceed int16 storage range')
    sensor=np.empty((count,n,7),dtype='<i2')
    sensor[:,:,:3]=np.rint(poses[:,:,:3]*100)
    sensor[:,:,3:6]=np.rint(normal(poses[:,:,3:])*12287)
    sensor[:,:,6]=np.rint(ao.clip(0,1)*2047)
    out=sensor.copy()
    out[1:]=sensor[1:]-sensor[:-1]
    # Plane-major deltas make stationary vertices and rigid motion cheap.
    raw=tri.astype('<u4',copy=False).tobytes()+data.astype('<f4',copy=False).tobytes()+out.transpose(2,0,1).tobytes()
    encoded=base64.b64encode(gzip.compress(raw,compresslevel=4,mtime=0)).decode('ascii')
    info=dict(vertices=n,faces=len(tri),steps=count-1,sha=source,bytes=len(raw),customNails=custom,samples=quality)
    return encoded,info
def finger(file,pose,extra,solver,samples,threads):
    tri,rest,bank=read(file)
    assert pose.shape==bank[0].shape
    material,attr=auxfields(rest,extra)
    ao=occlusion(solver,tri,pose,samples,threads)
    if 'ao' in attr:ao*=np.clip(attr['ao'],0,1)
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    return pack(tri,material,pose,ao,digest,'nail' in attr,samples)
def link(s):
    label,_,uri=s.partition('=');uri=uri.strip()
    if not label or not uri or uri.startswith('/') or re.search(r'^[a-zA-Z]+:|^//|[\\<>]',uri):raise ValueError('Use a label and a local relative link')
    return '<a target="_blank" rel="noopener" href="'+html.escape(uri,quote=True)+'">'+html.escape(label)+' <span aria-hidden="true">↗</span></a>'
def build(opt):
    start=time.monotonic()
    src=(HERE/'view.html').read_text()
    for tag,k in [('render.js','JS'),('material.glsl','MATERIAL'),('style.css','CSS')]:
        src=src.replace('%%'+k+'%%',(HERE/tag).read_text())
    with tempfile.TemporaryDirectory(prefix='.compile-',dir=HERE) as tmp:
        tmp=Path(tmp)
        solver=native(tmp,opt.legacy_src)
        with opt.old.open("rb") as f:old_count=struct.unpack("<4I",f.read(16))[2]
        old,cloth=legacy(tmp,opt.old,old_count,opt.spread)
        detail=finger(opt.old,old,opt.old_aux,solver,opt.ao,opt.threads)
        pieces=[('old',detail)]
        _,_,poses=read(opt.new)
        new=sample(poses,opt.spread,not opt.native_wrist)
        pieces.append(('new',finger(opt.new,new,opt.aux,solver,opt.ao,opt.threads)))
        tri,attrs,arm=cloth
        pieces.append(('sleeve',pack(tri,attrs,arm,np.ones((1,len(attrs))),'05',False,0)))
    meta=dict()
    for key,(data,info) in pieces:
        meta[key]=info
        src=src.replace('%%'+key.upper()+'%%',data)
        print(key,info['vertices'],'verts',info['faces'],'tris',info['steps']+1,'poses',len(data),'chars',flush=True)
    if opt.aux:meta['new']['auxSha']=hashlib.sha256(opt.aux.read_bytes()).hexdigest()
    if opt.old_aux:meta['old']['auxSha']=hashlib.sha256(opt.old_aux.read_bytes()).hexdigest()
    meta['preview']={'spread':opt.spread,'wristFit':not opt.native_wrist,'units':'millimetre'}
    src=src.replace('%%META%%',json.dumps(meta,separators=(',',':'))).replace('%%LINKS%%',''.join(link(x) for x in opt.link))
    assert not re.search(r'%%[A-Z]+%%',src)
    tmp=opt.out.with_name(opt.out.name+'.part')
    tmp.write_text(src,encoding='utf-8');tmp.replace(opt.out)
    print('Built',opt.out,opt.out.stat().st_size,'bytes in',round(time.monotonic()-start,2),'s')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--old',type=Path,default=DEFL)
    a.add_argument('--new',type=Path,required=True)
    a.add_argument('--old-aux',type=Path);a.add_argument('--aux',type=Path)
    a.add_argument('--legacy-src',type=Path,default=PREV/'src')
    a.add_argument('--out',type=Path,required=True)
    a.add_argument('--spread',type=float,default=.54)
    a.add_argument('--native-wrist',action='store_true',help='Do not apply the coaxial sleeve fit on the new hand')
    a.add_argument('--link',action='append',default=[],help='Optional local reference, LABEL=relative file name')
    a.add_argument('--ao',type=int,default=64,help='Ambient visibility directions per pose')
    a.add_argument('--threads',type=int,default=3)
    opt=a.parse_args()
    if not 0<=opt.spread<=1 or not 1<=opt.threads<=8 or not 0<=opt.ao<=1024:a.error('Invalid spread, threads or AO budget')
    build(opt)
