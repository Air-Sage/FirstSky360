"""A metric snow support normal over the longitudinal polar height lattice.

The immediate bank has millimetre lateral stations for fingertips, and the
same X stations reach down the valley where the longitudinal pitch can
exceed four metres. A one-cell gradient there interprets tiny transverse
flutes as long walls of exposed rock. Fit a plane over physical distances
on each side of the valley floor. Keep the ray mesh and original normals,
which still supply contact, shadowing and fine-scale ice response.
"""
import numpy as np

def axis_filter(samples, out, sigma):
    """Non-uniform Gaussian least-squares fit, weighted by Voronoi lengths."""
    d=samples[None,:]-out[:,None]
    weights=np.exp(-.5*(d/sigma)**2)*np.gradient(samples)[None,:]
    weights/=weights.sum(1,keepdims=True)
    centred=d-(weights*d).sum(1,keepdims=True)
    return weights,weights*centred/np.maximum(1.e-18,(weights*(centred**2)).sum(1,keepdims=True))

def band(x,a,b):
    v=np.clip((x-a)/(b-a),0.,1.)
    return v*v*(3.-2.*v)

def approach_slopes(layer, scale=1.):
    """Fit snow support on the long slope between the breach and the skid."""
    x=layer[0,:,0].astype(float)
    z=layer[:,0,2].astype(float)
    # Extra stations bracket the shader window, including its widest 4.94 m faces.
    iz=np.flatnonzero((z>2390.)&(z<2509.))
    ix=np.flatnonzero(abs(x)<29.)
    sx,sz=0.913*scale,3.1*scale
    j=np.flatnonzero((z>=z[iz[0]]-6*sz)&(z<=z[iz[-1]]+6*sz))
    k=np.flatnonzero(abs(x)<29.+6*sx)
    wx,dx=axis_filter(x[k],x[ix],sx)
    wz,dz=axis_filter(z[j],z[iz],sz)
    h=layer[:,:,1][np.ix_(j,k)].astype(float)
    slopes=np.stack((wz@h@dx.T,dz@h@wx.T),axis=-1)
    assert np.isfinite(slopes).all() and np.max(np.abs(slopes))<8.
    layer[iz[:,None],ix,6:8]=slopes

def snowplanes(layer, scale=1.):
    """Fill the spare terrain UV pair with world-space dy/dx and dy/dz."""
    x=layer[0,:,0].astype(float)
    z=layer[:,0,2].astype(float)
    assert (np.diff(x)>0).all() and (np.diff(z)>0).all()
    assert np.all(layer[:,:,8]==1)
    approach_slopes(layer,scale)
    # The artist's ice lip and the contact patches are completely outside
    # these stations. Blend progressively to a broader footprint as the
    # DEM switches between its several longitudinal sampling pitches.
    iz=np.flatnonzero((z>2530.1)&(z<2740.))
    ix=np.flatnonzero(abs(x)<54.)
    u=x[ix];v=z[iz]
    dz=band(v,2533.2,2542.)
    medium=band(v,2554.,2574.)
    far=band(v,2566.,2589.)
    layers=[((1.-dz),.095,.099), (dz*(1.-medium),.209,.239),
            (medium*(1.-far),.89,1.06),(far,2.16,3.62)]
    gradients=np.zeros((len(v),len(u),2))
    for w,rx,rz in layers:
        rx*=scale;rz*=scale
        rows=np.flatnonzero(w>0.)
        cz=v[rows]
        j=np.flatnonzero((z>=cz.min()-6*rz)&(z<=cz.max()+6*rz))
        k=np.flatnonzero(abs(x)<54.+6*rx)
        wx,dx=axis_filter(x[k],u,rx)
        wz,dz=axis_filter(z[j],cz,rz)
        slab=layer[:,:,1][np.ix_(j,k)].astype(float)
        gradients[rows,:,0]+=w[rows,None]*(wz@slab@dx.T)
        gradients[rows,:,1]+=w[rows,None]*(dz@slab@wx.T)
    assert np.isfinite(gradients).all()
    layer[iz[:,None],ix,6:8]=gradients



def plateau(u,v,h):
    """Wind-scoured outwash across the basin beyond the impact mound."""
    from sets import fbm
    from v2.basin import gate
    # Keep the crouch, hand holds, slope, landing and launch pads untouched.
    # The near part of the shelf falls only where it has cleared the terminal
    # moraine. Shoulders rising toward the lateral cirque keep the sun notch.
    ix=np.flatnonzero(abs(u)<270.)
    iz=np.flatnonzero((v>2534.92)&(v<2816.))
    xx,zz=np.meshgrid(u[ix].astype(float),v[iz].astype(float)-2529.)
    base=h[np.ix_(iz,ix)]
    # Incorporate the lower field pitch to avoid high-frequency cross-track
    # ripples on the long, shallow triangles at the edge of the heightfield.
    a=fbm(xx*.025,zz*.014,261,4,.51,.34)
    b=fbm(xx*.009,zz*.012,871,4,.54,.52)
    axis=xx+.266*zz+4.1*b
    slant=.956*zz-.292*xx
    width=19.+.75*zz+8.*b
    radius=np.hypot(.88*xx,zz)
    # Thin streaks of exposed firn slant across the wind near the viewer.
    # Coarser rows take only the broad terrain swell.
    scour=fbm(.067*axis,.258*slant+.18*a,286,4,.39,.1)
    ribs=fbm(.089*axis,.67*slant+.33*a,287,3,.38,.35)
    small=(.086*scour+.034*ribs)*gate(zz,40.,19.)
    dune=.49*a+.281*b+small
    # The lee side of the impact mound opens onto a frozen outwash
    # plain. A pair of low lateral moraines interrupt the snow crust.
    runout=.142*xx+1.9*a+.49*np.sin(.427*xx)+.19*scour
    edge=gate(zz,6.,13.6+np.clip(runout,-3.,6.))
    f0=gate(abs(axis+6.2*a),2.42*width+.19*zz,.93*width)
    span=gate(radius,252.,107.)*f0
    pad=span*edge
    outer=gate(zz,10.,23.)
    shelf=276.22-.011*zz-6.21*gate(radius,46.,228.)
    shelf+=.42*dune+.16*a+.063*np.sin(slant*.171+.4*b)+.041*scour*gate(zz,57.,24.)
    shelf+=gate(abs(axis),width*.30,width*1.19)*(2.08+.47*b)
    spur=xx+18.5+4.8*a+.61*zz-.0041*zz**2
    lee=np.exp(-np.minimum(46.,(spur/(5.71+.112*zz))**2))
    shelf+=outer*lee*(1.49+1.1*a)
    shelf+=.83*outer*np.exp(-((axis-9.2-.29*zz-4.7*a)/(2.25+.051*zz))**2)
    shelf+=1.31*gate(zz,31.,10.)*(.42+np.clip(.021*abs(axis),0.,1.))
    shelf+=.62*b+.32*scour*gate(zz,46.,17.)
    # The narrower wind-scoured lead remains visible toward the sun.
    shelf-=3.68*gate(radius,16.,137.)
    shelf+=gate(abs(axis),width*.41,width*1.14)*(1.39+.206*scour+.86*b)
    h[np.ix_(iz,ix)]=base+pad*(shelf-base)

def shelf_scale(x,z):
    """Reduce erratics in the wind-scoured channel without changing topology."""
    from v2.basin import gate
    d=z-2529.
    if d<6. or d>258.:return 1.
    axis=x+.266*d
    edge=gate(abs(axis),2.22*(19.+.75*d),.846*(19.+.75*d))
    return 1.-.803*edge*gate(d,6.,23.)*gate(np.hypot(.88*x,d),249.,120.)
