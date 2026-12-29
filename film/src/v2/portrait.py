"""Build a head from optical landmarks of the supplied film.
Absolute size is estimated from visible ratios. The unseen back is sculpted.
Only the canonical index topology is generic; no character asset is downloaded.
Rebuild the input cache with the local film and src/v2/reference.py for
1037 1087 1112 1162 2376 2436 2614 2645 2890 before running this script."""
import json
from collections import Counter
from reference import cv2,np,template,cache,root
from scipy.interpolate import PchipInterpolator
Q=np.pi
def unit(p):return p/np.maximum(1e-9,np.linalg.norm(p,axis=-1,keepdims=True))
def ease(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3.-2*t)
def gaussian(x,w):return np.exp(-(x/w)**2)
def unpose(n):
 a=np.load(cache/f'fit{n}.npz')
 p=a['lm']*[1,-1,-1]@a['pose'][:3,:3]
 p-=(p[33]+p[263])*.5
 p*=.094/np.linalg.norm(p[33]-p[263])
 return p
def ringFaces(M,N):
 a=np.arange((M-1)*N).reshape(M-1,N);b=np.roll(a,-1,axis=1)
 return np.concatenate([np.stack([a,b,b+N],axis=-1),np.stack([a,b+N,a+N],axis=-1)],axis=0).reshape(-1,3)
def reproject(template,tr,face,uv,mask,base,prior):
 # Barycentric addresses in the original actor's skin atlas. All inputs use
 # the same landmark topology. Retain asymmetry from the full-resolution
 # frontal exposure, and sample a secondary exposure over the cast shadow.
 from scipy.spatial import cKDTree
 H,W=mask.shape
 source=uv*[W,H]
 tri=np.zeros((H,W),np.int32)
 pixel=np.zeros((H,W,3),np.float32)
 for j,index in enumerate(tr):
    pos=source[index]
    lo=np.maximum(0,np.floor(pos.min(0))).astype(int)
    hi=np.minimum([W,H],np.ceil(pos.max(0))+1).astype(int)
    size=hi-lo
    if min(size)<=0:continue
    m=np.vstack([pos.T,np.ones(3)])
    if abs(np.linalg.det(m))<1e-6:continue
    y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
    p=np.stack([x,y,np.ones_like(x)],axis=2)@np.linalg.inv(m).T
    ok=p.min(2)>-1.e-5
    pixel[y[ok],x[ok]]=p[ok]
    tri[y[ok],x[ok]]=j
 index=tr[tri]
 def address(source):
    return (pixel[:,:,:,None]*source[index]).sum(2).astype(np.float32)
 def mapTo(img,lm):
    return cv2.remap(np.float32(img),address(lm),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
 mirror=cKDTree(template).query(template*[-1.,1.,1.])[1]
 assert len(set(mirror.tolist()))==len(mirror)
 counterpart=mapTo(base,source[mirror])
 X,Y,_=np.moveaxis(address(face*1000.),-1,0)
 def blur(x,sigma):
    return cv2.GaussianBlur(np.float32(x),(0,0),sigma)
 def expose(frame):
    lm=np.load(cache/f'fit{frame}.npz')['lm'][:,:2]
    rgb=cv2.imread(str(cache/f'frame{frame}.jpg'))/255.
    p=mapTo(rgb,lm)
    field=(blur(p,19.)+.016)/(blur(mask.astype('f'),19.)[:,:,None]+.021)
    local=(p+.026)/(field+.026)
    local=.67*local+.33*(local@np.array([.18,.65,.17]))[:,:,None]
    return prior*np.clip(local,.13,1.90)**.87
 other=expose(1162)
 cheek=expose(2890)
 socket=gaussian(X-34.,23.)*gaussian(Y+.4,12.)
 malar=gaussian(X-39.,20.)*gaussian(Y+25.,19.)
 shadow=ease(.36,11.,X)*ease(76.,58.,X)*ease(-62.,-41.,Y)*ease(40.,26.,Y)
 projected=counterpart*.78+other*.22
 hemi=blur(projected,4.7)*.56+.44*projected
 skin=base+.957*shadow[:,:,None]*(hemi-base)
 # The fill exposure is unobstructed over the brow. Use its fine detail
 # and the opposite temple to recover pores on the cheek in shadow.
 brow=ease(-6.,6.,Y)*ease(32.,21.,Y)*ease(2.,15.,X)*ease(68.,49.,X)
 skin+=.85*brow[:,:,None]*(.58*other+.42*counterpart-skin)
 eye=ease(.13,.66,socket)
 ocular=.81*counterpart+.19*other
 skin+=eye[:,:,None]*(ocular-skin)
 skin+=.24*malar[:,:,None]*shadow[:,:,None]*(cheek-skin)
 skin+=.24*shadow[:,:,None]*(base-blur(base,1.37))
 skin+=.64*shadow[:,:,None]*(counterpart-blur(counterpart,2.11))
 skin+=.47*brow[:,:,None]*(other-blur(other,2.37))
 # Blend out the cast shadow beside the nostril. Keep each lip corner
 # and dimple independently fitted.
 nose=gaussian(X-17.,14.)*gaussian(Y+24.,21.)
 skin+=.70*nose[:,:,None]*(counterpart-skin)
 jaw=ease(1.,19.,X)*ease(68.,46.,X)*ease(-107.,-87.,Y)*ease(-44.,-58.,Y)
 skin+=.24*jaw[:,:,None]*(counterpart-skin)
 skin+=.61*jaw[:,:,None]*(counterpart-blur(counterpart,2.44))
 temple=ease(55.,76.,abs(X))*ease(-51.,-22.,Y)
 skin+=.82*temple[:,:,None]*(blur(skin,11.2)-skin)
 # The original close-up has a cool iris and bright corneal reflection.
 ix=gaussian(abs(X)-35.2,8.7)*gaussian(Y-1.4,4.3)
 ix=ease(.23,.72,ix)
 skin+=ix[:,:,None]*(skin*[.206,.056,-.069])
 return np.clip(skin,.025,.93)

def make(folder=root/'assets/wardrobe'):
 folder.mkdir(parents=True,exist_ok=True)
 shape,tr=template()
 x=shape[:,:3].copy()
 x-=(x[33]+x[263])*.5
 x*=.094/np.linalg.norm(x[33]-x[263])
 observed=np.stack([unpose(f) for f in [2376,2436,1037,1087,1112,1162,2614,2645]])
 face=.73*np.median(observed,0)+.27*x
 face[:,0]*=-1.048
 face[:,1]*=1.022
 face[:,2]-=.013
 face[:,2]+=.003*gaussian(face[:,0],.037)*gaussian(face[:,1]+.091,.024)
 # Original projected pixels as material coordinates, aligned to the
 # topology above. Estimate a low-frequency illumination field on the face.
 lm=np.load(cache/'fit2376.npz')['lm']
 uv=(lm[:,:2]-[448,0])/640.
 albedo=cv2.imread(str(cache/'frame2376.jpg'))[:640,448:1088].astype(float)/255.
 # Complete a closed head using the outer contour, a mandibular transition
 # and arcs of longitude to the occiput.
 counts=Counter(tuple(sorted(e)) for tt in tr for e in zip(tt,np.roll(tt,1)))
 edges=[e for e,v in counts.items() if v==1];boundary=[10]
 while len(boundary)<len(edges):
    pair=next(e for e in edges if boundary[-1] in e and (e[0] not in boundary or e[1] not in boundary))
    boundary.append(sum(pair)-boundary[-1])
 # Solve for a slowly varying illuminant per channel on the photographic
 # part only. A geodesic feather attenuates the baked-in jaw line, so that
 # the side of the head shares its albedo with the neck at every turn.
 mask=np.zeros(albedo.shape[:2],np.uint8)
 cv2.fillPoly(mask,[np.rint(640.*uv[boundary]).astype('int32')],1)
 feather=ease(.2,31.,cv2.distanceTransform(mask,cv2.DIST_L2,5))[:,:,None]
 prior=np.array([90.,111.,151.])/255.
 support=mask.astype(np.float32)*np.clip(albedo[:,:,2]*3.,.014,1.)
 def average(sigma):
    comp=cv2.GaussianBlur(np.float32(albedo*support[:,:,None]),(0,0),sigma)
    mass=cv2.GaussianBlur(support,(0,0),sigma)
    return comp/np.maximum(mass[:,:,None],.00001)
 near=average(21.)
 far=average(51.)
 relative=(albedo+.078)/(.39*far+.61*near+.078)
 bright=relative@np.array([.185,.643,.172])
 balanced=.336*bright[:,:,None]+.664*relative
 out=np.clip(prior*(.022+np.power(np.clip(balanced,.022,2.33),.878)*.978),.032,.937)
 # The exposed temples are in penumbra in F2376. Preserve natural brows
 # and sclera contrast without baking a second key light into the surface.
 out=reproject(x,tr,face,uv,mask,out,prior)
 out=prior+feather*(out-prior)
 # The triangular face projection leaves a free margin below the left
 # temple. Reserve it for occlusion in the ear cartilage and ear canal.
 ey,ex=np.mgrid[402:630,4:108]
 u=(ex-56.)/46.;v=(516.-ey)/102.
 radius=np.hypot(u,v)
 cavity=gaussian(v+.006,.351)*gaussian(u-.078,.411)
 canal=gaussian(v+.123,.162)*gaussian(u-.182,.196)
 inner=gaussian(radius-.72,.107)*ease(.45,.04,u)*ease(-.57,-.16,v)
 relief=gaussian(radius-.851,.123)*ease(-.89,-.58,v)
 warmth=ease(1.03,.81,radius)
 shade=1.-.192*cavity-.167*canal-.106*inner+.035*relief
 out[ey,ex]=prior*shade[:,:,None]*(1.+warmth[:,:,None]*[-.027,-.026,.026])

 ok=cv2.imwrite(str(folder/'face_skin.jpg'),np.uint8(np.round(np.clip(out,0.,1.)*255)),[cv2.IMWRITE_JPEG_QUALITY,97])
 if not ok:raise OSError(folder/'face_skin.jpg')
 contour=face[boundary]
 # Build an ear-to-ear arc around the actual face rather than a sphere under a mask.
 angle=np.unwrap(np.arctan2(contour[:,0],contour[:,1]+.024))
 neckY=-.010
 back=[]
 for t in np.linspace(0,1,19):
    # The cranium projects above the photographed brow.
    target=np.stack([.076*np.sin(angle),neckY+.104*np.cos(angle),np.full_like(angle,-.098)],1)
    center=np.array([0.,-.012,-.183])
    w=ease(.0,.44,t)
    a=np.maximum(0,t-.29)/.71*Q*.5
    b=target.copy()
    b[:,:2]=center[:2]+(b[:,:2]-center[:2])*np.cos(a)
    b[:,2]=target[:,2]-.085*np.sin(a)
    pos=contour*(1.-w)+b*w
    pos[:,1]+=.010*ease(-.059,-.119,contour[:,1])*np.sin(Q*t)**1.6
    pos[:,2]=np.minimum(pos[:,2],contour[:,2]-.033*t)
    back.append(pos)
 back=np.stack(back)
 # A shared mandibular edge allows uninterrupted normals across the cheek.
 count=len(boundary)
 for j,t in enumerate(np.linspace(0.,1.,len(back))):
    jaw=ease(-.055,-.113,contour[:,1])
    back[j,:,1]+=.010*jaw*np.sin(Q*t)**1.15
    back[j,:,0]*=1.+.048*jaw*np.sin(Q*t)
 # Close the last posterior meridian at a single occipital pole.
 keep=np.r_[np.array(boundary),np.arange((len(back)-2)*count)+len(face),np.full(count,len(face)+(len(back)-2)*count)]
 bfaces=keep[ringFaces(len(back),count)]
 bfaces=bfaces[np.all(bfaces!=np.roll(bfaces,1,axis=1),axis=1)]
 p=np.vstack([face,back[1:-1].reshape(-1,3),back[-1].mean(0)])
 tex=np.vstack([uv,np.tile(uv[boundary],(len(back)-2,1)),uv[boundary].mean(0)])
 # Round the triangular facets while holding the fitted eye sockets,
 # vermilion border and nasal silhouette close to their measurements.
 sub=np.vstack([tr,bfaces]);n=len(tr)
 for _ in range(2):
    edges=np.stack([sub,np.roll(sub,-1,axis=1)],axis=-1).reshape(-1,2)
    pair,inv=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True)
    inv=inv.ravel();a,b0=pair.T
    opposite=np.roll(sub,1,axis=1).ravel()
    adj=np.zeros((len(pair),3))
    np.add.at(adj,inv,p[opposite])
    new=.375*(p[a]+p[b0])+.125*adj
    xyz=np.zeros_like(p);degree=np.bincount(edges[:,0])
    np.add.at(xyz,edges[:,0],p[edges[:,1]])
    curb=np.clip(.51-.29*gaussian(p[:,1],.019)-.16*gaussian(p[:,1]+.070,.017),.19,.51)
    p+=.375*curb[:,None]*(xyz/np.maximum(1,degree)[:,None]-p)
    e=(inv+len(p)).reshape(-1,3)
    a0,b1,c=sub.T;i,j,k=e.T
    sub=np.stack([np.stack([a0,i,k],1),np.stack([b1,j,i],1),np.stack([c,k,j],1),e],1).reshape(-1,3)
    n*=4
    p=np.vstack([p,new]);tex=np.vstack([tex,(tex[a]+tex[b0])*.5])
 # Restore eye relief in the neutral clay view. Eyelids sit forward of
 # the orbit and fall into the natural crease below the eyebrow.
 x,y,z=p.T*1000.
 dist=(abs(x)-34.6)/15.1
 shape=np.maximum(0.,1.-dist*dist)
 upper=shape*6.0-.4
 lower=-shape*2.44-.38
 cornea=3.33*gaussian(dist,.72)*gaussian(y-1.37,6.4)
 lid=.846*gaussian(y-upper,1.27)+.731*gaussian(y-lower,1.28)
 fold=-1.35*gaussian(y-upper-3.03,1.45)-.61*gaussian(y-lower+2.,1.46)
 p[:,2]+=.001*ease(-.06,.46,shape)*ease(-33.,-20.,z)*(cornea+lid+fold)
 # Subtle support over the zygomatic ridge retains the cheek in raking light.
 cheek=gaussian(abs(x)-49.,19.)*gaussian(y+23.,15.)*ease(-52.,-19.,z)
 p[:,2]+=.0016*cheek
 p[:,0]+=.00084*np.sign(x)*cheek
 verts=[p];attrs=[tex]
 indices=[sub];groups=[['face',n*3],['skin',(len(sub)-n)*3]]

 def put(coords,key):
    n,m=coords.shape[:2]
    start=sum(len(i) for i in verts)
    verts.append(coords.reshape(-1,3));attrs.append(np.zeros((n*m,2)))
    triangles=ringFaces(n,m)+start;indices.append(triangles)
    if groups[-1][0]==key:groups[-1][1]+=3*len(triangles)
    else:groups.append([key,len(triangles)*3])
 # A continuous pinna on each side. The cartilage curls over the concha
 # and returns under the scalp. The two ears are mirrored geometrically.
 for side in (-1.,1.):
    theta=np.arange(60)[None,:]*(2*Q/60.)*(-side)
    radius=np.r_[np.linspace(.001,1.,23),np.linspace(.979,.001,8)][:,None]
    outside=ease(25.,21.,np.arange(len(radius))[:,None])
    v=radius*np.sin(theta);u=radius*np.cos(theta)
    top=ease(-.28,.68,v)
    lower=gaussian(v+.71,.32)
    # The upper pole is posterior to the rounded lobe.
    y=33.3*v+1.6*u*top+1.1*np.sin(2*theta)*radius
    z=17.8*u*(.909+.182*top)-.176*y-1.88*lower
    fold=gaussian(radius-.869,.11)*(.57+.43*top)
    helix=4.8*fold*ease(-.89,-.47,v)
    concha=-3.7*gaussian(v+.005,.361)*gaussian(u-.092,.398)
    anti=2.57*gaussian(radius-.555,.118)*ease(.29,-.27,u)*ease(-.57,-.21,v)
    fork=2.1*gaussian(v-.37+.32*u,.087)*gaussian(u+.069,.378)
    tragus=3.35*gaussian(u-.47,.179)*gaussian(v+.208,.167)
    lobe=2.32*gaussian(u+.092,.46)*lower
    earRoot=81.35-.171*z+.062*y-2.01*radius**3
    out=earRoot+helix+concha+anti+fork+tragus+lobe
    out+=4.62*ease(.39,-.77,u)*(.67+.33*top)+1.23*ease(-.56,-.12,v)
    under=66.+12.68*radius**4-.167*z+.06*y
    x=under+outside*(out-under)
    put(.001*np.stack([side*x,-26.9+y,-86.8+z],axis=2),'skin')
    attrs[-1]=np.stack([(56.5+46.*u)/640.,(516.5-102.*v)/640.],axis=2).reshape(-1,2)
 # Keep one draw call for the entire face and ear texture, followed
 # by the untextured scalp and the two hair materials.
 earCount=(len(indices[1])+len(indices[2]))*3
 groups[0][1]+=earCount;groups[1][1]-=earCount
 indices=[sub[:n],indices[1],indices[2],sub[n:]]

 # Follow the photographed temple and the slight leftward widow's peak.
 # The hairline feathers into the skin rather than ending as a hard lip.
 az=np.arange(196)[None,:]*(2*Q/196)-Q
 hairline=PchipInterpolator([0,.18,.43,.58,.80,.94,1.13,1.24,1.32,1.42,1.51,1.62,1.74,1.86,2.12,2.55,Q],
                            [47,53,59,57,43,32,9,-26,-42,-27,-2,4,1,-17,-68,-82,-86])
 def hair(theta,fraction):
    start=hairline(abs((theta+Q)%(2*Q)-Q))
    start+=1.14*np.sin(5*theta)+1.33*np.cos(11*theta)+1.21*np.sin(26*theta)+.64*np.cos(67*theta)
    start+=1.83*gaussian(np.sin(theta)-.30,.34)*np.cos(theta)
    maxth=np.arccos(np.clip((start+7.)/116.,-.94,.96))
    phi=maxth*fraction
    sweep=theta-.598*(1.-fraction)**1.37+.258*np.sin(2*theta-3.55*fraction)*(1.-fraction)
    sweep-=.427*gaussian(np.sin(theta)-.01,.71)*ease(-.71,.35,np.cos(theta))*np.sin(Q*fraction)
    x=np.sin(phi)*np.sin(sweep);z=np.sin(phi)*np.cos(sweep);y=np.cos(phi)
    s=theta*26.+1.31*np.sin(theta*4.+phi*2.3)+2.64*np.sin(6.56*phi-2.*theta)
    crest=gaussian(x+.285,.571)*gaussian(z-.587,.462)
    w=.86*np.sin(s)+.52*np.sin(2.*s-.39)+.36*np.sin(72.*theta+2.*phi)
    w+=.94*np.sin(9.*theta-.731+1.45*np.sin(phi*4.+3.*theta))+.98*np.sin(5.*theta+2.*phi)
    body=1.+(.0126*w+.102*crest)*ease(.0,.353,phi)
    part=gaussian(x-.405,.079)*ease(-.17,.64,z)
    body-=.052*part
    mantle=ease(.843,1.,fraction)
    body-=mantle*(.125+.039*ease(.39,.74,z)+.068*ease(-.10,-.69,z))
    body-=ease(.74,.994,fraction)*ease(.19,.68,z)*.033
    body-=.097*ease(.945,1.,fraction)*ease(.12,-.25,z)
    body+=.025*gaussian(abs(x)-.925,.145)*gaussian(z-.32,.147)*ease(.65,.90,fraction)
    body+=.018*gaussian(theta+.04,.234)*ease(.79,.88,fraction)
    return .001*np.stack([x*86*body,-7+y*116*body,-87+z*114*body],axis=-1)
 put(hair(az,np.linspace(.00001,1.,68)[:,None]),'hair')
 # A combed cap of shallow, tapered elliptical strands and shorter curls
 # along the temples. Keep the forelock wave separate from the back.
 rng=np.random.default_rng(844)
 for i in range(198):
    tip=i>=136
    a=(i+rng.random()*.67)*2*Q/136-Q if not tip else (i-136+rng.random())*3.02/62-1.51
    where=np.linspace(0.,1.,14 if tip else 22)
    start=(.994 if tip else .951)-rng.random()*(.030 if tip else .061)
    phi=start-where*((.123+rng.random()*.296) if tip else (.258+rng.random()*.529))
    twist=.029*np.sin(6.3*where+i)+.016*np.cos(10.37*where+i*1.3)
    spine=hair(a+twist,phi)
    normal=unit(spine-[0.,-.007,-.087])
    b=unit(np.cross(np.gradient(spine,axis=0),normal))
    t=2*Q*np.arange(6)[None,:,None]/6.
    radius=(.00087+.00138*rng.random())*np.maximum(.000054,np.sin(where*Q))**.51
    if tip:radius*=.609
    put(spine[:,None,:]+radius[:,None,None]*(1.53*b[:,None,:]*np.cos(t)+.617*normal[:,None,:]*np.sin(t)),'hairTip')

 V=np.vstack(verts);UV=np.vstack(attrs);I=np.vstack(indices)
 # Preserve the source winding for the Y/Z conversion in Blender.
 # The browser swaps indices 1 and 2 before computing its normals.
 # Preserve the face texture identity across all renderers; center at the
 # corneal midpoint (same origin as the 360 camera).
 print(V.shape,I.shape,V.min(0),V.max(0),groups)
 assert np.isfinite(V).all() and np.isfinite(UV).all()
 assert len(UV)==len(V) and np.min(I)>=0 and np.max(I)<len(V)<65536
 assert sum(count for _,count in groups)==I.size
 out=folder/'head.npz'
 np.savez_compressed(out,v=V.astype('<f4'),tri=I.astype('<u2'),uv=UV.astype('<f4'),groups=json.dumps(groups))
if __name__=='__main__':make()
