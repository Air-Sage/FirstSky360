"""Regression for the native-frame slide, hold and one-handed reach.

The snow obscures the actual impact. Test the feasibility of the proposed
blocking separately from the few timing cues visible in the source.
Run from film/ after 'python3 src/motion.py'. No images or audio needed.
"""
from pathlib import Path
import hashlib, os,sys,json,subprocess as sp
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT);sys.path.insert(0,str(ROOT/'src'))
import blender_capture as cap
from v2.basin import bed
out=ROOT/'work/revision/rim';out.mkdir(parents=True,exist_ok=True)
def run():
    q=np.fromfile('work/path.bin','<f4').reshape(4881*2,24)
    a,b=1976.,2284
    rows=q[int(a*2):int(b*2)+1]
    t=rows[:,3]
    assert np.isfinite(rows).all() and np.allclose(np.diff(t),.5)
    xyz=rows[:,:3].astype('d')-[0,280,2528]
    def at(f):return int(round(2*(f-a)))
    def span(l,h):return slice(at(l),at(h)+1)
    def dist(pts,l,h):return float(np.linalg.norm(pts[span(l,h)]-pts[at(l)],axis=1).max())
    def horizontal(pts,l,h):return dist(pts[:,[0,2]],l,h)
    # Directly measure skinned hands and feet against the same triangular
    # snow cache as the renderer. The hands are located after the sleeve.
    meta=cap.MAIN
    probe=r"""
        auto groundTest=[&](U from,U to){
            float lo=1e3f,hi=-1e3f;int close=0;
            for(U i=from;i<to;i++){
                P pt=a.v[i].p;
                float dist=pt.y-a.snow(rotY(pt,q.head-q.yaw));
                lo=min(lo,dist);hi=max(hi,pt.y+(q.y-280.f));
                close+=dist<.002f;
            }
            sampled.push_back({lo*1e3f,hi*1e3f,float(close)});
        };
        for(U i=0;i<2;i++){
            U arm=45405+27887*i,leg=39041+3182*i;
            groundTest(arm+12397,arm+27887);
            groundTest(leg+57*37,leg+3182);
        }
    """
    names=['hand.L','boot.L','hand.R','boot.R']
    try:
        cap.MAIN=meta.replace('if(fwrite(sampled.data()',probe+'if(fwrite(sampled.data()')
        with cap.Capture(out) as c:
            block=np.frombuffer(c._call(rows),'<f4').reshape(len(t),len(cap.NAMES)+len(names),3)
    finally:cap.MAIN=meta
    assert np.isfinite(block).all()
    v={k:block[:,i]+xyz for i,k in enumerate(cap.NAMES)}
    skin={k:block[:,len(cap.NAMES)+i] for i,k in enumerate(names)}
    p=xyz[at(2016)]
    ref=np.array([0.,0.,-.164])
    stop_z=xyz[span(1976.5,2016),2]
    assert np.min(np.diff(stop_z))>=-1e-4
    assert -.68<p[2]<-.46 and -.43<p[1]<-.28
    reach=horizontal(xyz,2016,2058)
    assert reach<.02 and horizontal(v['Hip'],2016,2058)<.04
    assert horizontal(v['Hip'],2016,2084)<.19
    assert horizontal(xyz,2016,2107)<.155
    assert dist(v['Wrist.R'],2016,2058)<.001
    assert dist(v['Wrist.L'],2016,2107)<.001
    assert dist(v['Wrist.R'],2107,2259)<.0025
    for side in ('R','L'):
        assert dist(v['Toe.'+side],2016,2107)<.001
        assert dist(v['Ankle.'+side],2016,2107)<.001
        d=np.diff(v['Knee.'+side][span(2016,2058)],axis=0)
        assert np.linalg.norm(d,axis=1).max()<.006
    assert np.min(np.diff(v['Wrist.R'][span(2058,2085),1]))>-.003
    # A single support transfer. The right foot brakes with the slide,
    # rolls forward on the toe, then releases for good. The left knee draws
    # up once. During the hand-off at least one sole must remain on the bank.
    stance=span(2016,2232)
    boots=np.stack([skin['boot.'+side][stance,0] for side in ('R','L')])<2.0
    assert np.all(boots.any(axis=0)), 'unsupported before the second hand lands'
    half=at(2232.5)
    palms=[float(skin['hand.'+k][half,0]) for k in ('R','L')]
    assert all(-2.1 < v < 2. for v in palms), 'both palms must bear weight at foot release'
    support={}
    for side,contact in zip(('R','L'),boots):
        transitions=t[stance][1:][contact[1:]!=contact[:-1]].tolist()
        assert bool(contact[0]) and len(transitions)==(1 if side=='R' else 2), (side,transitions)
        assert dist(v['Toe.'+side],2016,2120)<.001
        shank=np.linalg.norm((v['Knee.'+side]-v['Ankle.'+side])[span(2016,2218)],axis=1)
        assert shank.min()>.447 and shank.max()<.486, (side,shank.min(),shank.max())
        peak=np.linalg.norm(np.diff(v['Knee.'+side][span(2107,2220)],axis=0),axis=1).max()*2
        assert peak<.051, (side,peak)
        support[side]={'changes':transitions,'calf_mm':[float(shank.min()*1000),float(shank.max()*1000)],
            'peak_knee_step_mm':float(peak*1000)}
    roll=dist(v['Toe.R'],2016,2158)
    assert roll<.006 and dist(v['Toe.L'],2169,2230)<.002
    assert 2160<support['R']['changes'][0]<2180
    # The installed heel and the initial support must remain still until
    # the release of the leading knee, well after the grip closes.
    assert 2115<support['L']['changes'][0]<2135
    # The unweighted hand must travel around the corner, not flip through
    # it. Bound each finger's sampled step and the rotation of the palm.
    time=span(2126,2225)
    normals=block[time,cap.NAMES.index('PalmNormal.L')][::2]
    change=np.degrees(np.arccos(np.clip((normals[1:]*normals[:-1]).sum(axis=1),-1.,1.)))
    assert change.max()<6.,change.max()
    jumps={k:float(1000*np.linalg.norm(np.diff(v[k+'3.L'][time][::2],axis=0),axis=1).max()) for k in cap.DIGITS}
    assert max(jumps.values())<48.,jumps

    # The palm turns with the inclined bank. Test the skinned digit
    # centres, not just the wrist targets. Driving a flattened hand into
    # a rising surface can stretch the fingers even with correct IK.
    glide={}
    for side,end in [('R',2058),('L',2126)]:
        w=span(1976.5,end)
        # A stretched proximal phalanx can hide behind normal wrist length.
        # Measure all three phalanges of each finger relative to the open
        # hand just before impact. Include the intermediate impact pose.
        vertices=np.stack([[v[f"{digit}{k}.{side}"] for k in range(4)] for digit in cap.DIGITS])
        bones=np.linalg.norm(np.diff(vertices,axis=1),axis=-1)
        strike=span(1976.5,1985)
        lengths=bones[:,:,strike]/bones[:,:,at(1976):at(1976)+1]
        assert lengths.max()<1.11 and lengths.min()>.84,(side,lengths.min(),lengths.max())
        totals=bones.sum(axis=1)
        ratios=totals[:,strike]/totals[:,at(1976):at(1976)+1]
        assert ratios.max()<1.06 and ratios.min()>.92,(side,ratios.min(),ratios.max())
        wrist=v['Wrist.'+side]
        finger=v['Middle3.'+side]
        reach_cm=np.linalg.norm((finger-wrist)[w],axis=1)*100.
        assert 16.4<reach_cm.min() and reach_cm.max()<18.35,(side,reach_cm.min(),reach_cm.max())
        surface=skin['hand.'+side][w,0]
        assert surface.max()<2. and surface.min()>-1.1,(side,surface.min(),surface.max())
        travel=span(1976.5,2284)
        u=(wrist-v['Elbow.'+side])[travel]
        u=u/np.linalg.norm(u,axis=1,keepdims=True)
        heading=block[travel,cap.NAMES.index('PalmForward.'+side)]
        angle=np.degrees(np.arccos(np.clip((heading*u).sum(1),-1.,1.)))
        assert angle.max()<84.,(side,angle.max(),t[travel][angle.argmax()])
        release=span(2259,2284)
        back=block[release,cap.NAMES.index('PalmNormal.'+side)]
        per_frame=2.*np.degrees(np.arccos(np.clip((back[1:]*back[:-1]).sum(1),-1.,1.)))
        assert per_frame.max()<14.,(side,per_frame.max())
        glide[side]=dict(snow_support=[1976.5,end],forearm_check=[1976.5,2284],
            impact_phalanx_extent=[float(lengths.min()),float(lengths.max())],
            impact_digit_extent=[float(ratios.min()),float(ratios.max())],
            middle_cm=[float(reach_cm.min()),float(reach_cm.max())],
            peak_wrist_angle_deg=float(angle.max()),release_peak_deg_per_frame=float(per_frame.max()),
            support_mm=[float(surface.min()),float(surface.max())])
    first=int(t[np.flatnonzero((t%1==0)&(t>=2016)&(skin['hand.R'][:,1]>0))[0]])
    assert first==2084,first
    intervals=[('boot.L',2016,2107),('boot.R',2016,2107),('hand.L',2016,2107),
        ('hand.R',2016,2058),('hand.R',2107,2259),('hand.L',2233,2265)]
    contacts=[]
    for k,l,h in intervals:
        assert a<=l<=h<=b and t[at(h)]==h
        gap=skin[k][span(l,h),0]
        assert gap.max()<2.0 and gap.min()>-2.1,(k,l,h,gap.min(),gap.max())
        contacts.append(dict(part=k,frames=[l,h],min_mm=float(gap.min()),max_mm=float(gap.max())))
    r=dict(first_frame=a,last_frame=b,half_frame_samples=len(t),source_clock='24000/1001',
        shot_cues={'cut_to_snow':2047,'first_fingers':first,'hand_loaded':2107},
        stop_estimate={'frame':2016,'distance_to_flat_rim_m':float(ref[2]-p[2]),
             'eye_below_rim_m':float(-p[1]),'ground_below_rim_m':float(280.-bed(p[2]+2528))},
        horizon_drift_eye_m_2016_2058=reach,
        horizon_drift_hip_m_2016_2058=horizontal(v['Hip'],2016,2058),
        max_foot_drift_mm=max(dist(v['Ankle.'+s],2016,2107)*1e3 for s in ('R','L')),
        hand_drift_mm=dist(v['Wrist.L'],2016,2107)*1e3,
        right_wrist_hold_mm=dist(v['Wrist.R'],2107,2259)*1e3,
        right_hand_height_mm={str(f):float(skin['hand.R'][at(f),1]) for f in (2083,2084,2085)},
        left_palm_max_deg_per_frame=float(change.max()),left_fingers_max_step_mm=jumps,
        contacts=contacts,hand_off_2232_5_mm=dict(zip(("R","L"),palms)),foot_transfer=support,right_toe_roll_mm=roll*1000,palms=glide,
        key=hashlib.sha256(b''.join(Path(p).read_bytes() for p in ['src/body.hpp','src/v2/hero.hpp','src/v2/climb.hpp','work/path.bin'])).hexdigest()[:16])
    (out/'contact.json').write_text(json.dumps(r,indent=2)+'\n')
    print('PASS',r['key'],r['stop_estimate'],r['right_hand_height_mm'])
if __name__=='__main__':run()

