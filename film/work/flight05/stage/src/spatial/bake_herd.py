"""Bake the grassland herd in the ray camera's own body frame.
Use one topology for each species throughout the shot. Each instance has its
own per-frame position, orientation, leg cycle, ears, head and tail motion.
"""
import base64, json, os, sys, tempfile, subprocess as sp
from pathlib import Path
import numpy as np
import scipy.linalg
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT)
folder=ROOT/'work/orbits'
raw=r'''
            U count=U(v.size())-first;
            float values[7]={x,z,forward.x,forward.z,scale,ma,(float)count};
            fwrite(values,4,7,stdout);
            for(U i=first;i<v.size();++i){
                const V& a=v[i];
                float pose[]={a.aux,a.v+bounce,a.u};
                fwrite(pose,4,3,stdout);
            }
            if(f==3542.f){
                U faces=U(tri.size());
                fwrite(&faces,4,1,stdout);
                fwrite(tri.data(),sizeof(Face),faces,stdout);
                for(U k=0;k<count;k++)fwrite(&v[k].m,4,1,stdout);
            }
            tri.clear();v.clear();
'''
def compile_source():
    probe=(ROOT/'src/prairie.hpp').read_text()
    probe=probe.replace('if(range>447.f)continue;','').replace('bool close=range<66.f, near=range<145.f;','bool close=true, near=true;')
    probe=probe.replace('int detail=close?9:near?6:4;','int detail=tall?10:6;')
    key='v[i].aux=dot(local,forward);\n            }'
    assert probe.count(key)==1
    probe=probe.replace(key,key+raw)
    src=Path('src/body.hpp').read_text().replace('#pragma once','').replace('#include "prairie.hpp"',probe)
    return ('#include <cstdio>\n'+src+r'''
        int main(){
            Actor a;a.q.scene=1;a.eye={0,0,0};
            for(int j=3542;j<3793;j++){
                a.t=j*1001.f/24000.f;a.f=j;
                a.herd();
            }
        }
        ''').encode()
def pack(y,fmt='<f4'):
    return base64.b64encode(np.ascontiguousarray(y,dtype=fmt)).decode('ascii')
def floorfield(s):
    def get(name):return np.frombuffer(base64.b64decode(s[name]),'<f4')
    x,z=get('x'),get('z')
    h=get('h').reshape(len(z),len(x))
    def surface(xx,zz):
        i=np.clip(np.searchsorted(x,xx)-1,0,len(x)-2)
        j=np.clip(np.searchsorted(z,zz)-1,0,len(z)-2)
        a=(xx-x[i])/(x[i+1]-x[i]);b=(zz-z[j])/(z[j+1]-z[j])
        return np.where(a+b<=1,h[j,i]*(1-a-b)+h[j+1,i]*b+h[j,i+1]*a,
            h[j+1,i+1]*(a+b-1)+h[j+1,i]*(1-a)+h[j,i+1]*(1-b))
    return surface
def analytic(x,z):
    return 1.3*np.sin(.018*z+.014*x)+2.8*np.sin(.011*z-.023*x)+.5*np.cos(.036*z+.037*x)+.3*np.sin(.053*z-.007*x)
def collect(s):
    sheet={}
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        path=Path(temp)/'sample'
        sp.run(['clang++','-std=c++17','-x','c++','-O3','-fno-modules','-I','src','-','-o',str(path)],input=compile_source(),check=True)
        p=sp.Popen([str(path)],stdout=sp.PIPE)
        def arr(n,dtype='f'):
            buf=p.stdout.read(n*4)
            assert len(buf)==n*4,(n,len(buf))
            return np.frombuffer(buf,dtype)
        try:
            for j in range(251):
                offset={}
                for k in range(151):
                    meta=arr(7)
                    x,z,fx,fz,scale,kind,n=meta
                    n=int(n);kind=int(kind)
                    pts=arr(n*3).reshape(n,3)
                    if j==0:
                        num=arr(1,'I')[0]
                        tri=arr(int(num)*3,'I').reshape(-1,3)
                        coat=arr(n)
                        if kind not in sheet:sheet[kind]=[tri,coat,0]
                        ref,color,total=sheet[kind][:3]
                        assert np.array_equal(ref,tri) and np.array_equal(color,coat)
                        sheet[kind][2]=total+1
                    else:
                        a=offset.get(kind,0)
                        sheet[kind][3][j,a]=meta[:5]
                        sheet[kind][4][j,a]=pts
                        offset[kind]=a+1
                    if j==0:
                        sheet[kind].append((meta[:5],pts))
                if j==0:
                    for kind,(tri,coat,n,*poses) in list(sheet.items()):
                        rows=np.empty((251,n,5),'f')
                        poses_all=np.empty((251,n,len(coat),3),'f')
                        for i,(m,y) in enumerate(poses):
                            rows[0,i]=m;poses_all[0,i]=y
                        sheet[kind]=(tri,coat,n,rows,poses_all)
                    print([(k,v[2],len(v[1])) for k,v in sheet.items()],flush=True)
                else:assert all(offset[k]==v[2] for k,v in sheet.items())
            assert not p.stdout.read(1) and p.wait()==0
        finally:
            if p.poll() is None:p.terminate();p.wait()
    return sheet
def normalize(g):
    return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1.e-10)
def normals(y,tri):
    n=len(y);out=np.zeros_like(y)
    i,j,k=tri.T
    for m in range(0,n,64):
        v=y[m:m+64]
        g=np.cross(v[:,j]-v[:,i],v[:,k]-v[:,i])
        for a in range(len(v)):
            for ax in range(3):
                out[m+a,:,ax]=sum(np.bincount(t,g[a,:,ax],minlength=v.shape[1]) for t in (i,j,k))
    return normalize(out).reshape(len(y),-1)
def quantise(ary):
    scale=np.maximum(1e-8,np.abs(ary).max(0)/32750.)
    return [pack(np.rint(ary/scale),'<i2'),pack(scale)]
def asset(ground,kind,tri,coat,n,track,poses):
    tri=tri[:,[0,2,1]]
    # Match the exact triangles of the map under the hooves. The planted
    # feet retain the same few-millimetre compression over the full stride.
    roots=track.reshape(-1,5)
    feet=poses.reshape(-1,len(coat),3)
    x,z,fx,fz,sc=roots.T
    altitude=ground(x,z)
    origin=np.stack((z,altitude,x),axis=-1)
    for start in range(0,len(roots),200):
        sel=slice(start,start+200)
        a=feet[sel]
        i,j=(a[:,:,1]<.5).nonzero()
        if not len(i):continue
        row=i+start
        u,w=a[i,j,0],a[i,j,2]
        X=x[row]+sc[row]*(fx[row]*u+fz[row]*w)
        Z=z[row]+sc[row]*(fz[row]*u-fx[row]*w)
        dh=ground(X,Z)-altitude[row]-analytic(X,Z)+analytic(x[row],z[row])
        v=a[i,j,1]
        q=np.clip((.49-v)/.405,0,1)
        a[i,j,1]+=dh/sc[row]*q*q*(3-2*q)
    assert np.abs(track[:,:,2:]-track[0:1,:,2:]).max()<.0001
    y=feet.reshape(len(feet),-1)
    rest=y.mean(0,dtype='d').astype('f')
    train=np.random.default_rng(8156).choice(len(y),min(len(y),808),replace=False)
    A=y[train]-rest
    vals,V=scipy.linalg.eigh(A@A.T,subset_by_index=[len(A)-30,len(A)-1])
    rank={67:18,68:22,65:22}[kind]
    B=V[:,::-1][:,:rank].T@A
    B/=np.maximum(1.e-7,np.linalg.norm(B,axis=1,keepdims=True))
    coeff=y@B.T-rest[None,:]@B.T
    # Fit the smoothly varying normals in the same basis as positions.
    N=normals(feet[train],tri)
    C=np.column_stack([np.ones(len(train),'f'),coeff[train]])
    norm=np.linalg.lstsq(C,N,rcond=1e-4)[0]
    sq,total,worst=0.,0,0.
    for j in range(0,len(y),256):
        d=(coeff[j:j+256]@B+rest-y[j:j+256]).reshape(-1,3)
        e=(d*d).sum(axis=1)
        sq+=float(e.sum());total+=len(e);worst=max(worst,float(e.max()))
    print('Species',kind,'instances',n,'rank',rank,'rms / peak mm',round((sq/total)**.5*1000,3),round(worst**.5*1000,3),flush=True)
    return dict(code=kind,n=n,indices=pack(tri,'<u2'),coat=pack(coat,'u1'),origin=pack(origin),axis=pack(track[0,:,2:]),
        pos=pack(rest),normal=pack(norm[0]),basis=pack(B),nBasis=pack(norm[1:]),rank=rank,weights=quantise(coeff))
def bake(s):
    sheet=collect(s)
    assert set(sheet)=={65,67,68} and sum(group[2] for group in sheet.values())==151
    ground=floorfield(s)
    result=[]
    for kind in (67,68,65):
        result.append(asset(ground,kind,*sheet.pop(kind)))
    return result
if __name__=='__main__':
    data=json.loads((folder/'data.js').read_text().split('=',1)[1].strip().rstrip(';'))
    herd=bake(data['sets'][1]);out=folder/'herd.json'
    out.write_text(json.dumps(herd,separators=(',',':')))
    print(out,out.stat().st_size)

