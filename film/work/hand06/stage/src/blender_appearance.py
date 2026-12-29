"""Self-contained Blender materials and portrait matching the local Web actor.
Uses the same vertex ranges, texture scales, face projection and skin anchors.
The packed blend needs no shader scripts or references to build directories.
"""
from pathlib import Path
import ast, json, re
import numpy as np
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets/wardrobe'
UV_NAME='WebUV'
TILED='WeaveUV'
LABELS=dict(jersey='鳞纹织物',leg='腿部鳞纹',sleeve='袖口与织带',boot='靴面',
            crest='压铸胸徽',cape='披风',metal='腰扣',trim='腰带',collar='领口',
            bevel='胸徽鎏边',hand='双手',face='脸部',skin='皮肤',cervical='颈部皮肤',hair='发型',hairTip='发束')
MAPS=('scale.jpg','scale_depth.png','pile.jpg','pile_depth.png','shield.jpg','shield_depth.png','face_skin.jpg')


def web_ranges():
    """Extract the declarative range table without importing the web encoder."""
    module=ast.parse((ROOT/'src/v2/perform.py').read_text())
    for n in module.body:
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='ranges':
            values=ast.literal_eval(n.value)
            assert values[0][0]==0 and values[-1][1]==122293
            assert all(a[1]==b[0] for a,b in zip(values,values[1:]))
            return values
    raise ValueError('Missing source vertex ranges')


def settings():
    # Keep data-only parameters synchronized after skin palette edits.
    text=(ROOT/'src/spatial/performer.js').read_text()
    specs={}
    for m in re.finditer(r"^\s*cloth\('(\w+)','(\w+)',([.0-9]+),([.0-9]+),([.0-9]+),0x(\w+)(?:,([.0-9]+),([.0-9]+))?",text,re.M):
        key,name,x,y,bump,col,metal,rough=m.groups()
        specs[key]=(int(col,16),float(metal or .27),float(rough or .407),name,float(x),float(y),float(bump))
    for m in re.finditer(r"^\s*mat\('(\w+)',0x(\w+),([.0-9]+),([.0-9]+)",text,re.M):
        key,col,metal,rough=m.groups()
        specs[key]=(int(col,16),float(metal),float(rough),'face_skin' if key=='face' else '',1.,1.,0.)
    assert specs.keys()>=LABELS.keys(),set(LABELS)-set(specs)
    return specs


def rgb(hexcode):
    c=np.array([(hexcode>>16)&255,(hexcode>>8)&255,hexcode&255])/255.
    return tuple(np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))+(1.,)


def packed():
    images={}
    for path in MAPS:
        img=bpy.data.images.load(str(ASSETS/path),check_existing=False)
        img.colorspace_settings.name='Non-Color' if '_depth' in path else 'sRGB'
        img.name='C · '+path
        img.pack()
        img.filepath_raw='//内嵌/'+path
        assert img.packed_file and img.packed_file.size>1000
        images[Path(path).stem]=img
    return images


def node(nt,kind,title,loc):
    n=nt.nodes.new('ShaderNode'+kind)
    n.label=title
    n.location=loc
    n.width=170
    return n


def cuff(nt,source):
    """Continuous embossed cuff from the same angular profile as performer.js.
    The scalar bracer coordinate is stored per vertex. Rings stay in place
    when a wrist is bent, even after changing individual FK channels."""
    connect=nt.links.new
    a=node(nt,'Attribute','腕带参数',(-1640,-470))
    a.attribute_name='bracer'
    q=a.outputs['Fac']
    def drive(sock,v):
        if isinstance(v,(float,int)):sock.default_value=v
        else:connect(v,sock)
    def calc(op,t,a,b,x,y):
        m=node(nt,'Math',t,(x,y));m.operation=op
        drive(m.inputs[0],a)
        if b is not None:drive(m.inputs[1],b)
        return m.outputs[0]
    def gate(t,v,a,b,x,y):
        m=node(nt,'MapRange',t,(x,y))
        m.interpolation_type='SMOOTHSTEP'
        connect(v,m.inputs['Value'])
        m.inputs['From Min'].default_value=a;m.inputs['From Max'].default_value=b
        return m.outputs[0]
    phase=calc('ADD','错半格',q,.5,-1420,-400)
    repeat=calc('FRACT','纹槽间隔',phase,None,-1220,-400)
    groove=calc('SUBTRACT','中线',repeat,.5,-1020,-400)
    groove=calc('ABSOLUTE','到中线距离',groove,None,-820,-400)
    groove=gate('圆弧截面',groove,.174,.018,-620,-400)
    fade=calc('MULTIPLY','两侧收口',gate('靠腕口',q,-.7,-.19,-1050,-695),
              gate('靠前臂',q,3.71,3.23,-1050,-925),-825,-720)
    ribs=calc('MULTIPLY','环形压纹',groove,fade,-410,-458)
    edge=calc('SUBTRACT','袖口外沿',q,3.62,-1000,-1145)
    edge=gate('外沿半径',calc('ABSOLUTE','外沿中线',edge,None,-805,-1145),.15,.01,-606,-1145)
    band=calc('ADD','腕带厚度',ribs,calc('MULTIPLY','轮廓',edge,.71,-410,-1000),-192,-489)
    shade=node(nt,'MixRGB','腕带高光',(26,-458))
    shade.blend_type='MIX'
    connect(band,shade.inputs[0])
    shade.inputs[1].default_value=(.009,.022,.033,1.)
    shade.inputs[2].default_value=(.040,.069,.097,1.)
    mask=gate('止口位置',q,4.,3.7,30,-788)
    out=node(nt,'MixRGB','缝合纹带',(251,154))
    connect(mask,out.inputs[0]);connect(source,out.inputs[1]);connect(shade.outputs[0],out.inputs[2])
    return out.outputs[0],band


def materials(specs):
    tex=packed()
    mats={}
    # A representative base in flat solid view. F12 and Material Preview
    # use the source-matched color multiplier and packed texture instead.
    flat={'jersey':0x234562,'leg':0x1b4058,'sleeve':0x244565,'boot':0x681b1b,
          'crest':0xb83825,'cape':0x861a20,'face':0xb28168}
    for key,label in LABELS.items():
        col,metal,rough,name,u,v,bump=specs[key]
        m=bpy.data.materials.new('C · '+label)
        m['web_key']=key
        m['source_color']='#%06x'%col
        m.diffuse_color=rgb(flat.get(key,col))
        m.roughness=rough
        m.metallic=metal
        m.use_nodes=True
        nt=m.node_tree;nt.nodes.clear();wire=nt.links.new
        offset=762 if key=='sleeve' else 0
        p=node(nt,'BsdfPrincipled',label,(90+offset,224))
        p.width=238
        p.inputs['Base Color'].default_value=rgb(col)
        p.inputs['Metallic'].default_value=metal
        p.inputs['Roughness'].default_value=rough
        if key in ['hand','skin','face','cervical']:
            p.inputs['Specular IOR Level'].default_value=.20
            p.inputs['Subsurface Weight'].default_value=.026
            p.inputs['Subsurface Scale'].default_value=.003
        elif key in ('hair','hairTip'):
            p.inputs['Anisotropic'].default_value=.29
            p.inputs['Specular IOR Level'].default_value=.29
        elif key in ('cape','jersey','leg','sleeve'):
            p.inputs['Sheen Weight'].default_value=.115 if key=='cape' else .043
        end=node(nt,'OutputMaterial','表面',(395+offset,224))
        wire(p.outputs['BSDF'],end.inputs['Surface'])
        mats[key]=m
        if key=='cervical':
            toning=node(nt,'Attribute','下颌与锁骨遮蔽',(-541,228))
            toning.attribute_name='tendon'
            tint=node(nt,'MixRGB','肤色与腔隙阴影',(-280,225))
            tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
            wire(toning.outputs['Color'],tint.inputs[1]);tint.inputs[2].default_value=rgb(col)
            wire(tint.outputs[0],p.inputs['Base Color'])
        if not name:continue
        uv=node(nt,'UVMap','UV 坐标',(-790,184))
        uv.uv_map=UV_NAME if key=='face' else TILED
        base=node(nt,'TexImage',name,(-569,248))
        base.image=tex[name]
        base.extension='EXTEND' if key in ['face','crest'] else 'REPEAT'
        wire(uv.outputs[0],base.inputs[0])
        m['repeats']=[u,v]
        mix=node(nt,'MixRGB','表面着色',(-288,233))
        mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
        wire(base.outputs['Color'],mix.inputs[1]);mix.inputs[2].default_value=rgb(col)
        color=mix.outputs[0]
        if bump>0:
            m['bump_m']=bump
            ht=node(nt,'TexImage','织物高度',(-561,-87))
            ht.image=tex[name+'_depth']
            ht.extension=base.extension
            wire(uv.outputs[0],ht.inputs[0])
            n=node(nt,'Bump','压纹与织物',(-282,-42))
            n.inputs['Distance'].default_value=bump
            n.inputs['Strength'].default_value=.64
            wire(ht.outputs[0],n.inputs['Height'])
            normal=n.outputs[0]
            if key=='sleeve':
                color,band=cuff(nt,color)
                raised=node(nt,'Bump','腕带轮廓',(500,-203))
                raised.inputs['Distance'].default_value=.00069
                wire(band,raised.inputs['Height'])
                wire(normal,raised.inputs['Normal'])
                normal=raised.outputs['Normal']
            wire(normal,p.inputs['Normal'])
        wire(color,p.inputs['Base Color'])
        nt.nodes.active=base
    return mats


def uv_layer(me,faces,uv,name):
    texcoord=me.uv_layers.new(name=name)
    values=np.ascontiguousarray(uv[faces.reshape(-1)],dtype='f')
    texcoord.data.foreach_set('uv',values.ravel())
    texcoord.active_render=True
    me.uv_layers.active=texcoord


def suit(me,v,tri,specs,mats):
    starts=[];keys=[]
    uv=v[:,6:8].copy()
    tex=np.empty_like(uv)
    for start,end,_,key,_ in web_ranges():
        starts.append(start);keys.append(key)
        used=np.arange(end-start)
        section=slice(start,end)
        if key=='jersey':
            uv[section,0]=(used%121)/120.
            uv[section,1]=np.clip((used//121)/82.,0.,1.)**1.29
        if key=='cape':
            uv[section,0]=(used%153)/152.
            uv[section,1]=(used//153)/128.
        tex[section]=uv[section]*np.array(specs[key][4:6])
    uv[:,1]=1.-uv[:,1]
    tex[:,1]=1.-tex[:,1]
    faces=tri[:,[0,2,1]]
    uv_layer(me,faces,uv,UV_NAME)
    uv_layer(me,faces,tex,TILED)
    attr=me.attributes.new('bracer','FLOAT','POINT')
    a=v[:,6]*np.pi*2
    co,si=np.cos(a),np.sin(a)
    k=(v[:,7]*1000.-48.4-17.5*co+19.8*si-6.52*si*co)/(15.6+4.71*co-3.25*si)
    attr.data.foreach_set('value',np.ascontiguousarray(k,'f'))
    me.materials.clear()
    slots=list(dict.fromkeys(keys))
    for key in slots:me.materials.append(mats[key])
    ids=np.searchsorted(starts,tri.min(axis=1),side='right')-1
    assert min(ids)>=0
    lookup=np.array([slots.index(k) for k in keys],'i')
    me.polygons.foreach_set('material_index',lookup[ids])
    for key in slots:
        tags=sorted({int(v[i,8]) for i,t in zip(starts,keys) if t==key})
        mats[key]['material_id']=int(tags[0])
        mats[key]['source_tags']=tags


def portrait(host,scene,mats,anchor,neck_a,end):
    """The face origin is the centre of the corneas. The swapped Y/Z axes
    change handedness, restoring outward winding on the source face atlas."""
    with np.load(ASSETS/'head.npz') as data:
        xyz=data['v'][:,[0,2,1]].astype('d')+anchor
        tri=data['tri'].astype('i')
        uv=data['uv']
        parts=json.loads(str(data['groups']))
    assert len(tri)*3==sum(v for k,v in parts)
    uv[:,1]=1.-uv[:,1]
    me=host.geometry('C · 头部',xyz,tri,18,True)
    me.materials.clear()
    for key,count in parts:me.materials.append(mats[key])
    idx=np.repeat(np.arange(len(parts),dtype='i'),[n//3 for key,n in parts])
    me.polygons.foreach_set('material_index',idx)
    uv_layer(me,tri,uv,UV_NAME)
    head=host.link(scene.collection,'C · 头部',me)
    head['原点']='两眼角膜中点。在局部演播空间高 1.765 米。'
    head['来源']='随附影片的人脸投影与重建头模。头发和耳廓为补建几何。'
    head.vertex_groups.new(name='Head').add(list(range(len(xyz))),1.,'REPLACE')
    # The upper ring starts inside the mandibular volume. Neck length
    # follows the armature, while the cranium remains a separate rigid mesh.
    direction=(end-neck_a)/np.linalg.norm(end-neck_a)
    side=np.array((1.,0.,0.))
    axis=-np.cross(side,direction);axis/=np.linalg.norm(axis)
    side=np.cross(axis,direction);side/=np.linalg.norm(side)
    # The upper thorax tapers rapidly. Start below it, then use an inset
    # knitted binding so that the open lower edge can never lift clear of
    # the shirt as the head tips back. The lower anchors belong to Chest.
    rings,radial=41,64
    t=np.linspace(0.,1.,rings)
    s=np.clip((t-.375)/.625,0.,1.)
    eased=lambda x:np.clip(x,0.,1.)**2*(3.-2.*np.clip(x,0.,1.))
    theta=np.arange(radial)[None,:]*(np.pi*2/radial)+np.pi
    up=np.array([0.,0.,1.])
    front=np.array([0.,1.,0.])
    under=neck_a-up*.119-front*.017
    lower=t[:,None]/.375
    centers=under*(1.-np.minimum(1.,lower))+neck_a*np.minimum(1.,lower)
    centers+=(end+.022*direction-neck_a)*s[:,None]
    aa=eased((t-.17)/.54)[:,None]
    az=front+(axis-front)*aa
    az/=np.maximum(1e-8,np.linalg.norm(az,axis=1,keepdims=True))
    # Transition from a relaxed lower sternocleidomastoid to the jaw.
    r=np.interp(t,[0.,.21,.36,.47,.525,.55,.575,.60,.625,.675,.88,1.],
                 [.073,.084,.081,.0745,.071,.069,.067,.065,.064,.061,.055,.052])[:,None]
    # Each sternocleidomastoid runs from the sternum to the mastoid behind
    # the ear. Match the tendon sweep and laryngeal prominence of the Web
    # sleeve, tapering into the jaw to avoid a ridge through the lower face.
    phase=np.clip((t-.345)/.655,0.,1.)[:,None]
    front_cos=np.cos(theta)
    tendon=np.exp(-((front_cos-(.88-.79*phase))/.24)**2)
    taper=eased((t-.257)/.21)[:,None]*(1.-eased((t-.795)/.21))[:,None]
    r=r+taper*(.0053*tendon+.0021*np.cos(2.*theta+.58*phase)
                       +.0012*np.cos(6.*theta-1.7*phase))
    throat=.0046*np.exp(-((phase-.57)/.149)**2)*np.maximum(0.,front_cos)**9
    depth=.967*r+throat+.0034*(1.-phase)
    points=centers[:,None,:]+(r*np.sin(theta))[...,None]*side+(depth*front_cos)[...,None]*az[:,None,:]
    # The front neck opening drops slightly at the sternum.
    points[:,:,2]-=.017*np.maximum(0.,np.cos(theta))**3*np.exp(-((t[:,None]-.42)/.235)**2)
    i,j=np.indices((rings-1,radial))
    left=(i*radial+j).ravel()
    right=(i*radial+(j+1)%radial).ravel()
    faces=np.vstack([np.column_stack([left,right,right+radial]),np.column_stack([left,right+radial,left+radial])])
    pt=points.reshape(-1,3)
    a,b,c=pt[faces[0]]
    if np.dot(np.cross(b-a,c-a),a-centers[0])<0:faces=faces[:,::-1].copy()
    geo=host.geometry('C · 颈部',pt,faces,18,True)
    geo.materials.clear()
    for key in ('cervical','jersey','collar'):geo.materials.append(mats[key])
    tint=geo.color_attributes.new(name='tendon',type='FLOAT_COLOR',domain='POINT')
    occl=(.96-.195*t[:,None]**2-.097*(1-t[:,None])**4)*(1.-.087*np.cos(theta)**2)
    rgba=np.stack((occl,.986*occl,.976*occl,np.ones_like(occl)),axis=2).astype('f')
    tint.data.foreach_set('color',rgba.ravel())
    mat=np.tile(np.where(i.ravel()<16,1,np.where(i.ravel()<17,2,0)),2)
    geo.polygons.foreach_set('material_index',mat.astype('i'))
    UV=np.column_stack([np.tile(np.arange(radial)/radial,rings),np.repeat(t,radial)])
    tile=UV*np.array((11.,5.))
    uv_layer(geo,faces,tile,TILED)
    neck=host.link(scene.collection,'C · 颈部',geo)
    neck['说明']='下部伸入胸口并由胸椎带动，颈围和衣领逐环过渡，顶部收进下颌。'
    low=1.-eased((t-.19)/.37)
    high=eased((t-.56)/.38)
    for name,value in [('Chest',low),('Neck',1.-low-high),('Head',high)]:
        group=neck.vertex_groups.new(name=name)
        for k,w in enumerate(value):
            if w>1.e-6:group.add(list(range(k*radial,(k+1)*radial)),float(w),'REPLACE')
    return head,neck


def studio(host,scene):
    # A large source high on camera left, broad frontal bounce, a cool rear
    # light and separate weak catchlight. All lights remain editable.
    world=bpy.data.worlds.new('C · 灰蓝演播室')
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.084,.111,.145,1.)
    bg.inputs[1].default_value=.79
    scene.world=world
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.08
    for title,loc,at,power,size,color in [
        ('主光',(2.4,2.4,3.8),(0.,0.,1.43),318.,1.91,(1.,.876,.772)),
        ('天光',(-2.2,1.52,2.31),(0.,0.,1.46),154.,2.88,(.711,.795,1.)),
        ('轮廓光',(-1.6,-2.63,3.13),(0.,-.24,1.025),346.,1.45,(.753,.871,1.)),
        ('眼神光',(.12,1.22,2.16),(0.,0.,1.73),7.,.62,(1.,.892,.787))]:
        light=bpy.data.lights.new('C · '+title,'AREA')
        light.energy=power
        light.size=size
        light.color=color
        ob=host.link(scene.collection,'C · '+title,light)
        ob.location=loc
        ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()
    pt=Vector((.0,-.52,1.105))
    camera=bpy.data.cameras.new('C · 正交镜头')
    camera.type='ORTHO'
    camera.ortho_scale=2.94
    scene.camera=host.link(scene.collection,'C · 动作检查',camera)
    scene.camera.location=(-3.82,4.01,1.94)
    scene.camera.rotation_euler=(pt-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    for name,pos,at,lens in [('正面细节',(.156,1.061,1.753),(0.,-.024,1.712),84.),
                             ('服装细节',(.442,1.67,1.603),(0.,.03,1.425),59.)]:
        data=bpy.data.cameras.new('C · '+name)
        data.lens=lens;data.clip_start=.009;data.clip_end=52.
        ob=host.link(scene.collection,'C · '+name,data)
        ob.location=pos;ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()



def frame_actor(host,scene,bones,q):
    """Frame the entire moving suit in C without modifying the actor.
    Smooth the camera over a protected envelope (arms, soles and cape hem).
    This is an inspection view. A and B have their own untouched PANO track.
    """
    cam=scene.camera
    basis=np.asarray(cam.rotation_euler.to_matrix())
    origin=np.asarray(cam.location)
    points=np.stack([pos[1:] for name,bone in bones.items() if name!='Root' for pos in bone[1:3]],1)
    screen=(points-origin)@basis[:,:2]
    lower=screen.min(axis=1)-.146
    upper=screen.max(axis=1)+.146
    def placement(lo,hi):
        loc=origin+((lo+hi)*.5)@basis[:,:2].T
        size=np.maximum(2.36,1.065*(hi-lo).max(axis=-1))
        return loc,size
    fixed=host.link(scene.collection,'C · 固定全身',cam.data.copy())
    fixed.data.name='C · 固定全身镜头'
    fixed.rotation_euler=cam.rotation_euler.copy()
    pos,size=placement(lower.min(0),upper.max(0))
    fixed.location=pos
    fixed.data.ortho_scale=float(size)
    fixed['用途']='独立片段或定格姿态可切到此镜头，机位固定。'
    times=q[1:,3].astype(float)+1.
    # Resample in source time; adaptive skeleton keys need not be evenly spaced.
    timeline=np.arange(1.,4882.)
    def smooth(data,limit):
        values=np.stack([np.interp(timeline,times,x) for x in data.T],1)
        pad=np.pad(values,((14,14),(0,0)),mode='edge')
        envelope=limit(np.lib.stride_tricks.sliding_window_view(pad,29,axis=0),axis=-1)
        kernel=np.exp(-(np.arange(-12,13)/7.6)**2)
        kernel/=kernel.sum()
        pad=np.pad(envelope,((12,12),(0,0)),mode='edge')
        return np.stack([np.convolve(series,kernel,mode='valid') for series in pad.T],1)
    loc,size=placement(smooth(lower,np.min),smooth(upper,np.max))
    host.key(cam,'location',timeline,loc)
    host.key(cam.data,'ortho_scale',timeline,size)
    cam['用途']='随全程动作平滑构图，完整保留手脚与披风。'

