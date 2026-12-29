"""Surround the separate macro set with a continuous, defocused snow slope."""
import bpy,os
import numpy as np
from scipy.ndimage import gaussian_filter
from mathutils import Vector
def surround(s):
    old=next(o for o in s.objects if o.name.startswith('远处积雪'))
    old.hide_render=True
    material=next(o for o in s.objects if o.name.startswith('冰雪表面')).data.materials[0]
    rng=np.random.default_rng(6143538)
    # The whole extra surface starts behind and below the contact patch.
    x,z=np.meshgrid(np.linspace(-3.4,2.8,324),np.linspace(.10,4.1,226))
    y=z+.201*x
    height=np.maximum(0,z-.148)
    delta=np.clip((z-.145)/.35,0.,1.)
    dz=np.zeros_like(x)
    for k,amplitude in [(11,.095),(4.8,.036),(1.5,.011),(.74,.0047)]:
        noise=gaussian_filter(rng.normal(size=z.shape),k)
        dz+=noise*amplitude/np.std(noise)
    delta=delta*delta*(3.-2.*delta)
    level=-.024+.209*height+.002*np.sin(x*29)+delta*(dz*.34+.029*np.sin(5.09*y+1.7*x)+.04*height)
    level+=.0074*delta*np.sin(x*17.-8.2*z)
    v=np.stack([x,y,level],-1).reshape(-1,3)
    u=x.shape[1];i=np.arange(len(v)).reshape(x.shape)[:-1,:-1].ravel()
    t=np.stack([i,i+1,i+1+u,i+u],axis=-1)
    m=bpy.data.meshes.new('近景后方积雪')
    m.from_pydata(v.tolist(),[],t.tolist());m.update()
    m.polygons.foreach_set('use_smooth',np.ones(len(t),np.bool_))
    o=bpy.data.objects.new(m.name,m);s.collection.objects.link(o);m.materials.append(material)
    # Keep the ice cold and the backlit fingers slightly warm. The bank is
    # lit high at the back without filling in the hand's shadow.
    key=next(o for o in s.objects if o.name.startswith('日光'))
    key.location=(-.245,1.46,.814)
    key.rotation_euler=(Vector((-.023,.005,.07))-key.location).to_track_quat('-Z','Y').to_euler()
    key.data.size=.18;key.data.energy=35.;key.data.color=(1.,.993,.858)
    data=bpy.data.lights.new('天空漫反射   •   Ridge','AREA')
    fill=bpy.data.objects.new(data.name,data);s.collection.objects.link(fill)
    fill.location=(-.38,.735,1.35)
    fill.rotation_euler=(Vector((-.51,.958,.135))-fill.location).to_track_quat('-Z','Y').to_euler()
    data.energy=6.;data.size=1.76;data.shape='DISK';data.color=(.81,.901,.986)
    s.view_settings.exposure=-.56
    addstone(s,material)
def addstone(s,material):
    from scipy.spatial import ConvexHull
    from scipy.interpolate import RegularGridInterpolator
    # Frost settles on the upper facets of two exposed fragments at the right.
    # The near 4 cm around the contact stay as in the VR mesh.
    ground=next(o for o in s.objects if o.name.startswith('冰雪表面'))
    pv=np.empty(3*len(ground.data.vertices),np.float32)
    ground.data.vertices.foreach_get('co',pv)
    pv=pv.reshape(-1,3)
    xx=np.unique(pv[:,0]);yy=np.unique(pv[:,1])
    terrain=RegularGridInterpolator((yy,xx),pv[:,2].reshape(len(yy),len(xx)))
    dark=next(m for m in bpy.data.materials if m.name.startswith('玄武岩'))
    glass=next(m for m in bpy.data.materials if m.name.startswith('灰冰'))
    rng=np.random.default_rng(89732)
    v=[];t=[];indices=[]
    def stone(loc,r,xz,ss,seed):
        n=4201 if r>.018 else 380 if r>.006 else 34
        q=rng.normal(size=(n,3));q/=np.linalg.norm(q,axis=1)[:,None]
        raw=ConvexHull(q)
        tri=raw.simplices.copy();norm=raw.equations[:,:3]
        test=q[tri];reverse=np.sum(norm*np.cross(test[:,1]-test[:,0],test[:,2]-test[:,0]),axis=1)<0
        tri[reverse]=tri[reverse,::-1]
        form=np.sign(q)*np.power(np.abs(q),[.83,.72,.774])
        z=form[:,2]
        z[:]=np.minimum(z,.762+form[:,0]*.15+form[:,1]*.093)
        rough=np.zeros(n)
        for j,power in [(2,.14),(6,.076),(18,.044),(34,.017)]:
            rough+=power*np.cos(form*j+rng.uniform(.62,6.,3)).prod(1)
        rough+=rng.normal(size=n)*.012
        q=form*(1.+rough[:,None])
        phase=norm[:,2]+(rough[tri].mean(1)-.009)*2.84+seed+np.sin(13*norm[:,0]+4*norm[:,1])*.077+rng.normal(size=len(norm))*.162
        mask=np.where(phase>.42,2,np.where(phase>.293,1,0))
        i0=len(v)
        points=np.array(loc)+q*[r,r*xz,r*ss]
        t.extend((tri+i0).tolist());v.extend(points.tolist());indices.extend(mask.tolist())
    stone([.058,.032,.010],.033,.96,1.03,-.01)
    stone([.078,.041,.011],.028,1.06,1.15,.11)
    stone([.052,.001,.0025],.014,.85,.67,.25)
    stone([.066,-.059,.006],.025,.96,.63,.14)
    for _ in range(158):
        x=rng.uniform(.027,.099);y=rng.uniform(-.104,.070)
        z=float(terrain([[y,x]])[0])
        r=.00056+.00435*rng.uniform()**3.
        stone([x,y,z+.00012],r,.89,.94,rng.uniform(-.21,.36))
    m=bpy.data.meshes.new('冰渣与碎石   •   Close-up');m.from_pydata(v,[],t);m.update()
    o=bpy.data.objects.new(m.name,m);s.collection.objects.link(o)
    for mat in [dark,glass,material]:m.materials.append(mat)
    m.polygons.foreach_set('material_index',np.asarray(indices,np.int32))
    m.polygons.foreach_set('use_smooth',np.ones(len(indices),np.bool_))
