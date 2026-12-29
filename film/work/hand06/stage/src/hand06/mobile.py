"""Export the stand-alone right hand in metres. Embedded PBR textures and a grip clip.
The GLB uses one 54% finger spread, the .blend preserves both source banks.
"""
import numpy as np,sys,struct,json,hashlib,math
from pathlib import Path as P
from rig import normals,sm,unit
from check_bank import cache
from scipy.interpolate import PchipInterpolator

def texture_payload(file):
    # ffmpeg marks raw buffers with undefined physical pixel size (0:1).
    # glTF uses normalized square UV texels. Omit that optional PNG chunk.
    data=file.read_bytes()
    if data[37:41]==b'pHYs' and data[41:49]==struct.pack('>II',0,1):
        return data[:33]+data[54:]
    return data
def portable(tag,path):
    root=P('work/hand')/tag
    n,m,k,tris,rest,banks,opposition=cache(root)
    uv=np.load(root/'uv.npy')
    quads=np.load(root/'skin.npz')['quads']
    # glTF is Y-up (+Z toward the viewer). Reverse the winding with the axis exchange.
    mapped=uv.copy();mapped[:,:,1]=1.-mapped[:,:,1]
    corners=np.c_[quads.reshape(-1),np.rint(mapped.reshape(-1,2)*1e6).astype('i')]
    _,rows,back=np.unique(corners,axis=0,return_index=True,return_inverse=True)
    index=quads.ravel()[rows]
    uv0=mapped.reshape(-1,2)[rows]
    q=back.reshape(-1,4)
    T=np.concatenate([q[:,[2,1,0]],q[:,[3,2,0]]],axis=0)
    assert len(index)<65535
    p=.46*banks[0,:,:,:3]+.54*banks[1,:,:,:3]
    # Keep the carpal terminal section under the wrist as a smooth, sealed cap.
    # The suit is a separate movie asset and is intentionally absent here.
    xyz=p[:,index][:,:,[0,2,1]].astype('f')
    N=np.stack([normals(x,tris)[index][:,[0,2,1]]for x in p],axis=0).astype('f')
    def tangents(x,n):
        p=x[T];uv=uv0[T]
        u=uv[:,1]-uv[:,0];v=uv[:,2]-uv[:,0]
        a=p[:,1]-p[:,0];b=p[:,2]-p[:,0]
        area=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        assert np.min(np.abs(area))>1.e-10
        du=unit((a*v[:,1:]-b*u[:,1:])/area[:,None])
        dv=unit((b*u[:,:1]-a*v[:,:1])/area[:,None])
        def avg(d):
            return np.stack([np.bincount(T.ravel(),np.repeat(k,3),minlength=len(n))for k in d.T],1)
        s=avg(du);t=avg(dv)
        s=unit(s-n*np.sum(n*s,axis=1)[:,None])
        hand=np.sign((np.cross(n,s)*t).sum(1))
        assert np.all(np.abs(hand)==1.)
        return np.c_[s,hand].astype('f')
    tan=np.stack([tangents(x,nor)for x,nor in zip(xyz,N)],axis=0)
    buffer=bytearray();views=[];access=[]
    def block(raw,target=None):
        buffer.extend(b'\x00'*(-len(buffer)%4))
        d=dict(buffer=0,byteOffset=len(buffer),byteLength=len(raw))
        if target is not None:d['target']=target
        views.append(d);buffer.extend(raw)
        return len(views)-1
    def attr(data,target=34962,bounds=False):
        x=np.ascontiguousarray(data,dtype='<u2'if target==34963 else '<f4')
        assert np.all(np.isfinite(x))
        count=len(x);typ='SCALAR' if x.ndim==1 else 'VEC'+str(x.shape[1])
        d=dict(bufferView=block(x.tobytes(),target),componentType=5123 if target==34963 else 5126,count=count,type=typ)
        if bounds:d.update(min=x.reshape(count,-1).min(0).tolist(),max=x.reshape(count,-1).max(0).tolist())
        access.append(d);return len(access)-1
    fields=dict(POSITION=attr(xyz[0],bounds=True),NORMAL=attr(N[0]),TANGENT=attr(tan[0]),TEXCOORD_0=attr(uv0))
    faces=attr(T.ravel(),34963)
    keys=[]
    for j in range(1,k+1):
        keys.append(dict(POSITION=attr(xyz[j]-xyz[0],bounds=True),NORMAL=attr(N[j]-N[0]),TANGENT=attr(tan[j,:,:3]-tan[0,:,:3])))
    inputs=np.arange(145,dtype='f')/24.
    clock=PchipInterpolator([0.,.25,1.,1.8,2.65,3.43,4.65,5.6,6.],[0.,.016,.273,.62,1.,1.,.4,.04,0.])
    values=clock(inputs)*k
    W=np.maximum(0,1-np.abs(values[:,None]-np.arange(1,k+1)))
    assert np.all(W.sum(1)<=1.00001)
    times=attr(inputs,None,True);weights=attr(W.ravel(),None)
    images=[]
    for tex in ['Pigment','ORM','Normal']:
        images.append(dict(name=tex,bufferView=block(texture_payload(root/(tex+'.png'))),mimeType='image/png'))
    primitive=dict(attributes=fields,indices=faces,material=0,targets=keys)
    mesh=dict(name='First Flight / hand.R',primitives=[primitive],weights=[0.]*k,extras=dict(targetNames=['Grip %02d'%i for i in range(1,k+1)]))
    material=dict(name='06 · Skin',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),metallicFactor=0.,roughnessFactor=1.),normalTexture=dict(index=2,scale=.72))
    anim=dict(name='Close and release',samplers=[dict(input=times,output=weights,interpolation='LINEAR')],channels=[dict(sampler=0,target=dict(node=0,path='weights'))])
    scene=dict(asset=dict(version='2.0',generator='FirstFlight 06 · posed surface',copyright='Base mesh by Dan Ulrich / Blender Studio Human Base Meshes (CC0). Custom shape, movement and materials.'),
               scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name='Hand.R',mesh=0)],meshes=[mesh],animations=[anim],
               buffers=[dict(byteLength=len(buffer))],bufferViews=views,accessors=access,images=images,materials=[material],textures=[dict(source=i)for i in range(3)])
    raw=json.dumps(scene,ensure_ascii=False,separators=(',',':')).encode()
    raw+=b' '*(-len(raw)%4);buffer.extend(b'\x00'*(-len(buffer)%4))
    with path.open('wb')as fd:
        fd.write(struct.pack('<4sII',b'glTF',2,28+len(raw)+len(buffer)))
        fd.write(struct.pack('<I4s',len(raw),b'JSON'));fd.write(raw)
        fd.write(struct.pack('<I4s',len(buffer),b'BIN\x00'));fd.write(buffer)
    print('GLB',path.stat().st_size,'UV vertices',len(index),'poses',len(keys)+1,'tangent changes',int(np.count_nonzero(tan[:,:,3]!=tan[0,:,3])))
    np.savez('work/qa/mobile-map.npz',id=index,uv=uv0)
if __name__=='__main__':portable(sys.argv[1],P('work/studio/FirstFlight_06_Hand.glb'))
