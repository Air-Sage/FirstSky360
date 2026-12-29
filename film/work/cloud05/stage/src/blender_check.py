"""Headless QA. Blender -b -t 1 --disable-autoexec --python-exit-code 5 delivery/FirstFlight_Camera.blend -P src/blender_check.py"""
from pathlib import Path
import bpy, math, json, sys, hashlib
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
TEMP=WORK/'blender/edition'
TEMP.mkdir(parents=True,exist_ok=True)
METRICS=json.loads((WORK/'track_speed.json').read_text())
C=bpy.context
assert len(bpy.data.scenes)==3 and not bpy.utils.blend_paths()
assert C.scene.name.startswith('A') and C.view_layer.name.startswith('01')
assert C.window.workspace.name=='01 视点'
ridge=sum(len(m.polygons) for m in bpy.data.meshes if m.name.startswith('冰山'))
assert ridge>500000
assert bpy.data.meshes.get('剖面 · 断口与切面') and bpy.data.meshes.get('剖面 · 谷地真实接触面')
for name in ('02 全程','03 剖面','04 姿态','05 落点','06 起身','07 绑定','08 造型','09 峡谷','10 穿拱'):
    views=[a.spaces.active.region_3d for a in bpy.data.workspaces[name].screens[0].areas if a.type=='VIEW_3D']
    print(name,'viewports',[(tuple(v.view_location),v.view_distance) for v in views],flush=True)
    assert views and all(v.view_perspective==('PERSP' if name=='10 穿拱' else 'ORTHO') for v in views)
    if name in ('04 姿态','05 落点','06 起身'):assert len(views)==2
assert bpy.data.texts.get('04 角色绑定 | 动作资产')
assert bpy.data.texts.get('00 首飞 | 使用说明')
assert bpy.data.texts.get('01 逐段索引 | 工程帧号')
assert bpy.data.texts.get('02 穿山 | 画面与声音')
assert bpy.data.texts.get('03 速度与里程 | %d 段'%len(METRICS['stages']))
report={"file":Path(bpy.data.filepath).name,"ridge_triangles":ridge,"meshes":len(bpy.data.meshes),
        "total_triangles":sum(len(m.polygons) for m in bpy.data.meshes),
        "external_dependencies":bpy.utils.blend_paths(),"scenes":[]}
report['motion_id']=hashlib.sha256(b''.join((ROOT/n).read_bytes() for n in
        ('src/body.hpp','src/v2/hero.hpp','src/v2/climb.hpp','work/path.bin'))).hexdigest()[:16]
report['gorge_id']=hashlib.sha256((WORK/'block3.npz').read_bytes()).hexdigest()
for scene in bpy.data.scenes:
    assert scene['角色动作版本']==report['motion_id']
    if scene!=bpy.data.scenes[2]:
        assert scene['峡谷地形 SHA-256']==report['gorge_id']
        assert scene.view_layers[4].name=='05 雪坑 · 起身'
        prefix=scene.name[0]+' · '
        assert scene.collection.children.get(prefix+'辅助 · 坑口起身')
        assert scene.objects.get(prefix+'起身 · 眼点') and scene.objects.get(prefix+'雪面补光 · 起身')
        assert any(o.name.startswith(prefix+'起身航迹 · ') for o in scene.objects)
labels=[x.name for bank in (bpy.data.workspaces,bpy.data.objects,bpy.data.collections,bpy.data.meshes,
    bpy.data.curves,bpy.data.lights,bpy.data.actions,bpy.data.screens,bpy.data.texts) for x in bank]
labels.extend(x.name for s in bpy.data.scenes for bank in (s.timeline_markers,s.view_layers) for x in bank)
labels.extend(x.as_string() for x in bpy.data.texts)
for ac in bpy.data.actions:
    if ac.asset_data:
        labels.extend(t.name for t in ac.asset_data.tags)
        labels.append(ac.asset_data.description)
assert not any('爬' in s or '坑底缓起' in s or '仰攀' in s for s in labels)
assert '起身工作区' in bpy.data.texts['00 首飞 | 使用说明'].as_string()
report['reviewed_labels']=len(labels)


def curve(o,name,i=0):
    ad=o.animation_data
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    return next(c for c in bag.fcurves if c.data_path==name and c.array_index==i)


def samples(o,name,n):
    out=[]
    for idx in range(n):
        keys=curve(o,name,idx).keyframe_points
        pts=np.empty((len(keys),2),'f')
        keys.foreach_get('co',pts.ravel())
        assert np.array_equal(pts[:,0],np.arange(len(keys))*.5+1)
        out.append(pts[:,1])
    return np.stack(out,1).astype(float)


def camera_test(cam,src):
    d=cam.data
    assert d.type=='PANO' and d.panorama_type=='EQUIRECTANGULAR'
    assert not d.stereo.use_spherical_stereo
    assert abs((d.longitude_max-d.longitude_min)-2*math.pi)<1e-6
    assert abs((d.latitude_max-d.latitude_min)-math.pi)<1e-6
    pos=samples(cam,'location',3)
    err=np.linalg.norm(pos-src[:-1][:,[0,2,1]],axis=1)
    assert err.max()<1.e-6
    quat=samples(cam,'rotation_quaternion',4)
    quat/=np.linalg.norm(quat,axis=1)[:,None]
    # Verify central and top rays independently in the film coordinate system.
    yaw,pitch,roll=src[:-1,4:7].astype(float).T
    sy,cy=np.sin(yaw),np.cos(yaw)
    sp,cp=np.sin(pitch),np.cos(pitch)
    sr,cr=np.sin(roll),np.cos(roll)
    forward=np.stack((sy*cp,cy*cp,sp),axis=1)
    up=np.stack((-cy*sr-sy*sp*cr,sy*sr-cy*sp*cr,cp*cr),axis=1)
    worst=0.
    for axis,ref in [([0,0,-1],forward),([0,1,0],up)]:
        w,v=quat[:,:1],quat[:,1:]
        ray=axis+2*np.cross(v,np.cross(v,axis)+w*axis)
        worst=max(worst,float(np.linalg.norm(ray-ref,axis=1).max()))
    assert worst<2e-6,worst
    return dict(pose_samples=len(pos),max_position_error_m=float(err.max()),
                max_direction_error_deg=math.degrees(2*math.asin(worst*.5)))


def proximity(o,eye,limit=1.e6):
    dx=Vector(eye)-o.matrix_world.translation
    hit,co,normal,idx=o.closest_point_on_mesh(dx,distance=limit)
    return (dx-co).length if hit else limit


def gorge_mesh_check(get):
    # The raw set exports the connected span last. Test every vertex and
    # triangle independently from the build's connected-component search.
    with np.load(WORK/'block3.npz') as src:
        v=src['v'][:,[0,2,1]]
        t,m=src['tri'],src['mat']
    n=len(get('穿越石拱').data.polygons)
    assert n>0 and np.all(m[-n:]==31)
    m[-n:]=33
    summary={}
    for name,kinds in [('峡谷地面',[30]),('山壁与岩塔',[31,32]),('穿越石拱',[33])]:
        ob=get(name)
        mesh=ob.data
        used,indices=np.unique(t[np.isin(m,kinds)].ravel(),return_inverse=True)
        raw=v[used]
        origin=(raw.min(0)+raw.max(0))*.5
        got=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',got.ravel())
        faces=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',faces)
        assert np.array_equal(faces,indices.ravel()) and len(faces)==3*len(mesh.polygons)
        assert np.array_equal(np.asarray(ob.location),origin)
        assert np.array_equal(got,raw-origin),(name,np.max(abs(got-(raw-origin))))
        err=float(np.max(abs(got.astype(float)+origin-raw)))
        assert err<.001
        summary[name]=dict(vertices=len(got),triangles=len(faces)//3,max_roundoff_mm=err*1000.)
    assert sum(o['triangles'] for o in summary.values())==len(t)
    print('  verified canyon surface',len(t),'triangles',flush=True)
    return summary


def canyon_check(q,arch):
    # Independent BVH check in Blender, using the geometry actually in the file.
    frames=np.nonzero(q[:,7]==3)[0]
    native=frames[::2]
    path=q[native][:,[0,2,1]].astype(float)
    delta=np.diff(path,axis=0)
    arch_clock=arch.data['穿越帧 F']
    position=int(np.nonzero(q[:,3]==arch_clock)[0][0])
    center=Vector(q[position,[0,2,1]])
    overhead={}
    for i in frames:
        p=Vector(q[i,[0,2,1]])-arch.matrix_world.translation
        hit,co,normal,idx=arch.ray_cast(p,Vector((0.,0.,1.)))
        if hit:overhead[float(q[i,3])]=(co-p).length
    assert arch_clock in overhead and abs(overhead[arch_clock]-arch.data['眼点上方净高 m'])<.001
    def view(label):
        return next(area.spaces.active.region_3d for area in bpy.data.workspaces[label].screens[0].areas if area.type=='VIEW_3D')
    assert (view('10 穿拱').view_location-center).length<.001
    assert np.max(np.abs(np.asarray(view('09 峡谷').view_location)-(path.min(0)+path.max(0))*.5))<.001
    arc=float(np.linalg.norm(delta,axis=1).sum())
    proj=float(np.linalg.norm(delta[:,:2],axis=1).sum())
    result=dict(blender_range=[int(native[0]//2+1),int(native[-1]//2+1)],arc_m=arc,ground_m=proj,
                arch_crossing=int(position//2+1),arch_source=int(arch_clock),arch_xyz=list(center),
                arch_overhead_m=overhead[arch_clock],arch_overhead_samples=overhead,arch_triangles=len(arch.data.polygons))
    print('  canyon',result,flush=True)
    return result


def contact_check(scene,index,get):
    # Check the real evaluated meshes in world space. A direct barycentric
    # height query on the nonuniform triangular grid avoids signed-distance
    # ambiguity near the many small surface chips.
    def world(o):
        v=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',v.ravel())
        return v+np.asarray(o.matrix_world.translation)
    pts=world(get('冰原与落点'))
    offset,n,m,z0,x0=get('冰原与落点').data['接触区网格']
    grid=pts[offset:].reshape(n,m,3)
    raw=np.memmap(WORK/'set0.vtx',mode='r',dtype='f').reshape(-1,10)
    nx=int(np.flatnonzero(raw[:8192,2]!=raw[0,2])[0])
    expected=raw[:nx*(z0+n)].reshape(-1,nx,10)[z0:z0+n,x0:x0+m,:3][:,:,[0,2,1]]
    grid_error=np.max(abs(grid-expected))
    print('  terrain precision',grid_error,'size',n,m,flush=True)
    assert grid_error<.0003
    u,t,h=grid[0,:,0],grid[:,0,1],grid[:,:,2]
    def ground(v):
        i=np.searchsorted(u,v[:,0])-1
        j=np.searchsorted(t,v[:,1])-1
        a=(v[:,0]-u[i])/(u[i+1]-u[i])
        b=(v[:,1]-t[j])/(t[j+1]-t[j])
        return np.where(a+b<1,(1-a-b)*h[j,i]+a*h[j,i+1]+b*h[j+1,i],
                        (a+b-1)*h[j+1,i+1]+(1-a)*h[j+1,i]+(1-b)*h[j,i+1])
    native=np.fromfile(WORK/'path.bin','<f4').reshape(-1,24)
    coords=native[[4032,4710]][:,[0,2,1]]
    base,lip=map(float,ground(coords))
    # The floor of the groove and the point where the slide ends differ.
    # Compute both from the actual collision grid, independently of the
    # section's annotations. Evaluate the two clocks in film coordinates.
    k=np.searchsorted(u,0.)
    centre=h[:,k-1]+(-u[k-1])/(u[k]-u[k-1])*(h[:,k]-h[:,k-1])
    trough=float(np.min(centre[(t>native[3953,2])&(t<=coords[0,1])]))
    edge=int(np.flatnonzero((t>coords[0,1])&(centre>=lip-.025))[0])
    reach=float(t[edge]-coords[0,1])
    assert .1<reach<.65 and .2<lip-base<lip-trough
    assert np.max(np.abs(np.diff(native[4032:4215,2])))<.025
    breath=native[4032:4117][:,[0,2]].astype(float)
    walk=native[4032:4215][:,[0,2]].astype(float)
    sway=float(np.linalg.norm(breath-breath[0],axis=1).max())
    drift=float(np.linalg.norm(walk-walk[0],axis=1).max())
    assert sway<.16 and drift<.33,(sway,drift)
    section=get('起身 · 冰坑中剖面').data
    assert abs(section['滑停点雪面高程 m']-base)<.00025
    assert abs(section['站立点雪面高程 m']-lip)<.00025
    assert abs(section['实测高差 m']-(lip-base))<.00025
    assert abs(section['槽底雪面高程 m']-trough)<.00025
    assert abs(section['槽底至站立处高差 m']-(lip-trough))<.00025
    assert abs(section['滑停至沿口水平距离 m']-reach)<.00025
    readme=bpy.data.texts['00 首飞 | 使用说明'].as_string()
    assert all(('%.2f 米'%m) in readme for m in (lip-base,lip-trough,reach))
    points=[1976.5,1977.,1980.,1982.,1985.,1988.,1994.,2007.,2016.,2031.,2046.,
            2047.,2058.,2060.,2071.,2082.,2083.,2084.,2086.,2092.,2100.,2107.,
            2110.,2169.,2217.,2232.,2245.,2252.,2276.,2305.,2313.,2329.,2355.,
            2370.,3036.,3040.,3226.]
    depths={label:[] for label in ('身体与头部','披风')}
    hands={}
    for f in points:
        t0=f+1+3*index*np.clip(f-1929.,0.,118.)
        scene.frame_set(int(t0),subframe=t0%1)
        dg=C.evaluated_depsgraph_get()
        for label in depths:
            actor=get(label).evaluated_get(dg)
            assert actor.modifiers.get('雪面接触') and actor.modifiers['雪面接触'].show_viewport
            v=world(actor)
            clearance=v[:,2]-ground(v)
            depths[label].append(float(np.min(clearance)))
            if label=='身体与头部' and 2016<=f<=2252:
                assert len(v)==5841
                body=hands[int(f)]={}
                for side,start,end in [('L',3383,4005),('R',4565,5187)]:
                    skin=v[start:end]
                    gap=float(np.min(clearance[start:end]))
                    body[side]=dict(clearance_mm=gap*1000,above_lip_mm=float(skin[:,2].max()-lip)*1000)
                    if f>=(2107 if side=='R' else 2232):
                        assert -.004<gap<.016,(f,side,gap)
    for label,measure in depths.items():
        print('  world vertices',label,'minimum',min(measure),'m',flush=True)
        assert min(measure)>-.004,(label,measure)
    # The hand is still below the far snow plane on the preceding frame.
    # Inspect the post-projection proxy so contact cannot be faked by the
    # overlaid fingertip path or by a favourable view angle.
    assert hands[2083]['R']['above_lip_mm']<0.<hands[2084]['R']['above_lip_mm']
    for f in (2016,2047,2058):
        assert all(hands[f][side]['clearance_mm']<8. for side in ('L','R')),(f,hands[f])
    assert hands[2107]['R']['clearance_mm']<5.
    print('  resting at rim',reach,'m','breath drift',sway,'m','right palm',hands[2107]['R'],flush=True)
    return dict(base_elevation_m=base,lip_elevation_m=lip,depth_m=lip-trough,
                stop_rise_m=lip-base,stop_to_edge_m=reach,breath_horizontal_m=sway,
                reach_horizontal_m=drift,hands=hands,source_frames=points,
                min_vertex_clearance_m=depths,terrain_error=float(grid_error),terrain_points=int(n*m))


def guide_check(scene,index,get,native):
    # Check both the saved cue data and what is actually visible at the tip
    # of the animated stroke. In particular, F2016 is inside B's slow shot.
    cues=[o for o in C.visible_objects if '原片帧 F' in o]
    expected={2016:'Eye',2047:'Chest',2060:'Middle3.R',2084:'Middle3.R',
              2107:'Palm.R',2169:'Eye',2232:'Palm.L',2245:'Hip',2305:'Knee.L',2355:'Eye'}
    assert sorted(int(o['原片帧 F']) for o in cues)==list(expected)
    times={};centres={}
    for o in cues:
        frame=int(o['原片帧 F'])
        pos=native[np.searchsorted(native[:,3],frame),[0,2,1]]
        assert abs(o['机位高程 m']-pos[2])<.0001
        assert o['参考关节']==expected[frame]
        a=frame+1
        b=a+3*min(frame-1929,118)
        assert o['A 工程帧']==a and o['B 工程帧']==b
        times[frame]=b if index else a
        assert any(m.frame==times[frame] and m.name.startswith('◆ ') for m in scene.timeline_markers)
        xyz=np.array([p.co[:3] for p in o.data.splines[0].points]).mean(0)
        centres[frame]=xyz
        assert abs(o['标记高程 m']-xyz[2])<.0001
        if expected[frame]=='Eye':assert np.max(abs(xyz-pos))<.00025
    trace=get('探沿 · 右手中指')
    assert trace['参考关节']=='Middle3.R' and trace.hide_render
    assert trace.data.bevel_factor_mapping_end=='RESOLUTION'
    pad=np.asarray([p.co[:3] for p in trace.data.splines[0].points])
    assert pad.shape==(50,3) and np.isfinite(pad).all()
    assert np.max(np.abs(pad[[2,26]]-[centres[2060],centres[2084]]))<.0003
    path=curve(trace.data,'bevel_factor_end')
    timeline=np.arange(2059,2109)+354*index
    assert np.max(abs(np.array([path.evaluate(float(t)) for t in timeline])-np.linspace(0.,1.,50)))<1.e-6
    for frame in (2016,2047,2060,2084,2107,2169):
        scene.frame_set(times[frame])
        # The just-switched view layer can still expose the previous Base
        # visibility cache until its dependency graph has been evaluated.
        C.view_layer.update()
        ev=trace.evaluated_get(C.evaluated_depsgraph_get())
        wanted=2058<=frame<2169
        assert (not ev.hide_viewport)==wanted,(frame,ev.hide_viewport)
        assert (trace in C.visible_objects)==wanted,(frame,trace.hide_viewport,trace.visible_get())
        if 2058<=frame<=2107:
            mesh=ev.to_mesh()
            try:
                points=np.empty((len(mesh.vertices),3),'f')
                mesh.vertices.foreach_get('co',points.ravel())
                assert len(points)>0
                assert np.linalg.norm(points[-4:].mean(0)-pad[frame-2058])<.002
            finally:ev.to_mesh_clear()
    return dict(cues=times,reach_samples=len(pad),
        tip_arc_m=float(np.linalg.norm(np.diff(pad,axis=0),axis=1).sum()),
        tip_rise_m=float(pad[26,2]-pad[0,2]))


def proxy_check(actor,count):
    """Check every displayed frame, including B's quarter-speed inbetweens.
    Reconstruct short runs of the saved blend shapes instead of updating the
    entire landscape thousands of times. The inspection mesh has no modifiers.
    """
    mesh=actor.data
    keys=mesh.shape_keys
    assert not actor.modifiers and len(mesh.vertices)==5841
    basis=np.empty((len(keys.key_blocks),len(mesh.vertices),3),'f')
    weights=np.ones((count,len(basis)),'f')
    for j,key in enumerate(keys.key_blocks):
        key.data.foreach_get('co',basis[j].ravel())
        if j:
            fc=curve(keys,key.path_from_id('value'))
            weights[:,j]=[fc.evaluate(f) for f in range(1,count+1)]
            assert key.slider_min<=weights[:,j].min()<=weights[:,j].max()<=key.slider_max
    basis[1:]-=basis[0]
    tri=np.empty((len(mesh.polygons),3),'i')
    mesh.loops.foreach_get('vertex_index',tri.ravel())
    palms=[tri[(tri.min(1)>=a)&(tri.max(1)<b)].T for a,b in ((3383,4005),(4565,5187))]
    spans=[]
    least_volume=np.full(2,np.inf)
    for i in range(0,count,24):
        p=(weights[i:i+24]@basis.reshape(len(basis),-1)).reshape(-1,len(mesh.vertices),3)
        assert np.isfinite(p).all()
        # The two triangles in each neck quad must point away from its axis.
        rings=p[:,5187:5313].reshape(-1,9,14,3)
        across=np.roll(rings,-1,axis=2)-rings
        rise=np.diff(rings,axis=1)
        arm=rings-rings.mean(2,keepdims=True)
        front=np.cross(across[:,:-1],rise)
        back=np.cross(across[:,1:],np.roll(rise,-1,axis=2))
        assert np.min((front*arm[:,:-1]).sum(3))>0.,('collar flip',i+1)
        assert np.min((back*np.roll(arm[:,1:],-1,axis=2)).sum(3))>0.,('jaw flip',i+1)
        skull=p[:,5313:5761].reshape(-1,14,32,3)
        spans.extend(np.linalg.norm((skull[:,-1]-skull[:,0]).mean(1),axis=1))
        for side,(a,b,c) in enumerate(palms):
            mid=p[:,a].mean(1,keepdims=True)
            vol=((p[:,a]-mid)*np.cross(p[:,b]-mid,p[:,c]-mid)).sum((1,2))/6.
            least_volume[side]=min(least_volume[side],float(vol.min()))
    drift=float(np.ptp(spans)*1000)
    assert drift<.65 and least_volume.min()>0.,(drift,least_volume)
    print('  proxy',count,'frames','skull span change',drift,'mm',flush=True)
    return dict(display_frames=count,checked_neck_faces=count*8*14*2,
                skull_height_range_mm=drift,min_hand_signed_volume_ml=(least_volume*1.e6).tolist())


def assess(index,s):
    print('CHECK',s.name,flush=True)
    C.window.scene=s
    C.window.view_layer=s.view_layers[0]
    assert [l.use for l in s.view_layers]==[True,False,False,False,False,False]
    assert s.frame_start==1 and s.frame_end==4881+354*index
    r=s.render
    assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(7680,3840,100)
    assert r.fps==24 and abs(r.fps_base-1.001)<1.e-6 and not r.use_multiview
    native=np.fromfile(WORK/'path.bin',dtype='<f4').reshape(-1,24)
    if index:
        source=np.interp(np.arange(2*s.frame_end)*.5,[0,1929,2401,5235],[0,1929,2047,4881])
        q=np.column_stack([np.interp(source,native[:,3],v) for v in native.T]).astype('f')
        assert np.all(np.diff(q[:,3])>0)
        assert np.array_equal(q[:2*1929],native[:2*1929])
        assert np.array_equal(q[2*1929:2*2401:4],native[2*1929:2*2047])
        assert np.array_equal(q[2*2401:],native[2*2047:])
        assert np.sum(np.diff(q[::2,3])==.25)==472
    else:
        q=native
    assert np.array_equal(q[(s.frame_current-1)*2,[0,2,1]],np.asarray(s.camera.location))
    info={'name':s.name,'frames':s.frame_end,'markers':len(s.timeline_markers),
          'seconds':s.frame_end*1001/24000,'default_frame':s.frame_current}
    info.update(camera_test(s.camera,q))
    src=q[::2]
    prefix=s.name[0]+' · '
    get=lambda label:s.objects[prefix+label]
    objs=[o for o in s.objects if '地景编号' in o]
    assert all(o.data.users>=2 for o in objs)
    assert all(o.hide_render for o in s.objects if o.name not in s.view_layers[0].objects)
    assert all(o.type!='CURVE' for o in s.view_layers[0].objects)
    assert all(o.name not in s.view_layers[2].objects for o in objs)
    assert len([o for o in s.view_layers[2].objects if '剖面航迹' in o.name])==4
    assert not any('起始帧' in o for o in s.view_layers[2].objects)
    assert get('冰原 · 远侧山脊') and get('雪砾 · 抓地与滑行')
    routes=[o for o in s.objects if '起始帧' in o]
    assert len(routes)==len(METRICS["stages"]) and sum(o['结束帧']-o['起始帧']+1 for o in routes)==s.frame_end
    info['stages']=len(routes)
    for stage,o in zip(METRICS["stages"],sorted(routes,key=lambda obj:obj["起始帧"])):
        a,b=np.searchsorted(src[:,3],[stage['f'],stage['e']])
        assert o['起始帧']==a+1 and o['结束帧']==b
        assert abs(o['峰值速度 m/s']-stage['peak'])<=.00051
        assert abs(o['平均速度 m/s']-stage['mean'])<=.00051
        assert abs(o['段长 m']-stage['length'])<=.00051
    for key,name in [('speed','动画估算速度 m/s'),('distance','累计距离 m')]:
        values=np.asarray(METRICS[key])
        expected=np.interp(src[:,3],np.arange(len(values)),values)
        fc=curve(s.camera,'["'+name+'"]')
        error=np.max(abs([fc.evaluate(i+1) for i in range(len(src))]-expected))
        info['max_'+key+'_absolute_error']=float(error)
        # Curves store 32-bit floats, including orbital speeds above 130 km/s.
        assert np.array_equal(np.asarray([fc.evaluate(i+1) for i in range(len(src))]),expected.astype('f')),error
    if index:
        assert src[2033,3]==1955. and src[2119,3]==1976.5 and src[2277,3]==2016.
        info['slow_range']={'blender':[1930,2401],'source':[1929,2046],'factor':.25}
        source_key=curve(s.camera,'["参考片帧 F"]')
        assert np.array_equal(np.array([source_key.evaluate(i*.5+1) for i in range(len(q)-1)]),q[:-1,3])
    for frame,target in [(1952.15,[-21.,371.,2316.]),(1957.75,[-15.95082,349.,2360.]),(1976.5,[-.264,280.65,2496.7])]:
        position=np.array([np.interp(frame,q[:,3],v) for v in q[:,:3].T])
        error=np.linalg.norm(position-target)
        limit=.001 if frame==1976.5 else .015
        info.setdefault('impact_position_error_m',{})[str(frame)]=float(error)
        assert error<limit,(frame,position,target,error)
    for label,clock in [('入口冰封',1952.08),('出口冰封',1957.40)]:
        o=get(label)
        assert abs(o['撞击起点 · 轨迹帧']-clock)<.0002
        f=np.interp(clock,q[:,3],np.arange(len(q))*.5+1)
        assert abs(o['撞击起点 · Blender 帧']-f)<.0002
        assert abs(curve(o.data.shape_keys,'eval_time').keyframe_points[0].co[0]-f)<.0002
    # Evaluate both visibility channels at each transition and on both sides.
    cuts=np.flatnonzero(np.diff(src[:,7])!=0)+2
    info['scene_switches']=cuts.tolist()
    for o in objs:
        wanted=src[:,7]!=o['地景编号']
        for field in ('hide_viewport','hide_render'):
            c=curve(o,field)
            got=np.fromiter((c.evaluate(i+1)>.5 for i in range(len(src))),bool)
            assert np.array_equal(got,wanted),o.name
    for n in np.r_[1,cuts-1,cuts,s.frame_end,1929,1930,1953,1956,2017,2034,2045,2120,2278,2401,2402]:
        n=int(n)
        s.frame_set(n)
        set_id=src[n-1,7]
        assert {o['地景编号'] for o in C.visible_objects if '地景编号' in o}=={set_id}
        cam=s.camera.evaluated_get(C.evaluated_depsgraph_get())
        assert np.array_equal(cam.location,src[n-1,[0,2,1]]),(n,tuple(cam.location))
        assert cam['视频帧 F']==n-1
        if index:
            assert cam['参考片帧 F']==q[2*n-2,3]
        assert abs(cam['轨迹时钟 F']-src[n-1,3])<1.e-4
    for cut in cuts:
        for ch in range(3):
            assert curve(s.camera,'location',ch).evaluate(cut-.025)==q[2*cut-3,[0,2,1][ch]]
    for sign,side in [(-1,'左'),(1,'右')]:
        c=curve(get('舱门 · '+side),'location',0)
        f=np.arange(0,930,.5)
        u=np.clip((f-4)/132,0,1)
        err=np.max(np.abs(np.asarray([c.evaluate(x+1) for x in f])-sign*(3.46*(3-2*u)*u*u+.003)))
        assert err<2.e-7
        info['max_door_error_m']=float(err)
    # Independent static mesh clearance using Blender's own per-mesh BVH.
    info['min_static_clearance_m']={}
    for i in range(6):
        ids=np.flatnonzero(q[:,7]==i)
        s.frame_set(int(ids[0]//2)+1)
        low=1.e8
        if i==3:
            info['canyon']=canyon_check(q,get('穿越石拱').evaluated_get(C.evaluated_depsgraph_get()))
            info['canyon']['surface']=gorge_mesh_check(get)
        for o in [o for o in objs if o['地景编号']==i]:
            evaluated=o.evaluated_get(C.evaluated_depsgraph_get())
            for j in ids:
                dist=proximity(evaluated,q[j,[0,2,1]],low+1.)
                if dist<low:low,jj,obj=dist,j,o.name
        print('  Ground',i,'minimum',round(low,4),'at',1+jj/2,obj,flush=True)
        info['min_static_clearance_m'][i]=[low,1+jj/2,obj]
        assert low>.023
    # Evaluate the actual deformed plug at every half-frame in the impact.
    portal=np.flatnonzero((q[:,3]>=1951.5)&(q[:,3]<=1961.5))
    nearest=1e6
    walls=1e6
    for j in portal:
        s.frame_set(1+int(j)//2,subframe=(int(j)%2)*.5)
        deps=C.evaluated_depsgraph_get()
        eye=q[j,[0,2,1]]
        for k in ('入口冰封','出口冰封'):
            o=get(k)
            if o.evaluated_get(deps).hide_render:continue
            dist=proximity(o.evaluated_get(deps),eye)
            if dist<nearest:nearest,at=dist,1+j/2
        if 2316<=q[j,2]<=2360:
            for o in objs:
                if '冰山' in o.name:
                    walls=min(walls,proximity(o.evaluated_get(deps),eye))
    print('  plugs',nearest,at,'bore',walls,flush=True)
    info['min_animated_ice_clearance_m']=[nearest,at]
    info['min_tunnel_wall_clearance_m']=walls
    # impact.cut_bore allows 3.23 m to the innermost crystal tip.
    assert nearest>.023 and walls>3.20
    # Confirm actual guide and section dependencies under the two review layers.
    for l in s.view_layers[1:3]:
        C.window.view_layer=l
        s.frame_set(2034 if index else 1956)
        visible=C.visible_objects
        assert get('身体与头部') in visible
        assert get('披风') in visible
        assert any(o.type=='CURVE' for o in visible)
        dg=C.evaluated_depsgraph_get()
        pos=get('身体与头部').evaluated_get(dg).matrix_world.translation
        eye=s.camera.evaluated_get(dg).matrix_world.translation
        print('  guide',l.name,tuple(pos),tuple(eye),flush=True)
        assert (pos-eye).length<.001
    C.window.view_layer=s.view_layers[5]
    assert get('里程 · 河谷高程') in C.visible_objects
    assert not any('地景编号' in o for o in C.visible_objects)
    markers=[o for o in C.visible_objects if o.get('移动标记')]
    assert len(markers)==2
    pts=src[src[:,7]==3][:,[0,2,1]].astype(float)
    start=int(np.flatnonzero(src[:,7]==3)[0])+1
    km=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1))]
    mid=.5*(pts.max(0)+pts.min(0))
    for obj in markers:
        xy=[curve(obj,'location',j) for j in (0,1)]
        got=np.array([[ch.evaluate(start+i) for ch in xy] for i in range(len(pts))])
        expected=(pts[:,:2]-[400.,0.] if '平面' in obj.name else
                  np.column_stack((mid[0]+1110.-pts[:,2],mid[1]-.5*km[-1]+km)))
        assert np.max(abs(got-expected))<.0005
    info['canyon']['chart_samples']=len(pts)
    C.window.view_layer=s.view_layers[4]
    s.frame_set(2169+1+index*354)
    assert get('起身 · 冰坑中剖面') in C.visible_objects
    assert get('身体与头部') in C.visible_objects and get('披风') in C.visible_objects
    info['climb_guides']=guide_check(s,index,get,q)
    info['ground_contact']=contact_check(s,index,get)
    info['jump_cues']=[]
    for j,(apex,pad) in enumerate(((1296,1321),(1349,1378),(1424,1462))):
        height=float(q[apex*2,1]-q[apex*2,15])
        assert any(m.frame==apex+1 and '%.0f m'%height in m.name for m in s.timeline_markers)
        assert any(m.frame==pad+1 and '落点' in m.name for m in s.timeline_markers)
        info['jump_cues'].append(dict(apex_F=apex,contact_F=pad,rise_m=height))
    C.window.view_layer=s.view_layers[3]
    s.frame_set(56)
    assert not any(o.type=='CURVE' or '地景编号' in o for o in C.visible_objects)
    for key,minv in [('身体与头部',4000),('披风',1300)]:
        actor=get(key)
        o=get('姿态 · '+key)
        assert actor.data==o.data and actor.data.users==2
        assert len(o.data.vertices)>=minv and actor['采样姿态']>=1100
        assert o in C.visible_objects and actor not in C.visible_objects
        assert len(actor.data.shape_keys.key_blocks)>50
        assert actor.hide_render and o.hide_render
        info[key]={"pose_samples":actor['采样姿态'],"vertices":len(o.data.vertices),
                   "rms_mm":actor["采样点重建均方根误差 mm"]}
        if key=='身体与头部':info['articulation']=proxy_check(o,s.frame_end)
        positions=[]
        for f in [56,1560,1956 if not index else 2034,2017+index*261,
                  2048+index*354,2061+index*354,2085+index*354,2108+index*354,3320+index*354]:
            s.frame_set(f)
            ev=o.evaluated_get(C.evaluated_depsgraph_get())
            p=np.empty((len(ev.data.vertices),3),'f')
            ev.data.vertices.foreach_get('co',p.ravel())
            assert np.isfinite(p).all() and np.max(abs(p))<4.
            positions.append(p)
        delta=np.ptp(np.stack(positions),axis=0)
        assert delta.max()>.2
    return info


def assess_rig(s):
    """Reopen and evaluate the saved armature, pose assets and editable skin.
    Source comparisons use the instrumented C++ pose generator at key instants,
    not the Blender channels or a copy of the same armature matrices."""
    print('CHECK',s.name,flush=True)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(ROOT/'src'))
    from blender_capture import Capture, DIGITS, SIDES
    from blender_rig import LIBRARY, ANCHOR, head_calibration, HOLD
    from mathutils import Quaternion
    C.window.scene=s
    C.window.view_layer=s.view_layers[0]
    assert s.name.startswith('C') and s.frame_start==1 and s.frame_end==4881
    assert s.render.fps==24 and abs(s.render.fps_base-1.001)<1.e-6
    rig=s.objects['C · 首飞骨架']
    suit=s.objects['C · 服装高模']
    head=s.objects['C · 头部']
    neck=s.objects['C · 颈部']
    from blender_appearance import ASSETS, MAPS, UV_NAME, TILED, settings, web_ranges
    from mathutils import Matrix
    packed={}
    for filename in MAPS:
        image=bpy.data.images['C · '+filename]
        assert image.packed_file and image.packed_file.data==(ASSETS/filename).read_bytes(),filename
        packed[filename]=image.packed_file.size
    assert len(packed)==7
    assert neck.vertex_groups.get('Chest') and neck.vertex_groups.get('Neck') and neck.vertex_groups.get('Head')
    assert len(neck.data.vertices)>1500 and len(head.data.vertices)>10000
    assert len([o for o in s.objects if o.type=='CAMERA'])==4
    assert len([o for o in s.objects if o.type=='LIGHT'])==4
    with np.load(ASSETS/'head.npz') as face:
        atlas=face['v'][:,[0,2,1]]
        assert len(head.data.vertices)==len(atlas)
        assert len(head.data.polygons)==len(face['tri'])
        expected=face['uv'][face['tri'].ravel()]
        expected[:,1]=1.-expected[:,1]
        actual=np.empty_like(expected)
        head.data.uv_layers[UV_NAME].data.foreach_get('uv',actual.ravel())
        assert np.array_equal(expected,actual)
    specs=settings()
    keys=[m['web_key'] for m in suit.data.materials]
    assert set(keys)=={k for a,b,n,k,g in web_ranges()}
    assert {m['web_key'] for m in head.data.materials}=={'face','skin','hair','hairTip'}
    for ob in (head,suit):
        for mat in ob.data.materials:
            key=mat['web_key']
            col,metal,rough,image,u,v,d=specs[key]
            assert mat['source_color']=='#%06x'%col and abs(mat.metallic-metal)+abs(mat.roughness-rough)<1.e-5
            if image:
                assert np.allclose(mat['repeats'][:],[u,v])
                assert mat.node_tree.nodes.active.image.packed_file
            if d:assert abs(mat['bump_m']-d)<1e-8
    assert suit.data.uv_layers[UV_NAME] and suit.data.uv_layers[TILED]
    assert rig.type=='ARMATURE' and len(rig.data.bones)==98
    assert len(rig.data.collections)==8
    for ob in (suit,head,neck):
        assert ob.parent==rig and ob.data.shape_keys is None
        assert any(m.type=='ARMATURE' and m.object==rig and m.use_vertex_groups for m in ob.modifiers)
        assert all(g.name in rig.pose.bones for g in ob.vertex_groups)
    for side in SIDES:
        for digit in DIGITS:
            parent='Meta.'+digit+'.'+side
            assert parent in suit.vertex_groups
            for k in range(1,4):
                child='%s.%02d.%s'%(digit,k,side)
                assert rig.pose.bones[child].parent.name==parent
                assert child in suit.vertex_groups
                parent=child
    mesh=suit.data
    n=len(mesh.vertices)
    assert n==122293 and len(mesh.polygons)==238728 and mesh.uv_layers.get('SourceUV')
    ids=np.empty(n,'i')
    mesh.attributes['source_id'].data.foreach_get('value',ids)
    assert np.array_equal(ids,np.arange(n))
    mesh.attributes['material_id'].data.foreach_get('value',ids)
    assert set(ids)=={50,51,52,53,55,57,58,59}
    weight_error=max(abs(1.-sum(g.weight for g in v.groups)) for ob in (suit,head,neck) for v in ob.data.vertices)
    assert weight_error<.000002,weight_error
    a=rig.animation_data
    main=a.action
    poses=sorted([o for o in bpy.data.actions if o.get('原片帧 F')!=None],key=lambda o:o['原片帧 F'])
    clips=sorted([o for o in bpy.data.actions if o.get('航段编号')!=None],key=lambda o:o['航段编号'])
    assert [o['原片帧 F'] for o in poses]==[f for f,_ in LIBRARY]
    assert all(o.asset_data and '起身' in [t.name for t in o.asset_data.tags]
               for o in poses if 2016<=o['原片帧 F']<=2355)
    assert len(clips)==len(METRICS['stages'])
    assert main.frame_range[:]==(1.,4881.)
    # The critical contacts and rapid load transfers must be real keys in
    # every primary FK channel, including wrist rotation and forearm scale.
    # An interpolation through these instants can move a planted palm.
    support=np.unique(np.concatenate([np.arange(lo+1,hi+2) for lo,hi in HOLD]))
    primary={'Pelvis','Spine.01','Spine.02','Chest','Neck','Head'}
    primary.update(stem+'.'+side for side in SIDES for stem in
                   ('Clavicle','UpperArm','Forearm','Hand','Thigh','Shin','Foot','Toes'))
    seen=set()
    digits={'%s.%02d.%s'%(name,i,side) for side in SIDES for name in DIGITS for i in range(1,4)}
    digits.update('Meta.%s.%s'%(name,side) for side in SIDES for name in DIGITS)
    reaches_by_side={'R':np.arange(2059,2109),'L':np.arange(2127,2234)}
    reach_frames=np.r_[reaches_by_side['R'],reaches_by_side['L']]
    channels=main.layers[0].strips[0].channelbag(main.slots[0]).fcurves
    for channel in channels:
        bone=channel.data_path.split('"')[1]
        if bone not in primary|digits:continue
        keys_xy=np.empty((len(channel.keyframe_points),2),'f')
        channel.keyframe_points.foreach_get('co',keys_xy.ravel())
        assert np.isfinite(keys_xy).all() and np.all(np.diff(keys_xy[:,0])>0)
        locked=support if bone in primary else reaches_by_side[bone[-1]]
        assert np.all(np.isin(locked,keys_xy[:,0])),(bone,channel.data_path)
        seen.add(bone)
    assert primary|digits==seen,(primary|digits)-seen
    assert np.all(np.isin(np.arange(2976,3227),support))
    assert np.all(np.isin(np.arange(2017,2367),support))
    print('  explicit FK keys',len(primary),'bones',len(support),'source frames',flush=True)
    assets=[main,*poses,*clips]
    for ac in assets:
        assert ac.asset_data and ac.use_fake_user,ac.name
        p=ac.preview
        assert p and p.image_size[:]==(128,128) and p.is_image_custom,ac.name
        if ac in poses:assert ac.frame_range[:]==(1.,1.),(ac.name,ac.frame_range[:])
    q=np.fromfile(WORK/'path.bin','<f4').reshape(-1,24)
    rows=q[[int(2*f) for f,_ in LIBRARY]]
    reaches=q[2*(reach_frames-1)]
    settled=q[2016*2:2058*2+1:2]
    with Capture(TEMP) as sampler:
        joints,_=sampler.sample(rows)
        reach_joints,_=sampler.sample(reaches)
        rest=np.zeros(24,'f')
        rest[1]=1.765
        rest[13]=np.pi*.5
        v,tri=sampler.mesh(rest)
        assert np.array_equal(v[:,8],ids)
        expected=v[:,[0,2,1]]+ANCHOR
        got=np.empty((n,3),'f')
        mesh.vertices.foreach_get('co',got.ravel())
        assert np.max(abs(expected-got))<2.e-6
        loops=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',loops)
        # Reflection from Y-up to Z-up reverses all faces except the two
        # material islands whose original winding opposes authored normals.
        # Test each face against its source, including vertex order within
        # those islands. Sorting or accepting both windings would hide errors.
        expected_faces=tri[:,[0,2,1]]
        min_id,max_id=tri.min(axis=1),tri.max(axis=1)
        left=(min_id>=57802)&(max_id<73292)
        bevel=(min_id>=30987)&(max_id<36330)
        assert left.any() and bevel.any() and not np.any(left&bevel)
        corrected=left|bevel
        expected_faces[corrected]=tri[corrected]
        assert np.array_equal(loops.reshape(-1,3),expected_faces)
        print('  winding checked',len(tri),'faces, left hand',int(left.sum()),'bevel',int(bevel.sum()),flush=True)
        # Match the Web topology segmentation and the exact per-material
        # texture repeat counts on the original full-density mesh.
        uv=v[:,6:8].copy()
        tiled=np.empty_like(uv)
        mat_idx=np.empty(len(tri),'i')
        mesh.polygons.foreach_get('material_index',mat_idx)
        least=tri.min(axis=1)
        for start,end,_,key,_ in web_ranges():
            assert np.all(mat_idx[(least>=start)&(least<end)]==keys.index(key))
            vi=np.arange(end-start)
            if key=='jersey':
                uv[start:end,0]=(vi%121)/120.
                uv[start:end,1]=np.clip((vi//121)/82.,0.,1.)**1.29
            if key=='cape':
                uv[start:end,0]=(vi%153)/152.
                uv[start:end,1]=(vi//153)/128.
            tiled[start:end]=uv[start:end]*np.array(specs[key][4:6])
        uv[:,1]=1.-uv[:,1]
        tiled[:,1]=1.-tiled[:,1]
        actual=np.empty((len(loops),2),'f')
        uv_errors={}
        for name,expected in [('SourceUV',v[:,6:8]),(UV_NAME,uv),(TILED,tiled)]:
            mesh.uv_layers[name].data.foreach_get('uv',actual.ravel())
            error=float(np.max(abs(actual-expected[loops])))
            assert error<.000005,(name,error)
            uv_errors[name]=error
        print('  per-corner UV errors',uv_errors,flush=True)
    pairs=[]
    for side in SIDES:
        for bone,top,base in [('UpperArm','Shoulder','Elbow'),('Forearm','Elbow','Wrist'),('Hand','Wrist','Palm'),
                ('Thigh','Thigh','Knee'),('Shin','Knee','Ankle'),('Foot','Ankle','Ball'),('Toes','Ball','Toe')]+[
                ('%s.%02d'%(finger,k+1),finger+str(k),finger+str(k+1)) for finger in DIGITS for k in range(3)]:
            pairs.append((bone+'.'+side,top+'.'+side,base+'.'+side))
    def evaluate(ac,frame):
        if a.action!=ac:
            a.action=ac
            a.action_slot=ac.slots[0]
        s.frame_set(int(frame),subframe=float(frame%1))
        ev=rig.evaluated_get(C.evaluated_depsgraph_get())
        return np.asarray([(tuple(b.head),tuple(b.tail)) for b in ev.pose.bones])
    indices=[rig.pose.bones.find(n) for n,_,_ in pairs]
    # Match the right-hand guide in A/B against both the independent
    # source sample and the distal phalanx evaluated on the saved C rig.
    movement=np.asarray([evaluate(main,float(f)) for f in reach_frames])
    tip_error=0.
    for side,clock in reaches_by_side.items():
        subset=np.searchsorted(reach_frames,clock)
        for name in DIGITS:
            index=rig.pose.bones.find(name+'.03.'+side)
            assert index>=0
            measured=movement[subset,index,1]
            tip=reach_joints[name+'3.'+side][subset][:,[0,2,1]].astype(float)
            error=float(np.linalg.norm(measured-ANCHOR-tip,axis=1).max())
            assert error<.00003,(side,name,error)
            tip_error=max(tip_error,error)
    right=np.searchsorted(reach_frames,reaches_by_side['R'])
    ref=reach_joints['Middle3.R'][right][:,[0,2,1]].astype(float)+reaches[right][:,[0,2,1]]
    for prefix in ('A · ','B · '):
        guide=bpy.data.objects[prefix+'探沿 · 右手中指']
        got_curve=np.array([p.co[:3] for p in guide.data.splines[0].points])
        assert np.max(abs(got_curve-ref))<.00025
        for o in bpy.data.objects:
            if not o.name.startswith(prefix) or '原片帧 F' not in o:continue
            key=o['参考关节']
            if key=='Eye':continue
            i=int(np.flatnonzero(rows[:,3]==o['原片帧 F'])[0])
            mark=(rows[i,:3].astype(float)+joints[key][i])[[0,2,1]]
            centre=np.array([p.co[:3] for p in o.data.splines[0].points]).mean(0)
            assert np.max(abs(mark-centre))<.00025,(o.name,mark,centre)
    print('  reach',len(reach_frames),'frames',len(digits),'finger bones',tip_error*1000,'mm tip residual',flush=True)
    # In the shot covered by blowing snow the actor breathes against the
    # bank. A planted wrist or toe must stay still in world space even as
    # the tracked eye and shoulders continue to move.
    anchors=[(rig.pose.bones.find(bone+'.'+side),at) for side in SIDES
             for bone,at in (('Hand',0),('Toes',1))]
    assert all(j>=0 for j,_ in anchors)
    pose=np.asarray([evaluate(main,float(row[3]+1)) for row in settled])
    support_pts=np.stack([pose[:,j,at] for j,at in anchors],axis=1)
    support_pts+=settled[:,[0,2,1]][:,None,:]
    planted=float(np.linalg.norm(support_pts-support_pts[:1],axis=2).max())
    assert planted<.005,('slide after stop',planted)
    print('  hold',len(settled),'frames, max wrist or toe motion',planted*1000,'mm',flush=True)
    # Inspect the final skinned surface, not just its FK endpoints. A broken
    # hand web can tear an edge when two digits rotate in different planes.
    edge=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edge.ravel())
    lo,hi=edge.min(axis=1),edge.max(axis=1)
    edge=edge[((lo>=57802)&(hi<73292))|((lo>=85689)&(hi<101179))]
    rest_length=np.linalg.norm(got[edge[:,0]]-got[edge[:,1]],axis=1)
    assert np.min(rest_length)>0
    peak_hand_ratio=(0.,None)
    source_error=pose_error=clip_error=portrait_error=framing=0.
    origin,along,rake,rest_span,gain,bound=head_calibration()
    for i,(ac,(f,_)) in enumerate(zip(poses,LIBRARY)):
        actual=evaluate(main,f+1)
        reference=np.array([[joints[t][i],joints[b][i]] for _,t,b in pairs])[...,[0,2,1]]+ANCHOR
        e=np.linalg.norm(actual[indices]-reference,axis=-1)
        source_error=max(source_error,float(np.max(e)))
        assert np.max(e)<.00003,(ac.name,pairs[np.unravel_index(e.argmax(),e.shape)[0]],e.max())
        yaw,pitch,roll=rows[i,4:7]
        basis=(Matrix.Rotation(-float(yaw),3,'Z')@Matrix.Rotation(float(pitch),3,'X')@
               Matrix.Rotation(-float(roll),3,'Y'))
        socket=joints['Neck'][i]+along*joints['Up'][i]+rake*joints['Front'][i]
        direction=np.asarray(basis)@origin-socket[[0,2,1]]
        norm=float(np.linalg.norm(direction))
        offset=direction*np.clip((norm-rest_span)*gain,0.,bound)/max(norm,.000001)
        desired=atlas@np.asarray(basis).T+ANCHOR-offset
        posed=np.empty_like(atlas,order='C')
        ev=head.evaluated_get(C.evaluated_depsgraph_get())
        ev.data.vertices.foreach_get('co',posed.ravel())
        portrait_error=max(portrait_error,float(np.linalg.norm(desired-posed,axis=1).max()))
        assert portrait_error<.000035,(ac.name,portrait_error)
        # Verify that the independent studio camera retains the entire
        # articulated silhouette, including the hem at high speed.
        cam=s.camera
        dg=C.evaluated_depsgraph_get()
        ev=suit.evaluated_get(dg)
        body=np.empty((len(ev.data.vertices),3),'f')
        ev.data.vertices.foreach_get('co',body.ravel())
        ratio=float(np.max(np.linalg.norm(body[edge[:,0]]-body[edge[:,1]],axis=1)/rest_length))
        if ratio>peak_hand_ratio[0]:peak_hand_ratio=(ratio,f)
        assert ratio<4.,('hand web stretch',f,ratio)
        frame=(np.vstack((body,posed))-np.asarray(cam.location))@np.asarray(cam.rotation_euler.to_matrix())[:,:2]
        framing=max(framing,float(np.max(abs(frame)))/cam.data.ortho_scale)
        assert framing<.499,(ac.name,framing)
        frozen=evaluate(ac,1)
        pose_error=max(pose_error,float(np.max(abs(frozen-actual))))
    assert pose_error<.00002,pose_error
    print('  maximum hand edge extension',peak_hand_ratio,flush=True)
    for clip,d in zip(clips,METRICS['stages']):
        start,end=clip['片段起始 F'],clip['片段结束 F']
        assert start==d['f'] and end==d['e']-1
        assert clip.frame_range[:]==(1.,float(end-start+1)),(clip.name,clip.frame_range[:])
        for frame in (start,(start+end)//2,end):
            full=evaluate(main,frame+1)
            section=evaluate(clip,frame-start+1)
            clip_error=max(clip_error,float(np.max(abs(section-full))))
    assert clip_error<.00002,clip_error
    # Rotate just one distal finger to prove live deformation and isolation.
    evaluate(main,55)
    a.action=None
    C.view_layer.update()
    def deformed():
        ev=suit.evaluated_get(C.evaluated_depsgraph_get())
        coords=np.empty((n,3),'f')
        ev.data.vertices.foreach_get('co',coords.ravel())
        assert np.isfinite(coords).all()
        return coords
    initial=deformed()
    joint=rig.pose.bones['Index.02.R']
    joint.rotation_quaternion=joint.rotation_quaternion@Quaternion((1,0,0),.6)
    C.view_layer.update()
    delta=np.linalg.norm(deformed()-initial,axis=1)
    assert delta[85689:101179].max()>.008 and delta[:85689].max()<.00001,(delta.max(),delta[:85689].max())
    print('  live deformation (m)',delta.max(),'motion assets',len(assets),'source error',source_error,flush=True)
    return dict(name=s.name,frames=s.frame_end,bones=len(rig.pose.bones),digit_chains=10,hand_bones=40,
                reach_frames=len(reach_frames),reach_finger_bones=len(digits),max_reach_tip_error_mm=tip_error*1000,
                planted_frames=len(settled),max_resting_wrist_toe_travel_mm=planted*1000,
                support_frames=len(support),support_bones=len(primary),max_hand_edge_ratio=peak_hand_ratio,
                packed_images=packed,web_materials=keys,uv_errors=uv_errors,portrait_vertices=len(atlas),portrait_error_mm=portrait_error*1000,
                min_frame_margin_fraction=.5-framing,
                portrait_faces=len(head.data.polygons),neck_vertices=len(neck.data.vertices),
                vertices=n,faces=len(mesh.polygons),vertex_groups=len(suit.vertex_groups),max_weight_error=weight_error,
                pose_assets=len(poses),clip_assets=len(clips),thumbnails=len(assets),channels=len(main.layers[0].strips[0].channelbag(main.slots[0]).fcurves),
                max_source_joint_error_mm=source_error*1000,pose_error_mm=pose_error*1000,
                clip_error_mm=clip_error*1000,test_finger_motion_mm=float(delta.max())*1000)


for i,s in enumerate(bpy.data.scenes[:2]):
    report['scenes'].append(assess(i,s))
report['rig']=assess_rig(bpy.data.scenes[2])
report['passed']=True
(TEMP/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('All checks passed',flush=True)

