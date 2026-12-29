"""04 • Three ground-registered leaps through one glacial valley. Run from stage/.
Regenerate orig0.vtx/idx with stock sets & cache.py 0 and rename before this.
All layers use metre coordinates. The surface contains no camera-facing cards.
"""
import sys, os
sys.path.insert(0,'src')
import numpy as np
from scipy.interpolate import PchipInterpolator,RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from sets import Set,fbm,erratic,ramp,normalize
def load(ext,typ,width):
    return np.fromfile('work/orig0.'+ext,typ).reshape(-1,width)
def move(z):
    # Unit slope at both ends. Preserve the original walkable plates.
    p=PchipInterpolator([32.,50.,110.,228.,495.67,525.,582.],
                  [32.,50.,235.08,595.08,1395.67,1425.,1482.])
    return np.where(z<50.,z,np.where(z>495.67,z+900.,p(np.clip(z,50.,495.67))))
def refine(v):
    pads=np.array([235.08,595.08,1395.67])
    zz=[]
    for a,b in zip(v[:-1],v[1:]):
        zz.append(a)
        if b<=50 or a>=1413.:continue
        d=1.05 if a<600 else 1.62
        if abs(pads-a).min()<24:d=.52
        n=int(np.ceil((b-a)/d))
        for i in range(1,n):zz.append(a+i*(b-a)/n)
    zz.append(v[-1])
    return np.unique(np.array(zz,dtype='f'))
def valley(x,z,old):
    ice=fbm(x*.018,z*.012,178,6,.526,.49)
    fracture=fbm(x*.045+.014*z,z*.026-.012*x,185,5,.569,.57)
    flint=fbm(x*.074+.027*z+fracture*.42,.052*z-.045*x,196,4,.566,.72)
    snow=fbm(.182*x-.065*z,.19*z+.033*x,217,4,.51,.25)
    relief=fbm(x*.011,z*.007,259,6,.52,.66)
    h=2.84*ice+2.2*fracture+.55*flint+.47*snow-.64
    mountain=0*x
    # Transverse moraines: entrance, twin buttresses, icefall, then the saddle.
    # cz, cx, relief, half-length along/across, angle of crest from +Z.
    spurs=[(104,27,14,48,22,28),(151,-37,35,59,25,-24),(178,-56,19,61,42,85),
           (164,88,32,73,32,-41),(118,-159,65,127,60,-26),(277,128,55,147,84,26),
           (320,-63,41,93,47,41),(372,71,37,124,56,-14),(432,53,79,98,43,19),
           (458,108,89,149,50,45),(479,-78,64,104,61,72),(511,-156,92,188,80,-32),
           (541,63,31,87,34,-45),(624,-125,88,132,90,14),(670,-52,38,85,60,-12),
           (778,88,105,175,82,-31),(805,-138,66,154,98,47),(846,-63,81,109,54,22),
           (945,-252,163,213,133,49),(1002,167,144,211,116,-36),
           (967,-103,174,172,83,-24),(1010,-26,87,183,76,99),
           (1082,106,141,176,88,38),(1161,-169,129,203,121,-68),
           (1217,115,54,110,48,-20),(1271,172,108,188,90,-41),(1341,-121,61,117,73,28),
           (852,305,180,315,136,24),(568,209,107,191,128,17),(752,-240,135,227,111,-47)]
    for cz,cx,ht,l,w,t in spurs:
        sub=(abs(x-cx)<(l+w)*1.33)&(abs(z-cz)<(l+w)*1.33)
        a=np.deg2rad(t);u=x[sub]-cx;v=z[sub]-cz
        ax=(v*np.cos(a)+u*np.sin(a))/l+.128*relief[sub]+.033*flint[sub]
        ay=(u*np.cos(a)-v*np.sin(a))/w+.19*ice[sub]+.081*fracture[sub]
        ay*=np.where(ay*np.sign(cx)<0,1.10,.84)
        width=np.maximum(0.,1.-np.hypot(ax,ay))
        ridge=width**1.23*(.88+.178*relief[sub]+.162*fracture[sub]+.086*flint[sub]) 
        ridge+=.076*ramp(width,0.,.47)*flint[sub]
        peak=ht*ridge
        orig=mountain[sub]
        mountain[sub]=np.maximum(peak,orig)+.17*np.minimum(peak,orig)
    # Wide, riven, lower ice bed receding into the central saddle. Scale up
    # the feature spacing with the flight, never translate a texture with it.
    h+=mountain*(.89+.042*ice)+ramp(abs(x),93.,361.)*(29+71*relief+23*ice+7*flint)
    water=ramp(z+.41*x,650.,811.)*ramp(z+.23*x,1061.,924.)*ramp(abs(x),305.,105.)
    h-=water*(15.+13.3*ice+4*flint)
    for cz,cx,gradient,width,depth,length,j in [
         (92,12,-.47,3,4,60,0),(132,-38,.72,4.5,6.8,65,1),(159,1,.46,12,19,117,2),
         (181,4,.33,4,7,75,3),(287,8,-.63,6,7,62,4),(334,1,-.51,7,12,96,5),
         (380,-6,-.52,14,22,161,6),(459,23,.45,6,11,122,7),(489,-6,.35,10,17,112,8),
         (515,16,.27,4,6,77,9),(663,-70,.61,6,10,110,10),(764,26,.52,10,11,164,11),
         (810,-50,.69,13,17,162,12),(848,12,.74,5,9,124,13),(896,-18,.61,18,27,172,14),
         (929,-69,.41,6.5,17,143,15),(989,62,.36,9,13,136,16),(1137,-51,-.36,11,19,186,17),
         (1226,4,-.37,14,18,179,18),(1262,-19,-.39,9,11,143,19),(1302,29,-.45,6.5,8,119,20)]:
        sel=(abs(x-cx)<length)&(abs(z-cz)<abs(gradient)*length+width*4)
        s=(x[sel]-cx)/length
        dz=(z[sel]-cz-(x[sel]-cx)*gradient+width*(.27*np.sin(6*s+1.2*j)+.75*ice[sel]+.36*fracture[sel]+.16*flint[sel]))
        a=ramp(abs(s),1.,.56)
        q=abs(dz)/np.maximum(.5,width*(.61+.39*a+.35*fracture[sel]))
        h[sel]+=depth*a*((.136+.143*flint[sel])*np.exp(-((q-1.05)/.27)**2)-
            (.84+.14*ice[sel]+.18*flint[sel])*ramp(q,1.,.37))
    # The final pressure ridge breaks away to expose a blue-ice field.
    # Vary the ablation edge and leave angular stacks in the lee of spurs.
    w=z+.31*x+38*ice+10*fracture-21*relief
    blue=ramp(w,1058.,1117.)*ramp(w,1352.,1281.)*ramp(abs(x+41),289.,132.)
    hollow=blue*ramp(h,49.,7.)
    h-=hollow*(13.9+10.6*relief+2.7*flint)
    line=(z+.31*x+17.5*ice+.91*fracture-24*relief)
    for start,fall,wd in [(1141.,8.,9.),(1159.,7.,5.5),(1192.,9.3,7.),(1249.,8.6,13.),(1295.,5.,4.)]:
        d=abs(line-start-7*fracture)/wd
        h+=hollow*fall*((.26+.27*flint)*np.exp(-((d-1.24)/.44)**2)-ramp(d,1.,.21))
    # Leave a notch sunward of each takeoff site. Do not sacrifice the
    # silhouettes of the flanking crags and the rugged central saddle.
    for cx,cz in [(0,35.08),(-1.6,235.08),(5,595.08),(-7,1395.67)]:
        t=z-cz
        bound=(.088+.034*ice+.014*fracture)*np.maximum(t,.0)+.42+.42*np.maximum(0,abs(x-cx+.424*t)-7.)
        w=ramp(abs(x-cx+.424*t),66.+.213*t,14.+.024*t)*ramp(t,0.,20.)*ramp(t,1240.,976.)
        h-=w*np.maximum(0.,h-bound)
        dis=np.hypot(x-cx,t)
        h=h*ramp(dis,7.,31.)+.018*snow*ramp(dis,2.,11.)*ramp(dis,31.,7.)
    w=ramp(z,51.,74.)*ramp(z,1425.,1398.)*ramp(abs(x),438.,296.)
    return old+w*(h-old)
def build():
    a=load('vtx','<f4',10); ids=load('idx','<i4',3)
    N=2198664
    orig=a[:N].reshape(2088,1053,10); assert np.all(orig[:,:,8]==1)
    u=orig[0,:,0].astype(float);v=orig[:,0,2].astype(float)
    vm=move(v);z=refine(vm)
    i=np.clip(np.searchsorted(vm,z)-1,0,len(v)-2)
    t=np.clip((z-vm[i])/(vm[i+1]-vm[i]),0,1)[:,None,None].astype('f')
    b=orig[i]+t*(orig[i+1]-orig[i])
    b[:,:,2]=z[:,None]
    # Restore exact attributes away from the new geometry.
    sel=(z<49.)|(z>1430.)
    match=np.searchsorted(vm.astype('f'),z[sel]);b[sel]=orig[match];b[sel,:,2]=z[sel,None]
    X=b[:,:,0];Z=b[:,:,2];H=b[:,:,1]
    region=np.ix_((z>=49)&(z<1432),abs(u)<442)
    H[region]=valley(X[region].astype(float),Z[region].astype(float),H[region])
    # Over the whole walk and third landing preserve the broad skylight.
    # Round the flanks of the notch into the sloping rock before it merges.
    sky=np.ix_((z>40.)&(z<2700.),(u>-1200.)&(u<180.))
    sx,sz=X[sky],Z[sky];sh=H[sky]
    grain=fbm(sx*.010,sz*.013,468,5,.57,.5)
    for x0,z0 in [(0.,28.),(-1.6,235.08),(5.,595.08),(-7.,1395.67)]:
        run=np.maximum(sz-z0,0.)
        along=abs(sx-x0+.424*run)
        upper=run*(.093+.029*grain)+.25+(.42+.32*grain)*np.maximum(0,along-14.)
        opening=ramp(along,100.+.3*run,18.+.077*run)*ramp(run,2.,31.)*ramp(run,1240.,913.)
        sh-=opening*np.maximum(sh-upper,0.)
    H[sky]=sh
    loc=(z>=49.)&(z<2680.)
    # Derivatives over triangles, averaging the area-weighted normals to
    # handle the near-coincident samples around the centre line.
    dz,dx=np.gradient(H.astype(float))
    normals=normalize(np.stack((dx/np.gradient(u)[None,:],-np.ones_like(H),dz/np.gradient(z)[:,None]),-1))
    near=abs(u)<.12
    normals[:,near]=normalize(np.clip((normals[:,np.argmin(abs(u+.16))]+normals[:,np.argmin(abs(u-.16))])[:,None,:],-2,2))
    b[loc,:,3:6]=normals[loc]
    b[loc,:,9]=np.clip((gaussian_filter(H,2.3)-H)[loc]/(.157+np.sqrt(abs(u)+.17)*.21),-.2,.81)
    H2=RegularGridInterpolator((z,u),H,bounds_error=False,fill_value=0.)
    H1=RegularGridInterpolator((v,u),orig[:,:,1],bounds_error=False,fill_value=0.)
    s=Set(0);s.pieces.append(b.reshape(-1,10));s.count=len(s.pieces[0])
    I=np.arange(s.count,dtype='i').reshape(H.shape)[:-1,:-1].ravel();B=len(u)
    s.idx.extend([np.stack((I,I+1,I+B),1),np.stack((I+B,I+1,I+B+1),1)])
    # Preserve shape and material of each old outcrop. Relocate it rigidly
    # by its anchor rather than stretching the rock with the ground.
    tail=a[N:].copy()
    tri=ids[ids[:,0]>=N]-N
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    near=(tail[:,2]>39.)&(tail[:,2]<605.)
    tr=tri[near[tri].any(1)]
    graph=coo_matrix((np.ones(tr.size,dtype=np.uint8),(tr.ravel(),np.roll(tr,-1,axis=1).ravel())),shape=(len(tail),)*2)
    _,key=connected_components(graph,directed=False)
    sel=np.isin(key,np.unique(key[near]))
    grp=np.unique(key[sel],return_inverse=True)[1]
    if len(grp):
        x,_,zz=[np.bincount(grp,weights=val)/np.bincount(grp) for val in tail[sel,:3].T]
        nz=move(zz)
        offset=H2((nz,x))-H1((zz,x))
        tail[sel,1]+=offset[grp]
        tail[sel,2]+=(nz-zz)[grp]
    tail[(~sel)&(tail[:,2]>495.67),2]+=900.
    s.idx.append(tri+s.count);s.pieces.append(tail);s.count+=len(tail)
    rng=np.random.default_rng(16243)
    for cx,cz,scale in [(-37,149,5),(24,106,3),(67,170,4),(-59,316,5),(56,426,7),(-72,473,6),(46,540,4),(-39,680,7),(85,769,5),(-91,1043,12),(145,998,10),(56,1190,6),(-129,1310,6)]:
        for j in range(15):
            x,z0=rng.normal([cx,cz],[scale*2.4,scale*3.45])
            if abs(x)<11.:continue
            r=scale*(.1+1.13*rng.random()**2)
            y=float(H2((z0,x)))
            erratic(s,x,y-.26*r,z0,r,r*rng.uniform(.74,1.82),r*rng.uniform(.83,1.66),int(rng.integers(9999)))
    np.savez('work/valley04.npz',u=u,z=z,h=H)
    for cx,cz in [(0,35.08),(-1.6,235.08),(5,595.08),(-7,1395.67)]:print(cx,cz,H2((cz,cx)))
    s.save()
if __name__=='__main__':build()
