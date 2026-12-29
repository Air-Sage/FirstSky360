"""Small periglacial set for the separate Cycles contact study. The centre
keeps the original support mesh. Everything further away is for depth."""
import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
import bpy
def dressing(surface,group,mesh):
    p=surface
    X,Y=np.unique(p[:,0]),np.unique(p[:,1])
    interp=RegularGridInterpolator((Y,X),p[:,2].reshape(len(Y),len(X)))
    rng=np.random.default_rng(87)
    def rockmat(label,base,rgh,amount):
        m=bpy.data.materials.new(label);m.diffuse_color=(*base,1.)
        m.use_nodes=True
        n=m.node_tree.nodes;s=n['Principled BSDF']
        s.inputs['Base Color'].default_value=(*base,1.);s.inputs['Roughness'].default_value=rgh
        s.inputs['Subsurface Weight'].default_value=amount;s.inputs['Subsurface Scale'].default_value=.0006
        noisy=n.new('ShaderNodeTexNoise');noisy.location=(-880,-120)
        noisy.inputs['Scale'].default_value=423.;noisy.inputs['Detail'].default_value=3.2
        vec=n.new('ShaderNodeTexCoord');vec.location=(-1120,-130)
        m.node_tree.links.new(vec.outputs['Object'],noisy.inputs['Vector'])
        b=n.new('ShaderNodeBump');b.location=(-517,-160)
        m.node_tree.links.new(noisy.outputs['Fac'],b.inputs['Height']);m.node_tree.links.new(b.outputs['Normal'],s.inputs['Normal'])
        b.inputs['Strength'].default_value=.78;b.inputs['Distance'].default_value=.00077
        return m
    d=rockmat('玄武岩   •   Grit',(.041,.077,.098),.663,.01)
    b=rockmat('灰冰   •   Blue ice',(.137,.22,.244),.38,.11)
    frost=bpy.data.materials.get('冰雪   •   Ice crust')
    verts=[];indices=[];selectors=[]
    def lump(x,y,z,radius,slender,ice,tilt):
        ang=rng.uniform(0.,np.pi*2)
        a=np.array([np.cos(ang),np.sin(ang),0])
        c=np.array([-np.sin(ang),np.cos(ang),0])
        # Crystal-scale, non-convex fractures. Displace a closed tessellation
        # in direction space so all adjacent triangles share the exact split.
        n=1170 if radius>.018 else 247 if radius>.008 else 62 if radius>.002 else 22
        u=rng.normal(size=(n,3));u/=np.linalg.norm(u,axis=1,keepdims=True)
        hull=ConvexHull(u);fc=hull.simplices.copy()
        normal=hull.equations[:,:3]
        neg=(np.cross(u[fc[:,1]]-u[fc[:,0]],u[fc[:,2]]-u[fc[:,0]])*normal).sum(1)<0
        fc[neg]=fc[neg,::-1]
        shift=rng.normal(size=(4,3))
        r=np.ones(n)
        for k,(freq,mag)in enumerate([(2.,.135),(5.,.078),(10.,.041),(23.,.026)]):
            r+=mag*np.prod(np.cos(freq*u+shift[k]),axis=1)
        r+=rng.normal(scale=.021 if n>150 else .035,size=n)
        v=np.sign(u)*abs(u)**rng.uniform(.61,.97)
        v[:,2]=np.minimum(v[:,2],.794+v[:,0]*tilt+v[:,1]*rng.uniform(-.5,.5))
        v=(v*r[:,None])@np.stack([a,c*slender,[0.,0.,rng.uniform(.54,.94)]])
        alpha=normal[:,2]+.38*(r[fc].mean(1)-1.)+.105*rng.normal(size=len(fc))
        choice=np.where(alpha>(.298 if ice==1 else .555),2,ice)
        indices.extend((fc+len(verts)).tolist())
        verts.extend((v*radius+[x,y,z]).tolist());selectors.extend(choice)
    def dirty(x,y,r,mat,high=0):
        z=float(interp([[y,x]])[0])+high
        lump(x,y,z-r*.071,r,rng.uniform(.64,.94),mat,rng.uniform(-.6,.5))
    # Keep clear of the hand.
    for x,y,r in [(.108,.121,.031),(-.234,.049,.011),(-.157,.193,.027),(.20,.136,.027),(-.34,.53,.043),(.157,.29,.023),(-.402,.43,.036)]:
        dirty(x,y,r,0)
        for _ in range(5):
            a=rng.uniform(.0,2*np.pi);xx=x+r*np.cos(a)*1.01;yy=y+r*np.sin(a)*1.01
            if xx<-.124 or xx>.051 or yy>.11:dirty(xx,yy,r*rng.uniform(.09,.38),rng.choice([0,1,1,2]))
    for x,y,r in [(.101,-.018,.019),(-.012,.13,.012),(.008,.148,.014),(.17,-.037,.023),(.209,.066,.032),(-.166,-.016,.011),(-.117,.077,.004),(-.121,.056,.004),(.091,.08,.017),(-.113,.178,.036)]:
        dirty(x,y,r,1)
    for j in range(633):
        x=rng.uniform(-.228,.143);y=rng.uniform(-.14,.244)
        if -.122<x<.051 and -.052<y<.106:continue
        r=.00025+.0049*rng.random()**5
        dirty(x,y,r,rng.choice([0,0,1,1,1,2,2,2,2]))
    # A few tiny ice grains beside, never under, the finger pads.
    for j in range(100):
        x=rng.uniform(-.148,.094);y=rng.uniform(-.114,.081)
        if -.115<x<.049 and -.043<y<.072:continue
        r=.0004+.0015*rng.random()**2
        dirty(x,y,r,rng.choice([0,1,1,2,2,2]))
    bumps=mesh('碎冰与砾石   •   Local dressing',np.array(verts),np.array(indices),d,group,True)
    bumps.data.materials.append(b);bumps.data.materials.append(frost)
    bumps.data.polygons.foreach_set('material_index',np.array(selectors,np.int32))
    # Softly blurred snow banks, separated from the measured support surface.
    x,y=np.meshgrid(np.linspace(-4,4,104),np.linspace(1.02,4.7,67))
    shape=x.shape
    z=gaussian_filter(rng.normal(size=shape),3.2)*1.39+gaussian_filter(rng.normal(size=shape),.91)*.106
    ramp=np.clip((y-1.02)/2.27,0,1)
    z=-.124+ramp*(1.39+.54*np.sin(2.1*x+.41*y)+z*1.76)+.121*np.sin(1.16*x+.2*y)*ramp
    pts=np.stack((x,y,z),axis=2).reshape(-1,3)
    n=shape[1];g=np.arange(len(pts)).reshape(shape)[:-1,:-1].ravel()
    mesh('远处积雪   •   Snow banks',pts,np.column_stack([g,g+1,g+n+1,g+n]),frost,group)
