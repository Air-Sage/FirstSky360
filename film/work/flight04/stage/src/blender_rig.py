"""Editable scene-C production body, FK skeleton and local pose library.
Uses the same solver as the sampled review geometry. No drivers or runtime
Python are needed to pose the resulting armature. Native source vertex IDs,
UVs, material IDs and topology are preserved for appearance work.
"""
from pathlib import Path
import numpy as np
import math,sys,os,json,re
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'src'))
from blender_capture import Capture, DIGITS, SIDES
SCOPE=ROOT/'work/blender/edition'
ANCHOR=np.array([0.,0.,1.765])
COLUMNS=np.array([0,38,76,114,152])
ROWS=np.array([0,15,29,44,63,83,105,128])
THUMB_PIVOTS=np.array([[-29.,-7.,27.],[-49.,-20.,46.],[-62.,-17.,78.],[-68.,-9.,105.]])
STAGES=json.loads((ROOT/"work/track_speed.json").read_text())["stages"]
BOUNDARY=np.array([(a["f"],a["e"]-1) for a in STAGES])
# Include every pose on the walk-around page and the two transfers of
# support between hand, knee and toe. Frames are always native, zero-based.
LIBRARY=[
    (54,'出舱前行'),(335,'缓步向阳'),(685,'出舱行走'),(788,'仰望'),
    (900,'雪原站定'),(977,'掌心转腕'),(985,'凝视双手'),(1070,'抬头蓄力'),
    (1269,'起跳前压'),(1296,'初跃腾空'),(1321,'第一跃落地'),(1349,'第二跃'),
    (1378,'第二跃落地'),(1424,'越过雪脊'),(1462,'第三跃落地'),(1470,'再次出雪'),
    (1650,'升空'),(1660,'迎风伸臂'),(1823,'高空停顿'),(1910,'失速翻落'),
    (1916,'翻落转肩'),(1948,'迎面格挡'),(1952,'交叉格挡'),(1955,'穿越冰脊'),
    (1964,'脱力下垂'),(1968,'破出山体'),(1976.5,'接触雪面'),(2016,'贴沿滑停'),
    (2047,'原地缓气'),(2060,'右手上探'),(2084,'指尖初露'),(2107,'右掌压稳'),(2169,'右臂支撑'),
    (2232,'左手撑稳'),(2245,'腰部出坑'),(2252,'双掌撑起'),(2268,'松手跪起'),
    (2285,'跪直抬眼'),(2305,'左膝撑地抬右膝'),(2312,'右脚落稳'),(2325,'左脚提跟'),
    (2336,'左脚跟进'),(2345,'左脚踏实'),(2355,'坑沿站稳'),(2740,'转向阳光'),(2963,'下蹲'),
    (3029,'右拳触雪'),(3040,'右膝与右拳承重'),(3226,'卸力前夕'),(3231,'左脚最后支撑'),(3233,'第二次起飞'),(3248,'直升离地'),
    (3343,'音爆加速'),(3400,'冲刺展披风'),(3619,'低飞草原'),(3866,'跃下海崖'),
    (3997,'贴水飞行'),(4334,'峡谷急转'),(4360,'回正穿谷'),(4526,'贴崖掠过'),
    (4559,'穿越石拱'),(4576,'冲向云上'),(4590,'离谷上冲'),(4617,'双臂展开'),
    (4647,'云顶悬停'),(4661,'收臂悬停'),(4705,'冲向太空'),(4708,'急速拔高'),
    (4777,'掠入轨道'),(4810,'近地轨道'),
]

def head_calibration():
    # The Web and Blender versions put the same corneal reference point at
    # the camera. Extract the current upper cervical offset and translation
    # limits as data, without executing the browser script.
    text=(ROOT/'src/spatial/performer.js').read_text()
    def values(expression):
        found=re.search(expression,text)
        if not found: raise ValueError('Missing browser head calibration: '+expression)
        return tuple(float(x) for x in found.groups())
    y,z=values(r'bPos\.set\(0,([.0-9-]+),([.0-9-]+)\)')
    a,b=values(r'aPos\.addScaledVector\(socket,([.0-9-]+)\)\.addScaledVector\(bend,([.0-9-]+)\)')
    span,weight,limit=values(r'const correction=clamp\(\(span-([.0-9]+)\)\*([.0-9]+),0,([.0-9]+)\)')
    return np.array([0.,z,y]),a,b,span,weight,limit


# Index the half-frame simulation in native-frame units. Every high-torque
# move, handoff and scene change is keyed at display cadence at minimum.
# Half-frame contact samples remain available to A and the slow B timeline.
DENSE=(
    (1237,1527), (1780,2382), (2468,2491), (2640,2695),
    (2905,3455), (4120,4173), (4500,4726),
)
HOLD=(
    (1313,1329), (1371,1387), (1456,1474), (1938,1979),
    (2016,2365), (2975,3258), (4552,4636), (4696,4719),
)
def key_indices(q):
    dense=np.concatenate([np.arange(2*a,2*b+1,2) for a,b in DENSE])
    half=np.concatenate([np.arange(a,b) for a,b in [
        (2526,2550),(2622,2658),(2730,2780),(2906,2952),(3858,4095),
        (4158,4232),(4422,4476),(4590,4626)]])
    sparse=np.r_[np.arange(0,len(q)-1,14),np.arange(24,1788,7),
        np.arange(1840,2140,6),np.arange(2498,3001,5),np.arange(3640,3860,8),
        np.arange(4130,4245,3),np.arange(5900,5980,6),np.arange(6436,6520,3),
        np.arange(8644,8692,2),np.arange(9340,9444,6),
        np.arange(3056,3560,4),np.arange(7696,7794,4)]
    boundaries=2*BOUNDARY.ravel()
    poses=np.array([int(2*f) for f,_ in LIBRARY])
    frames=np.unique(np.r_[dense,half,sparse,boundaries,poses])
    # Subdivide rapid turns so that interpolated rigid head channels retain
    # the jaw and skull dimensions even between stored samples.
    while True:
        turn=(np.diff(q[frames,4:7],axis=0)+np.pi)%math.tau-np.pi
        split=(np.diff(frames)>2)&(np.linalg.norm(turn,axis=1)>math.radians(4.))
        if not split.any():break
        frames=np.unique(np.r_[frames,((frames[1:]+frames[:-1])//2)[split]])
    assert frames[0]==0 and frames[-1]==2*BOUNDARY[-1,1]
    assert np.array_equal(q[frames,3],.5*frames)
    return frames


def log(*args):print(*args,flush=True)
def capture(q,rows,chooser=None):
    # The first sample is a quiet relaxed rest frame. The actual movie is
    # independent of it, including full wrist and thumb motion.
    rest=q[0].copy()
    rest[:]=0.
    rest[1]=1.765
    # Keep the legs near neutral rather than in a walking stride.
    rest[13]=1.5707963
    with Capture(SCOPE) as c:
        v,tri=c.mesh(rest)
        assert len(v)==122293 and len(tri)==238728
        start=int(np.flatnonzero(v[:,8]==53)[0])
        cape=(start+153*ROWS[:,None]+COLUMNS).ravel()
        refs={}
        for i,side in enumerate(SIDES):
            left=[45405,73292][i]
            for n,t in [('Forearm',.176),('UpperArm',.473)]:
                vid=left+77*np.argmin(abs(v[left:left+161*77:77,7]-t))
                refs[n+'.'+side]=(vid,vid+38)
            left=[39041,42223][i]
            for n,row in [('Thigh',18),('Shin',56)]:
                vid=left+37*row
                refs[n+'.'+side]=(vid+9,vid+27)
        # Thumb opposition rotates the distal pads through the palm plane.
        # Derive roll from points on opposing surfaces of each phalanx to
        # avoid a half-turn where an axis aligns with the palm normal.
        neutral,branch=hand_groups()
        guides=THUMB_PIVOTS
        for j,(a,b) in enumerate(zip(guides,guides[1:])):
            stem=unit(b-a)
            axis=unit(np.cross(stem,np.array([0.,1.,0.])))
            centre=.5*(a+b)
            pair=[]
            for offset in (-1.,1.):
                target=centre+offset*11.*axis
                delta=np.linalg.norm(neutral-target,axis=1)
                if j:delta[branch!=4]=1.e3
                pair.append(int(np.argmin(delta)))
            for first,side in zip((57802,85689),SIDES):
                refs[digit_bone('Thumb',j,side)]=tuple(first+t for t in pair)
        extra=()
        if chooser:
            keep,*extra=chooser(v[:,[8,6,7]])
        else:keep=[]
        keys=np.r_[cape,np.asarray(list(refs.values())).ravel(),np.asarray(keep,dtype='u4')]
        sample=np.vstack((rest,q[rows]))
        raw,points=c.sample(sample,keys)
        # Keep the review mesh basis unchanged. Only the editable C rig
        # needs extra half-frame guides through the knee and wrist transfers.
        guide_keys=keys[:len(cape)+2*len(refs)]
        guides=points[:,:len(guide_keys)]
        fine=np.setdiff1d(np.r_[np.arange(3955,4728,2),np.arange(5843,5967,2),
                                  np.arange(6049,6065,2),np.arange(6449,6477,2)],rows)
        if len(fine):
            extra_joints,extra_guides=c.sample(q[fine],guide_keys)
            order=np.r_[0,1+np.argsort(np.r_[rows,fine])]
            sample=np.vstack((sample,q[fine]))[order]
            guides=np.vstack((guides,extra_guides))[order]
            raw={name:np.vstack((value,extra_joints[name]))[order] for name,value in raw.items()}
    # Copy the compact part to release the potentially large C++ stream.
    joints={k:np.ascontiguousarray(x,dtype='f8') for k,x in raw.items()}
    cloth=guides[:,:len(cape)].reshape(-1,len(ROWS),len(COLUMNS),3).astype('f8')
    for i,n in enumerate(refs):
        t=len(cape)+2*i
        joints['Roll.'+n]=(guides[:,t]-guides[:,t+1]).astype('f8')
    reduced=np.ascontiguousarray(points[1:,len(cape)+2*len(refs):,:][:,:,[0,2,1]])
    data=dict(raw=v,tri=tri,cloth=cloth,q=sample,joints=joints)
    log('CAPTURE',len(sample)-1,'key times',len(joints),'landmarks',len(v),'vertices')
    return data,reduced,extra

def unit(v):
    return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def smooth(x,a,b):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)
def xyz(v):return v[...,[0,2,1]].astype('f8')
def cape_bone(i,j):return 'Cape.%02d.%02d'%(i+1,j+1)
def digit_bone(d,k,s):return '%s.%02d.%s'%(d,k+1,s)


def heel_clearance(cloth,clock):
    """Restore the outward bow lost to linear segments in the FK strands.
    The production cloth has 129 rows. The seven bones on each strand cut
    through the curved fabric at the heels as the centre of pressure changes.
    Keep the yoke, shoulder, neutral binding and airborne poses untouched.
    """
    f=np.asarray(clock,dtype='d')
    def span(a,b,c,d):return smooth(f,a,b)*(1.-smooth(f,c,d))
    # Distances in metres, measured against the dressed, skinned boots.
    brace=.036*span(2011,2028,2148,2165)+.016*span(2166,2181,2187,2199)
    left=.057*span(2216,2241,2254,2269)+.046*span(2260,2276,2287,2298)
    right=.064*span(2276,2289,2301,2314)
    side=smooth(COLUMNS,31.,112.)
    swing=brace[:,None]+left[:,None]*(1.-.60*side)+right[:,None]*(.57+.43*side)
    spread=smooth(ROWS,42.,82.)
    relief=swing[:,None,:]*spread[None,:,None]
    cloth[...,1]-=relief
    cloth[...,2]+=relief*(.16+.52*span(2133,2146,2151,2162)[:,None,None])
    # A narrow hem correction follows each heel during the handoff.
    # The shoulder stays planted and only the bottom two knots reach full deflection.
    left_pad=.0065*span(2073,2079,2086,2092)+.0135*span(2112,2121,2127,2135)
    right_pad=.012*span(2150,2158,2166,2175)
    falloff=np.array([.14,1.,.92,.12,0.])
    welt=left_pad[:,None]*falloff+right_pad[:,None]*falloff[::-1]
    welt=welt[:,None,:]*smooth(ROWS,60.,97.)[None,:,None]
    cloth[...,1]-=welt
    cloth[...,2]+=.16*welt
    # The rear heel swings out first on standing and again when loading
    # the second launch. Restore the two lower folds lost to FK chords.
    trail=.045*span(2309.,2316.,2321.,2329.)
    settle=.041*span(2930.,2940.,2946.,2957.)
    folds=trail[:,None]*np.array([1.,1.,.24,0.,0.])
    folds+=settle[:,None]*np.array([0.,.14,.98,1.,.12])
    folds=folds[:,None,:]*smooth(ROWS,48.,82.)[None,:,None]
    cloth[...,1]-=folds
    cloth[...,2]+=.16*folds
    # When the spine folds forward, preserve a convex panel over the
    # lower back. Blend the centre over both hips before the leg swings.
    brace_back=(.025*span(2029.,2040.,2048.,2060.)
                +.054*span(2185.,2206.,2266.,2280.)
                +.013*span(2198.,2211.,2220.,2231.)
                +.021*span(2249.,2263.,2266.,2273.))
    bow=.044*span(2942.,2968.,3107.,3136.)+.032*span(2978.,3035.,3087.,3121.)
    middle=np.array([0.,0.,.035,.47,1.,.95,.14,0.])
    hips=np.array([0.,.78,1.,.82,.04])
    lumbar=(brace_back+bow)[:,None,None]*middle[None,:,None]*hips[None,None,:]
    bend=.041*span(2266.,2275.,2279.,2288.)
    outer=np.array([.5,1.,.25,0.,0.])
    skirt=np.array([0.,0.,0.,.05,.28,1.,.83,.1])
    lumbar+=bend[:,None,None]*skirt[None,:,None]*outer[None,None,:]
    cloth[...,1]-=.90*lumbar
    cloth[...,2]+=.60*lumbar
    # Recreate the lift over the lower ribs lost when the dense fabric
    # is reduced to five FK strands. Only the middle rows need clearance.
    swing_up=.056*span(1985.5,1993.8,1995.1,2002.)
    row_weight=np.array([0.,0.,.08,.60,1.,.71,.04,0.])
    column_weight=np.array([0.,.56,1.,.15,0.])
    cloth[...,2]+=swing_up[:,None,None]*row_weight[None,:,None]*column_weight[None,None,:]


def skeleton(data):
    """Targets for a local eye-relative FK action. Independent roll is read
    from transported sleeve/leg frames and the dorsal plane of each wrist."""
    src=data['joints'];q=data['q'];count=len(q)
    J={name:xyz(v)+ANCHOR for name,v in src.items()}
    vec=lambda key:unit(xyz(src[key]))
    bones={}
    def add(name,a,b,ref,parent,group):
        a=np.broadcast_to(a,(count,3)).copy()
        b=np.broadcast_to(b,(count,3)).copy()
        y=unit(b-a)
        l=np.linalg.norm(b-a,axis=1)
        assert np.min(l)>.00008,(name,np.min(l))
        ref=np.broadcast_to(ref,(count,3))
        z=np.cross(ref,y)
        bad=np.linalg.norm(z,axis=1)<.008
        if bad.any():
            aux=np.eye(3)[np.argmin(abs(y[bad]),axis=1)]
            z[bad]=np.cross(aux,y[bad])
        z=unit(z)
        x=np.cross(y,z)
        axes=np.stack((x,y,z),axis=2)
        assert not parent or parent in bones
        bones[name]=(parent,a,b,axes,l,group)
    ex=vec('Right')
    add('Root',[0.,0.,0.],[0.,.32,0.],[1.,0.,0.],None,'00 · 总控')
    hip=J['Hip'];neck=J['Neck'];chest=J['Chest'];head=J['Head']
    spine=[hip,.776*hip+.224*chest,.48*hip+.52*chest,.225*hip+.775*chest,neck]
    arc=vec('Front')
    spine[1]+=.013*arc
    spine[2]+=.008*arc
    parent='Root'
    for i,name in enumerate(['Pelvis','Spine.01','Spine.02','Chest']):
        add(name,spine[i],spine[i+1],ex,parent,'01 · 脊柱与头颈')
        parent=name
    yaw,pitch,roll=q[:,4:7].T
    sy,cy=np.sin(yaw),np.cos(yaw)
    sp,cp=np.sin(pitch),np.cos(pitch)
    sr,cr=np.sin(roll),np.cos(roll)
    rt=np.stack((cy*cr-sy*sp*sr,-sy*cr-cy*sp*sr,cp*sr),1)
    up=np.stack((-cy*sr-sy*sp*cr,sy*sr-cy*sp*cr,cp*cr),1)
    # Match the browser's rotation about the upper cervical joint. During
    # large gaze changes the skull translates toward the collar to avoid
    # a stretched neck. This affects the inspection rig only, not the POV.
    view=np.stack((sy*cp,cy*cp,sp),1)
    local,a,b,rest,gain,limit=head_calibration()
    jaw=ANCHOR+local[2]*up+local[1]*view
    socket=neck+a*vec('Up')+b*vec('Front')
    span=np.linalg.norm(jaw-socket,axis=1,keepdims=True)
    jaw-=unit(jaw-socket)*np.clip((span-rest)*gain,0.,limit)
    add('Neck',neck,jaw,rt,'Chest','01 · 脊柱与头颈')
    add('Head',jaw,jaw+.173*up,rt,'Neck','01 · 脊柱与头颈')
    for side in SIDES:
        n=lambda name:name+'.'+side
        p=lambda name:J[n(name)]
        sh,el,wr,pa=[p(name) for name in ('Shoulder','Elbow','Wrist','Palm')]
        palm_x=vec(n('PalmLateral'))
        arm='02 · 左臂' if side=='L' else '03 · 右臂'
        hand='04 · 左手逐指' if side=='L' else '05 · 右手逐指'
        add(n('Clavicle'),chest,sh,vec('Up'),'Chest',arm)
        add(n('UpperArm'),sh,el,vec('Roll.'+n('UpperArm')),n('Clavicle'),arm)
        add(n('Forearm'),el,wr,vec('Roll.'+n('Forearm')),n('UpperArm'),arm)
        add(n('Hand'),wr,pa,palm_x,n('Forearm'),arm)
        for finger in DIGITS:
            pts=[p(finger+str(j)) for j in range(4)]
            # Four finger metacarpals are independent, as is the thumb saddle.
            name=n('Meta.'+finger)
            orient=vec(n('PalmNormal')) if finger=='Thumb' else palm_x
            add(name,wr,pts[0],orient,n('Hand'),hand)
            for j in range(3):
                child=digit_bone(finger,j,side)
                ref=vec('Roll.'+child) if finger=='Thumb' else orient
                add(child,pts[j],pts[j+1],ref,name,hand)
                name=child
        top,knee,ankle,ball,toe=[p(name) for name in ('Thigh','Knee','Ankle','Ball','Toe')]
        legs='06 · 双腿和足弓'
        add(n('Thigh'),top,knee,vec('Roll.'+n('Thigh')),'Pelvis',legs)
        add(n('Shin'),knee,ankle,vec('Roll.'+n('Shin')),n('Thigh'),legs)
        add(n('Foot'),ankle,ball,ex,n('Shin'),legs)
        add(n('Toes'),ball,toe,ex,n('Foot'),legs)
    # Five independently poseable strands with animated longitudinal stretch.
    cloth=xyz(data['cloth'])+ANCHOR
    heel_clearance(cloth,q[:,3])
    for i in range(len(COLUMNS)):
        prev='Chest'
        for j in range(len(ROWS)-1):
            a,b=cloth[:,j,i],cloth[:,j+1,i]
            ref=unit(cloth[:,j,max(0,i-1)]-cloth[:,j,min(i+1,len(COLUMNS)-1)])
            name=cape_bone(i,j)
            add(name,a,b,ref,prev,'07 · 披风')
            prev=name
    return bones


def hand_groups():
    """Recover split fingers in neutral coordinates directly from the same
    Catmull-Clark topology used to generate the motion cache."""
    with open(ROOT/'assets/wardrobe/hands.bin','rb') as f:
        n,l,_,_=np.fromfile(f,'<u4',4)
        faces=np.fromfile(f,'<u4',int(l)*3).reshape(-1,3)
        rest=np.fromfile(f,'<f4',int(n)*3).reshape(-1,3)
    x,y,z=rest.T
    base=np.arange(n)
    distal=(z>95.)|(x< -51.)
    def root(i):
        while base[i]!=i:
            base[i]=base[base[i]]
            i=base[i]
        return i
    for a,b in zip(faces.ravel(),np.roll(faces,1,axis=1).ravel()):
        if distal[a] and distal[b]:base[root(a)]=root(b)
    ids=np.array([root(i) for i in range(n)])
    mid=np.bincount(ids,weights=x)[ids]/np.bincount(ids)[ids]
    group=np.searchsorted([-47.,-22.45,.54,23.36],mid)-1
    group[group<0]=4
    return rest,group


def skin_field(rest,branch):
    """Metacarpal webbing and an arched transition through the wrist.
    Only neighbouring edges on the actual skin can exchange influence.
    This keeps the separated fingers independent even in a closed fist.
    """
    x,_,z=rest.T
    weights=np.zeros((len(rest),22),dtype=np.float32)
    weights[:,0]=1.-smooth(z,-29.,29.)
    weights[:,1]=1.-weights[:,0]
    for digit in range(5):
        ids=np.flatnonzero(branch==digit)
        p=rest[ids]
        v=p[:,2]
        if digit<4:
            a=[81.,85.,81.,72.][digit]
            b=a+[42.,45.,43.,35.4][digit]
            d=b+[25.,28.,26.,21.][digit]
            # The little finger folds furthest when the supporting palm
            # rolls on the slope. Blend across its distal crease more gently.
            distal=13. if digit==3 else 7.
            gradients=[smooth(v,18.,58.),smooth(v,a-12.,a+14.),smooth(v,b-9.,b+9.),smooth(v,d-distal,d+distal)]
        else:
            guide=THUMB_PIVOTS
            param=np.sum((p[:,None,:]-guide[None,:3,:])*unit(np.diff(guide,axis=0))[None,:,:],axis=2)
            gradients=[smooth(-p[:,0],33.,50.),smooth(param[:,0],-16.,14.),
                       smooth(param[:,1],-16.,12.),smooth(param[:,2],-10.,10.)]
        prev=weights[ids,1].copy()
        for i,k in enumerate(gradients):
            j=1 if i==0 else 1+4*digit+i
            weights[ids,j]=prev*(1.-k)
            prev*=k
        weights[ids,5+4*digit]=prev
    with open(ROOT/'assets/wardrobe/hands.bin','rb') as f:
        n,lc,_,_=np.fromfile(f,'<u4',4)
        faces=np.fromfile(f,'<u4',int(lc)*3).reshape(-1,3)
    assert len(rest)==n
    a=faces.ravel()
    b=np.roll(faces,1,axis=1).ravel()
    order=np.argsort(a)
    a,b=a[order],b[order]
    starts=np.searchsorted(a,np.arange(len(rest)))
    assert np.all(np.diff(starts)>0) and starts[-1]<len(a)
    # The narrowest web edges are about 0.2 mm long. Keep their actual
    # length in the stencil so short edges share the same crease motion.
    influence=1./np.maximum(.15,np.linalg.norm(rest[a]-rest[b],axis=1))
    influence/=np.add.reduceat(influence,starts)[a]
    # Diffuse across the webbing and proximal knuckles. The topological
    # boundary keeps a curled fingertip from pulling the neighbouring hand.
    bridge=(1.-smooth(z,92.,116.))*(1.-smooth(-x,51.,69.))*smooth(z,2.,18.)*(.55+.45*smooth(z,32.,58.))
    for _ in range(52):
        avg=np.add.reduceat(weights[b]*influence[:,None],starts,axis=0)
        weights+=(avg-weights)*(.64*bridge[:,None])
    weights[weights<.0005]=0.
    weights/=weights.sum(1,keepdims=True)
    # Quantize to binary fractions and return the rounding difference to
    # the largest influence so that the stored weights still sum to one.
    scaled=np.rint(weights*8192.)
    scaled[np.arange(len(rest)),np.argmax(scaled,axis=1)]+=8192.-scaled.sum(1)
    assert np.min(scaled)>=0
    return scaled/8192.


def assign_weights(ob,data):
    """Anatomical longitudinal blends, metacarpal fan, elbow cuffs and
    two-dimensional cape weights. All stored influences sum to one."""
    v=data['raw']
    mesh=ob.data
    totals=np.zeros(len(v))
    buckets={}
    def stamp(name,vertices,values):
        if np.ndim(values)==0:values=np.full(len(vertices),values,dtype='d')
        values=np.clip(values,0.,1.)
        take=values>1.e-6
        vertices=np.asarray(vertices)[take]
        vals=values[take]
        totals[vertices]+=vals
        buckets.setdefault(name,[]).append((vertices,vals))
    def chain(ids,names,t,breaks):
        prev=np.ones(len(ids))
        for name,(a,b) in zip(names,breaks):
            rest=smooth(t,a,b)
            stamp(name,ids,prev*(1.-rest))
            prev=prev*rest
        stamp(names[-1],ids,prev)
    # Thorax, cast insignia and belt follow the same spine field.
    ids=np.arange(39041)
    h=v[ids,1]
    chain(ids,['Pelvis','Spine.01','Spine.02','Chest'],h,[(-.82,-.65),(-.64,-.464),(-.46,-.338)])
    # The raised shoulder strip is carried by the upper chest.
    stamp('Chest',np.arange(120916,len(v)),1.)
    rest,branch=hand_groups()
    skin=skin_field(rest,branch)
    for k,side in enumerate(SIDES):
        name=lambda s:s+'.'+side
        leg=[39041,42223][k]
        ids=leg+np.arange(70*37)
        chain(ids,[name('Pelvis').split('.')[0],name('Thigh'),name('Shin'),name('Foot')],v[ids,7],
              [(-.095,.054),(.422,.578),(.925,1.034)])
        ids=leg+70*37+np.arange(16*37)
        chain(ids,[name('Foot'),name('Toes')],v[ids,7],[(.113,.184)])
        ids=[45405,73292][k]+np.arange(161*77)
        chain(ids,[name('Hand'),name('Forearm'),name('UpperArm'),name('Clavicle')],v[ids,7],
              [(-.051,.032),(.239,.382),(.593,.732)])
        first=[57802,85689][k]
        ids=first+np.arange(len(rest))
        names=[name('Forearm'),name('Hand')]
        for finger in DIGITS:
            names.extend([name('Meta.'+finger)]+[digit_bone(finger,j,side) for j in range(3)])
        for label,field in zip(names,skin.T):stamp(label,ids,field)
    ci=101179
    row,col=np.indices((129,153))
    # Piecewise linear weights centre each strand at bone midpoints. Take
    # products before normalization to keep the fabric continuous across seams.
    bases=np.arange(len(COLUMNS))
    bands=np.arange(len(ROWS)-1)
    midpoint=(ROWS[1:]+ROWS[:-1])*.5
    u=np.interp(col,COLUMNS,bases)
    v0=np.interp(row,midpoint,bands)
    idx=(ci+153*row+col).ravel()
    for i in bases:
        for j in bands:
            w=np.clip(1.-abs(i-u),0.,1.)*np.clip(1.-abs(j-v0),0.,1.)
            stamp(cape_bone(i,j),idx,w.ravel())
    assert np.min(totals)>.999 and np.max(totals)<1.001,(totals.min(),totals.max(),np.where(totals<.99)[0][:8])
    for name,items in buckets.items():
        group=ob.vertex_groups.new(name=name)
        idx=np.concatenate([a for a,b in items])
        w=np.concatenate([b for a,b in items])/totals[idx]
        # Group equal weights to avoid per-vertex Blender API overhead.
        w=w.round(7)
        order=np.argsort(w)
        edges=np.r_[0,np.flatnonzero(np.diff(w[order]))+1,len(order)] if len(order) else []
        for a,b in zip(edges[:-1],edges[1:]):
            group.add(idx[order[a:b]].tolist(),float(w[order[a]]),'REPLACE')
    log('BIND',len(ob.vertex_groups),'groups',len(mesh.vertices),'weighted vertices')


def neckline(ob,head,hi=False):
    """Drape the material round the moving occiput in evaluated coordinates.
    The shoulder pins stay put. A smooth maximum along each fabric column
    positions the inner hem, using both sides of the skull as a reference.
    The offset relaxes to zero above the middle back. No topology changes.
    """
    import bpy
    mesh=ob.data
    label='collar_map'
    start=101179 if hi else 0
    width=153 if hi else 43
    height=129 if hi else 35
    span=36. if hi else 10.
    if label not in mesh.attributes:
        row,col=np.indices((height,width))
        data=np.zeros((len(mesh.vertices),3),'f')
        vertices=data[start:start+row.size].reshape(height,width,3)
        vertices[...,0]=col+1
        vertices[...,1]=np.where(row<=span,(row+(1.8 if hi else .65))/span,0.)
        side=np.clip((abs(2.*col/(width-1.)-1.)-.48)/.51,0.,1.)
        anchors=1.-side*side*(3.-2.*side)
        vertices[...,2]=anchors*np.maximum(0.,1.-row/(52. if hi else 15.))**1.2
        attr=mesh.attributes.new(label,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',data.ravel())
    name='领口 · 留出后枕'
    nd=bpy.data.node_groups.new(name+' · '+ob.name,'GeometryNodeTree')
    nd.is_modifier=True
    nd.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    nd.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(kind,x,y):
        n=nd.nodes.new(kind);n.location=(x,y);return n
    def path(a,n,s):
        if type(a) in (int,float):n.inputs[s].default_value=a
        elif type(a) is tuple:n.inputs[s].default_value=a
        else:nd.links.new(a,n.inputs[s])
    def calc(op,a,b,x,y):
        n=node('ShaderNodeMath',x,y);n.operation=op
        path(a,n,0);path(b,n,1);return n.outputs[0]
    def vector(op,a,b,x,y):
        n=node('ShaderNodeVectorMath',x,y);n.operation=op
        path(a,n,0);path(b,n,3 if op=='SCALE' else 1);return n.outputs[0]
    def sample(geo,q,x,y):
        n=node('GeometryNodeSampleIndex',x,y);n.data_type='FLOAT_VECTOR';n.domain='POINT'
        path(geo,n,'Geometry');path(pos,n,'Value');path(q,n,'Index')
        return n.outputs['Value']
    src=node('NodeGroupInput',-1250,360).outputs[0]
    sink=node('NodeGroupOutput',850,360)
    pos=node('GeometryNodeInputPosition',-1250,150).outputs[0]
    idx=node('GeometryNodeInputIndex',-1250,-160).outputs[0]
    off=node('GeometryNodeInputNamedAttribute',-2600,-350)
    off.data_type='FLOAT_VECTOR';off.inputs['Name'].default_value=label
    split=node('ShaderNodeSeparateXYZ',-2400,-350);path(off.outputs['Attribute'],split,0)
    obj=node('GeometryNodeObjectInfo',-4200,350);obj.inputs['Object'].default_value=head
    geo=obj.outputs['Geometry']
    h0=sample(geo,18236 if hi else 5545,-4000,320)
    h1=sample(geo,20136 if hi else 5561,-4000,15)
    avg=vector('SCALE',vector('ADD',h0,h1,-3800,300),.5,-3610,300)
    # Evaluate the contact envelope on two temporary 1D grids. Their
    # size depends on the yoke alone, even in the 122k-point rig.
    def line(count,x,y):
        n=node('GeometryNodeMeshLine',x,y);path(count,n,'Count')
        return n.outputs['Mesh']
    def pull(geo,f,q,x,y):
        n=node('GeometryNodeSampleIndex',x,y);n.data_type='FLOAT';n.domain='POINT'
        path(geo,n,'Geometry');path(f,n,'Value');path(q,n,'Index');return n.outputs['Value']
    points=line(width*int(1.+span),-2520,560)
    edge=line(width,-1930,650)
    stitch=calc('ADD',idx,float(start),-4000,-180)
    loc=sample(src,stitch,-3600,75)
    delta=vector('SUBTRACT',loc,avg,-3390,300)
    rad=node('ShaderNodeVectorMath',-3170,300);rad.operation='LENGTH';path(delta,rad,0)
    risk=node('ShaderNodeMapRange',-2940,300);risk.interpolation_type='SMOOTHSTEP'
    path(rad.outputs['Value'],risk,0)
    path(.181,risk,1);path(.117,risk,2);path(0.,risk,3);path(1.,risk,4)
    yy=pull(src,split.outputs[1],stitch,-2930,-80)
    xx=pull(src,split.outputs[0],stitch,-2670,-100)
    s=calc('MULTIPLY',yy,risk.outputs[0],-2710,245)
    a=calc('POWER',s,18.,-2510,225)
    acc=node('GeometryNodeAccumulateField',-2290,135);acc.data_type='FLOAT';acc.domain='POINT'
    path(a,acc,'Value');path(xx,acc,'Group ID')
    raw=pull(points,acc.outputs['Total'],idx,-2070,225)
    raw=calc('POWER',raw,1./18.,-1880,240)
    spread=calc('POWER',raw,4.,-1660,360)
    blur=node('GeometryNodeBlurAttribute',-1440,275);blur.data_type='FLOAT'
    path(spread,blur,'Value');path(62 if hi else 5,blur,'Iterations')
    b=calc('POWER',blur.outputs['Value'],.25,-1210,320)
    wide=calc('MULTIPLY',b,1.155,-995,350)
    low=calc('MULTIPLY',raw,1.09,-1140,25)
    finish=calc('MAXIMUM',wide,low,-783,250)
    stop=calc('MINIMUM',finish,1.01,-556,240)
    target=calc('SUBTRACT',split.outputs[0],1.,-780,-135)
    aperture=pull(edge,stop,target,-285,260)
    travel=calc('MULTIPLY',aperture,span,-70,225)
    amt=calc('MULTIPLY',travel,split.outputs[2],145,175)
    old=set(nd.nodes)
    whole=calc('FLOOR',amt,0.,-1050,-180)
    frac=calc('FRACT',amt,0.,-700,-480)
    active=calc('MAXIMUM',amt,split.outputs[1],-765,-805)
    mask=calc('GREATER_THAN',active,1.e-6,-415,-820)
    a=calc('MULTIPLY',whole,float(width),-855,-180)
    i0=calc('ADD',idx,a,-645,-140)
    i1=calc('ADD',i0,float(width),-425,-140)
    low=sample(src,i0,-190,245);high=sample(src,i1,-190,-70)
    mix=node('ShaderNodeMix',180,235);mix.data_type='VECTOR'
    path(frac,mix,0);path(low,mix,4);path(high,mix,5)
    # During extreme banks the outer fold can pass behind the ears.
    # Unroll it along the occiput only beyond the clavicle seam.
    dv=vector('SUBTRACT',mix.outputs[1],avg,380,200)
    norm=node('ShaderNodeVectorMath',605,65);norm.operation='LENGTH';path(dv,norm,0)
    mag=norm.outputs['Value']
    station=calc('ADD',split.outputs[1],calc('DIVIDE',amt,span,80,-385),300,-380)
    guard=node('ShaderNodeMapRange',575,-235);guard.interpolation_type='SMOOTHSTEP'
    path(station,guard,0);path(.28,guard,1);path(.52,guard,2)
    path(.10,guard,3);path(.146,guard,4)
    high=calc('MAXIMUM',mag,guard.outputs[0],810,130)
    margin=calc('DIVIDE',high,mag,1030,50)
    corrected=vector('ADD',avg,vector('SCALE',dv,margin,1230,85),1440,87)
    out=node('GeometryNodeSetPosition',1700,345)
    sink.location.x+=1170
    path(src,out,'Geometry');path(mask,out,'Selection');path(corrected,out,'Position')
    path(out.outputs['Geometry'],sink,0)
    for n in nd.nodes:
        if n not in old or n is sink:n.location.x+=1470
    mod=ob.modifiers.new(name,'NODES');mod.node_group=nd
    if not hi and len(ob.modifiers)>1:ob.modifiers.move(len(ob.modifiers)-1,0)


def character_mesh(host,scene,rig,data):
    """Preserve vertex numbering and material information, including the
    relief field and hand coordinates used by the production shader."""
    import bpy
    v,tri=data['raw'],data['tri']
    pos=xyz(v[:,:3])+ANCHOR
    faces=tri[:,[0,2,1]]
    # Match the authored outward normal of the mirrored hand and the
    # recessed bevel. Keep the vertex order used by all weight groups.
    first,last=tri.min(axis=1),tri.max(axis=1)
    reverse=((first>=57802)&(last<73292))|((first>=30987)&(last<36330))
    faces[reverse]=tri[reverse]
    import blender_appearance as finish
    specs=finish.settings()
    mats=finish.materials(specs)
    kinds=v[:,8].astype('i')
    me=host.geometry('C · 服装高模',pos,faces,16,True)
    for name,dtype,values in [('source_id','INT',np.arange(len(v),dtype='i')),('material_id','INT',kinds),
                              ('u','FLOAT',v[:,6]),('v','FLOAT',v[:,7]),('aux','FLOAT',v[:,9])]:
        attr=me.attributes.new(name,dtype,'POINT')
        attr.data.foreach_set('value',np.ascontiguousarray(values))
    normal=me.attributes.new('source_normal','FLOAT_VECTOR','POINT')
    normal.data.foreach_set('vector',xyz(v[:,3:6]).astype('f').ravel())
    uv=me.uv_layers.new(name='SourceUV')
    uv.data.foreach_set('uv',np.ascontiguousarray(v[faces.ravel(),6:8]).ravel())
    # The appearance builder accepts source coordinates and performs its
    # own handedness conversion. Invert that conversion on the final loops,
    # including the mirrored left hand and the recessed crest bevel.
    appearance_tri=faces[:,[0,2,1]]
    finish.suit(me,v,appearance_tri,specs,mats)
    ob=host.link(scene.collection,'C · 服装高模',me)
    ob['说明']='顶点与原模型 0 起序号一致。父对象是骨架。换装请保留顶点组。'
    assign_weights(ob,data)
    neck_a=xyz(data['joints']['Neck'][0])+ANCHOR
    jaw=np.array(rig.data.bones['Head'].head_local)
    eye=jaw-head_calibration()[0]
    head,neck=finish.portrait(host,scene,mats,eye,neck_a,jaw)
    for obj in (ob,head,neck):
        obj.parent=rig
        mod=obj.modifiers.new('FK · 首飞骨架','ARMATURE')
        mod.object=rig
        mod.use_vertex_groups=True
        mod.use_deform_preserve_volume=obj!=neck
    neckline(ob,head,True)
    return ob,head


def make_armature(host,scene,bones):
    import bpy
    from mathutils import Vector
    arm=bpy.data.armatures.new('FirstFlight · FK')
    rig=host.link(scene.collection,'C · 首飞骨架',arm)
    rig['骨骼单位']='米。X 右 Y 前 Z 上。动作以眼点为参考，机位平移见 A。'
    rig['原点说明']='本地演播坐标中的眼点为 (0,0,1.765)。'
    rig['原始姿态']='Alt G、Alt R、Alt S 清空姿态变换，可回到中性绑定姿。'
    layer=scene.view_layers[0]
    layer.objects.active=rig
    rig.select_set(True,view_layer=layer)
    arm.display_type='OCTAHEDRAL'
    arm.show_names=False
    rig.show_in_front=True
    collections={}
    for parent,a,b,R,l,group in bones.values():
        if group not in collections:collections[group]=arm.collections.new(group)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,(parent,a,b,R,l,group) in bones.items():
        eb=arm.edit_bones.new(name)
        eb.head=Vector(a[0]);eb.tail=Vector(b[0])
        eb.align_roll(Vector(R[0,:,2]))
        if parent:eb.parent=arm.edit_bones[parent]
        eb.inherit_scale='NONE'
        eb.use_deform=name!='Root'
        eb.use_connect=False
        eb.head_radius=max(.003,l[0]*.066)
        eb.tail_radius=max(.002,l[0]*.045)
    bpy.ops.object.mode_set(mode='OBJECT')
    palettes=['THEME03','THEME04','THEME01','THEME02','THEME01','THEME02','THEME09','THEME05']
    for name,(parent,a,b,R,l,group) in bones.items():
        pb=rig.pose.bones[name]
        pb.rotation_mode='QUATERNION'
        for col in list(pb.bone.collections):col.unassign(pb.bone)
        collections[group].assign(pb.bone)
        pb.bone.color.palette=palettes[int(group[:2])]
        pb.bone['骨区']=group
        pb.bone['静止长度 m']=float(l[0])
        assert np.max(abs(np.array(pb.bone.matrix_local)[:3,:3]-R[0]))<.0001,name
    return rig


def basis_channels(rig,bones):
    """Bake local FK matrices through Blender's own scale-inheritance rules.
    Each joint is independent of the chosen viewport or the active action."""
    from mathutils import Matrix
    world={}
    channels={}
    for name,(parent,a,b,R,l,group) in bones.items():
        mat=np.zeros((len(a)-1,4,4),'f')
        mat[:,3,3]=1.
        mat[:,:3,:3]=R[1:]
        mat[:,:3,1]*=(l[1:]/l[0])[:,None]
        mat[:,:3,3]=a[1:]
        bp=rig.data.bones[name]
        world[name]=[Matrix(x) for x in mat.tolist()]
        local=bp.matrix_local
        vals=np.empty((len(mat),10),'f')
        if parent:pl=bp.parent.matrix_local
        for t,M in enumerate(world[name]):
            if parent:
                out=bp.convert_local_to_pose(M,local,parent_matrix=world[parent][t],parent_matrix_local=pl,invert=True)
            else:out=bp.convert_local_to_pose(M,local,invert=True)
            loc,rot,scale=out.decompose()
            if t and rot.w*vals[t-1,3]+rot.x*vals[t-1,4]+rot.y*vals[t-1,5]+rot.z*vals[t-1,6]<0:rot.negate()
            vals[t]=(*loc,*rot,*scale)
        assert np.isfinite(vals).all(), name
        # Remove numerical noise from rigid axes. Keep positional channels
        # where a shoulder, finger web or cloth landmark really moves.
        vals[:,:3][:,np.max(abs(vals[:,:3]),axis=0)<1e-5]=0.
        vals[:,7:][:,np.max(abs(vals[:,7:]-1.),axis=0)<1e-5]=1.
        channels[name]=vals
    return channels


def reduce_keys(values,times,tol,locked):
    """Maximum-error piecewise-linear simplification at sampled key times."""
    if len(values)<3:return np.arange(len(values))
    select=locked.copy()
    select[[0,-1]]=True
    indices=np.flatnonzero(select)
    jobs=list(zip(indices,indices[1:]))
    while jobs:
        a,b=jobs.pop()
        if b-a<=1:continue
        s=slice(a+1,b)
        w=(times[s]-times[a])/(times[b]-times[a])
        dev=np.max(abs(values[s]-(values[a]+w[:,None]*(values[b]-values[a]))),axis=1)
        k=np.argmax(dev)
        if dev[k]<=tol:continue
        pivot=a+1+k
        select[pivot]=True
        jobs.extend([(a,pivot),(pivot,b)])
    return np.flatnonzero(select)


def action_builder(rig,label):
    import bpy
    ac=bpy.data.actions.new(label)
    slot=ac.slots.new('OBJECT',rig.name)
    strip=ac.layers.new('姿态').strips.new(type='KEYFRAME')
    bag=strip.channelbag(slot,ensure=True)
    ac.use_fake_user=True
    return ac,slot,bag


def write_curve(bag,name,prop,i,t,v,constant=None):
    fc=bag.fcurves.new('pose.bones["%s"].%s'%(name,prop),index=i)
    pts=fc.keyframe_points
    pts.add(len(t))
    pts.foreach_set('co',np.column_stack([t,v]).astype('f').ravel())
    if constant is not None:pts.foreach_set('interpolation',constant)
    else:pts[0].interpolation='CONSTANT'
    fc.update()
    return fc


def animate(rig,channels,q,bones,scene):
    times=q[1:,3].astype('d')+1.
    cuts=np.flatnonzero(np.diff(q[1:,7]))
    locked=np.zeros(len(times),bool)
    locked[cuts]=True
    locked[cuts+1]=True
    ids=np.searchsorted(times,np.asarray([f for f,label in LIBRARY])+1.)
    assert np.all(times[ids]==np.asarray([f for f,label in LIBRARY])+1.)
    locked[ids]=True
    ends=np.searchsorted(times,BOUNDARY+1)
    assert np.array_equal(times[ends],BOUNDARY+1)
    locked[ends]=True
    # Position and orientation errors compound along the FK chain. Exact
    # support during a weight transfer is more important than a few extra
    # curves. Keep every body channel through those instants, while still
    # simplifying the finger curls and the cape with their normal error bound.
    support=locked.copy()
    support|=(times>=1978)&(times<=2365)
    support|=((times>=2922)&(times<=2984))|((times>=3025)&(times<=3034))|((times>=3225)&(times<=3239))
    for start,end in HOLD:
        support|=(times>=start+1)&(times<=end+1)&(times==np.floor(times))
    reaches={side:locked|((times>=start+1)&(times<=end+1)&(times==np.floor(times)))
             for side,start,end in (('R',2058,2107),('L',2126,2232))}
    primary={'Pelvis','Spine.01','Spine.02','Chest','Neck','Head'}
    primary.update(stem+'.'+side for side in SIDES for stem in
                   ('Clavicle','UpperArm','Forearm','Hand','Thigh','Shin','Foot','Toes'))
    ac,slot,bag=action_builder(rig,'00 · 首飞 · 全程 FK · 4881')
    ac['动作']='原速，固定眼点。可在动作编辑器和姿态模式逐关节修改。'
    ac.asset_mark()
    ac.asset_data.description='整段 4,881 帧。与场景 A 共用原片时钟。'
    poses=[]
    for j,((f,label),k) in enumerate(zip(LIBRARY,ids)):
        name='%02d · %s · F%s'%(j+1,label,('%g'%f))
        action,s,pose=action_builder(rig,name)
        action.asset_mark()
        action.asset_data.description='首飞姿态，原片 F%g，场景 A 工程帧 %g。'%(f,f+1)
        action.asset_data.tags.new('首飞姿态')
        action.asset_data.tags.new('起身' if 2016<=f<=2355 else '起飞准备' if 2963<=f<=3231 else '飞行' if f>1269 else '步态')
        action['原片帧 F']=f
        action['工程帧']=f+1
        action['姿态']=label
        poses.append((action,pose,k))
        scene.timeline_markers.new(label,frame=round(f+1))
    clips=[]
    for j,(d,(a,b)) in enumerate(zip(STAGES,BOUNDARY)):
        label='段 %02d · %s · F%d–%d'%(j+1,d['label'],a,b)
        action,_,clip=action_builder(rig,label)
        action.asset_mark()
        action.asset_data.description='连续动作，原片 F%d 至 %d，已平移至第 1 帧。'%(a,b)
        action.asset_data.tags.new('首飞动作')
        action['航段编号']=j+1
        action['片段起始 F']=int(a)
        action['片段结束 F']=int(b)
        action['镜头']=d['label']
        clips.append((action,clip))
    count=0
    for name,values in channels.items():
        digit=name.split('.')[0] in (*DIGITS,'Meta')
        essential=support if name in primary else reaches[name[-1]] if digit else locked
        for prop,offset,n,threshold in [('location',0,3,.00042),('rotation_quaternion',3,4,.0012),('scale',7,3,.001)]:
            v=values[:,offset:offset+n]
            if prop=='location' and np.max(abs(v))<1e-6:continue
            if prop=='scale' and np.max(abs(v-1.))<1.e-6:continue
            if name=='Root':continue
            # Small parent rotations propagate to the face and wrists.
            # Retain denser samples upstream to avoid neck and eye drift.
            if name in ('Pelvis','Spine.01','Spine.02','Chest','Neck','Head'):
                threshold*=.122
            keep=reduce_keys(v,times,threshold,essential)
            interp=(~np.isin(keep,cuts)).astype('i')
            spans=np.searchsorted(keep,ends)
            spans[:,1]+=1
            for axis in range(n):
                if prop=='scale' and np.max(abs(v[:,axis]-1.))<1.e-6:continue
                write_curve(bag,name,prop,axis,times[keep],v[keep,axis],interp)
                count+=len(keep)
                for action,p,k in poses:
                    write_curve(p,name,prop,axis,[1.],[v[k,axis]])
                for (a,b),(action,clip),(l,r) in zip(BOUNDARY,clips,spans):
                    cut=keep[l:r]
                    write_curve(clip,name,prop,axis,times[cut]-a,v[cut,axis],interp[l:r])
    rig.animation_data_create()
    rig.animation_data.action=ac
    rig.animation_data.action_slot=slot
    log('ACTION',len(bag.fcurves),'channels',count,'keys',len(poses),'pose assets')
    return ac,poses,clips


def previews(scene,ac,poses,clips):
    """Render square CPU thumbnails, store as local custom asset previews.
    Frame all vertices and the longest edge of even a fully extended cape."""
    import bpy
    from mathutils import Vector
    from tempfile import TemporaryDirectory
    renders={3400:[ac]}
    for (f,_),(action,_,_) in zip(LIBRARY,poses):renders.setdefault(f,[]).append(action)
    for (a,b),(action,_) in zip(BOUNDARY,clips):
        midpoint=.5*(a+b)
        choices=[f for f,_ in LIBRARY if a<=f<=b]
        f=min(choices,key=lambda f:abs(f-midpoint)) if choices else int(midpoint)
        renders.setdefault(f,[]).append(action)
    camera=scene.camera
    loc=camera.location.copy()
    scale=camera.data.ortho_scale
    orig=scene.render.filepath
    scene.render.resolution_x=scene.render.resolution_y=128
    scene.cycles.samples=2
    subjects=[o for o in scene.objects if o.type=='MESH']
    basis=np.asarray(camera.rotation_euler.to_matrix())
    with TemporaryDirectory(prefix='icon-',dir=SCOPE) as d:
        path=str(Path(d)/'preview.png')
        scene.render.filepath=path
        for f,assets in sorted(renders.items()):
            scene.frame_set(int(f)+1,subframe=float(f%1))
            dg=bpy.context.evaluated_depsgraph_get()
            points=[]
            for ob in subjects:
                o=ob.evaluated_get(dg)
                coords=np.empty((len(o.data.vertices),3),'f')
                o.data.vertices.foreach_get('co',coords.ravel())
                points.append(coords)
            projected=np.vstack(points)@basis
            mid=.5*(projected.min(axis=0)+projected.max(axis=0))
            camera.location=Vector(basis@(mid+[0.,0.,5.]))
            camera.data.ortho_scale=max(float(np.ptp(projected[:,:2],axis=0).max())*1.12,.85)
            bpy.ops.render.render(write_still=True,scene=scene.name)
            for action in assets:
                with bpy.context.temp_override(id=action):
                    assert bpy.ops.ed.lib_id_load_custom_preview(filepath=path)=={'FINISHED'}
                assert action.preview.image_size[:]==(128,128)
    camera.location=loc
    camera.data.ortho_scale=scale
    scene.render.filepath=orig
    scene.render.resolution_x=scene.render.resolution_y=1280
    scene.cycles.samples=8
    log('PREVIEWS',len(renders),'images',sum(map(len,renders.values())),'actions')


def build(host,data):
    import bpy
    from mathutils import Vector
    bones=skeleton(data)
    scene=bpy.data.scenes.new('C · 角色绑定 | FK')
    scene.frame_start=1;scene.frame_end=4881
    scene.render.fps=24;scene.render.fps_base=1.001
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.cycles.denoising_use_gpu=False
    scene.render.resolution_x=1280;scene.render.resolution_y=1280
    scene.render.resolution_percentage=100
    scene.render.filepath='//角色检查/'
    scene.render.image_settings.file_format='PNG'
    scene.unit_settings.system='METRIC'
    scene.view_layers[0].name='01 绑定 · 高模'
    bpy.context.window.scene=scene
    rig=make_armature(host,scene,bones)
    suit,head=character_mesh(host,scene,rig,data)
    import blender_appearance as finish
    finish.studio(host,scene)
    channels=basis_channels(rig,bones)
    ac,poses,clips=animate(rig,channels,data['q'],bones,scene)
    previews(scene,ac,poses,clips)
    finish.frame_actor(host,scene,bones,data['q'])
    scene.frame_set(55)
    for layer in scene.view_layers:layer.objects.active=rig
    rig.select_set(True)
    bpy.context.view_layer.update()
    log('RIG',scene.name,len(rig.pose.bones),'bones')
    return scene,rig,bones

