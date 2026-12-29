"""Acacia stands and seed-bearing grass for the savanna pass.

Call populate(s, x, z, H) after adding the heightfield in sets.plains.
All leaves and grass share the static ray-traced scene and cast real shadows.
No texture cards or screen-facing geometry.
"""
import numpy as np

PI2 = 2*np.pi
V = np.array([0., 1., 0.])


def route(z):
    return 19*np.sin(.0057*z) + .032*z


def field(x_grid, z_grid, y_grid):
    """Same diagonal and barycentric coordinates as Set.grid, in metres."""
    def sample(x, z):
        i = np.clip(np.searchsorted(x_grid, x) - 1, 0, len(x_grid)-2)
        j = np.clip(np.searchsorted(z_grid, z) - 1, 0, len(z_grid)-2)
        u = (x-x_grid[i])/(x_grid[i+1]-x_grid[i])
        v = (z-z_grid[j])/(z_grid[j+1]-z_grid[j])
        h, r, t, b = y_grid[j,i], y_grid[j,i+1], y_grid[j+1,i], y_grid[j+1,i+1]
        return np.where(u+v<1., h+(r-h)*u+(t-h)*v, b+(t-b)*(1.-u)+(r-b)*(1.-v))
    return sample


def branch_batch(s, limbs):
    """Vectorised tapered wood. Vertex normals follow the branch radius."""
    if not limbs:
        return
    a, b, radius = zip(*limbs)
    a, b = np.array(a), np.array(b)
    d = b-a
    d /= np.maximum(.00001, np.linalg.norm(d, axis=1)[:,None])
    u = np.cross(d, [0,1,0])
    v = np.cross(d, u)
    wide = np.maximum(.00001, np.linalg.norm(u, axis=1))[:,None,None]
    n = 3 if s.low else 5
    theta = (np.arange(n)/n*PI2)[None,:,None]
    normal = (np.cos(theta)*u[:,None,:] + np.sin(theta)*v[:,None,:])/wide
    r = np.asarray(radius)[:,None,None]
    # A full ring at the fork prevents cracks between the wood and the twig.
    m = a*.58+b*.42 + .085*u*np.sin(b[:,0:1]*1.32) - .03*V
    p = np.concatenate([a[:,None,:]+normal*r, m[:,None,:]+normal*r*.74,
                         b[:,None,:]+normal*r*.51], axis=1)
    q = np.arange(len(p)*3*n).reshape(-1,3,n)[:,:2,:].reshape(-1,n)
    t = np.roll(q, -1, axis=1)
    ids = np.concatenate([np.stack([q,t,q+n], axis=2),np.stack([q+n,t,t+n], axis=2)])
    s.add(p, ids, 22, normal=np.concatenate([normal,normal,normal], axis=1),extra=.45)


def leaves(s, centers, sizes, count, hue, r):
    """A branch end supports a spray of fern-like leaflets with coherent inclination."""
    p = np.repeat(centers, count, axis=0)
    scale = np.repeat(sizes, count)
    n = len(p)
    angle = r.uniform(0,PI2,n)
    radial = np.sqrt(r.random(n))
    h = r.normal(.085,.265,n) - .34*radial**2
    gap = np.stack([np.cos(angle)*radial, h, np.sin(angle)*radial], axis=1)
    p += gap * scale[:,None]
    # Unequal bunches, smaller than 10 cm across at the closest end of the route.
    half = np.minimum(1.1, 2.23/np.sqrt(count))*scale*r.uniform(.5,1.21,n)
    angle += r.normal(0,1.,n)
    v = np.stack([np.cos(angle),r.normal(.09,.58,n),np.sin(angle)], axis=1)*half[:,None]
    u = np.stack([-np.sin(angle),r.normal(.0,.74,n),np.cos(angle)], axis=1)*half[:,None]*.61
    tri = np.stack([p-v*.76+u,p-v-u*.81,p+v],axis=1)
    normal = np.cross(v,u)
    normal /= np.maximum(.000001,np.linalg.norm(normal,axis=1))[:,None]
    pigments = np.clip(hue+.24*h+r.normal(0.,.13,n)-.06*radial,0.,1.)
    s.add(tri, np.arange(n*3).reshape(-1,3), 21, extra=pigments[:,None],
          normal=np.broadcast_to(normal[:,None,:],tri.shape))


def acacia(s, root, scale, dist, seed, bush=False):
    """Twisted trunk, forked primary limbs and asymmetrical umbrella-like canopy."""
    r = np.random.default_rng(seed)
    u = r.uniform
    near, mid = dist < 25, dist < 67
    branches = []
    def limb(a,b,w):
        branches.append((root+a*scale,root+b*scale,w*scale))

    angle = u(0, PI2)
    def ray(a):
        return np.array([np.cos(a),0,np.sin(a)])
    lean = ray(angle)*u(.15,.78)
    trunk_h = u(1.75,2.87) if not bush else .58
    twist = ray(angle+1.57)*u(.042,.224)
    c0 = -.32*V
    c1 = .16*lean + .27*trunk_h*V + twist
    c2 = .53*lean + .57*trunk_h*V + .52*twist
    c3 = lean+trunk_h*V
    k = .22*u(.65,1.13)
    s.tube(root+np.array([c0,c1,c2,c3])*scale, k*scale*np.array([1.,.69,.57,.49]),22,.33,n=8)
    width = u(.83,1.22)
    tiers = r.integers(5,9) if not bush else 4
    centers, sizes = [], []
    height = u(1.23,1.85)
    for j in range(tiers):
        a = angle+j*2.39996+u(-.31,.31)
        d = ray(a)
        begin = c3 if j%3 != 1 else c2+(c3-c2)*u(.12,.89)
        radius = u(.9,2.91)*width
        end = c3+radius*d+V*(height-.145*radius+u(-.48,.22))
        notch = begin*.49+end*.51+ray(a+1.57)*u(-.31,.31)-V*u(.06,.41)
        limb(begin,notch,.112)
        limb(notch,end,.059)
        nf = 5 if near else 4 if mid else 3
        for j2 in range(nf):
            heading = a+2.39996*j2+u(-.28,.28)
            extent = u(.32,1.09)*width
            tip = end + ray(heading)*extent+V*u(.12,.72)
            limb(end,tip,.033)
            if s.low:
                if j2 == 0:
                    s.blob(root+(end+V*.34)*scale,np.array([1.15,.65,1.15])*scale,
                           21,.52,n=8,k=6,warp=.22,spin=a)
                continue
            # Retain the true crown shape at every LOD while dropping fine twigs in the distance.
            for j3 in range(3 if near else 2 if mid else 1):
                dst = tip+ray(heading+j3*2.09)*u(.27,.49)+V*u(-.066,.265)
                if near or mid:
                    limb(tip,dst,.013)
                centers.append(root+dst*scale)
                sizes.append(u(.34,.63)*scale*(1. if near else 1.42 if mid else 2.13))
    branch_batch(s,branches)
    if not s.low:
        particles = (258 if near else 61 if mid else 30) if not bush else (27 if near else 11)
        leaves(s,centers,sizes,particles,u(.24,.76),r)


def grass(s, sample):
    r = np.random.default_rng(49121)
    # Taper the vegetation density well beyond the route. Avoid a rectangular strip
    # of dark stalks, especially where the camera comes down over the hills.
    for batch in range(4):
        n = (25500,25500,18400,15600)[batch]
        z = r.uniform(343,1476,n)
        x = route(z) + r.standard_t(3.5,n)*(4.5 if batch<2 else 14 if batch==2 else 39)
        keep = (np.abs(x-route(z))<128) & (r.random(n) < .82+.21*np.sin(.42*z+.52*np.sin(.66*x)))
        x,z = x[keep], z[keep]
        k = 7 if batch<2 else 5
        n = len(z)*k
        vigor = r.uniform(.52,1.03,len(z))*(.9+.19*np.sin(.39*x+.28*z))
        vigor = np.repeat(vigor, k)
        x = np.repeat(x,k)+r.normal(0,.037,n)
        z = np.repeat(z,k)+r.normal(0,.037,n)
        base = np.stack([x,sample(x,z)-.021,z],axis=1)
        seed = r.random(n)
        h = vigor*r.uniform(.156,.564,n)
        angle = np.tile(np.arange(k)*2.4,n//k)+r.uniform(-1,1,n)
        tilt = r.uniform(.1,.84,n)
        wind = .15+.16*np.sin(x*.45+z*.535)
        tip = base + np.stack([tilt*np.cos(angle)+wind, 1.-.28*tilt, tilt*np.sin(angle)-.07],axis=1)*h[:,None]
        a = angle+r.normal(0,.46,n)
        w = np.stack([np.sin(a),np.zeros(n),-np.cos(a)],axis=1)
        w *= r.uniform(.007,.019,n)[:,None]
        uv = np.zeros((n,3,2))
        uv[:,2,0] = 1
        uv[:,:,1] = vigor[:,None]
        s.add(np.stack([base-w,base+w,tip],axis=1),np.arange(n*3).reshape(-1,3),23,
              uv=uv,extra=seed[:,None])


def populate(s, x, z, H):
    sample = field(x,z,H)
    # Leave the three crossing zones open. Place a few thickets at drainage breaks.
    orchard = [(462,-19.,.94),(537,27.,1.26),(605,10.6,1.02),(670,-27.5,1.32),
               (741,-9.4,1.24),(814,24.,.78),(852,-32.6,.89),(888,32.3,1.16),
               (981,-15.3,.91),(1053,16.2,1.51),(1115,10.5,.94),(1264,-11.8,1.04),
               (1317,18.5,1.32),(1410,4.6,.91)]
    r = np.random.default_rng(83761)
    for _ in range(137):
        z0, lateral = r.uniform(205,1802),r.choice([-1,1])*r.uniform(39,239)
        orchard.append((z0,lateral,r.uniform(.57,1.62)))
    for i,(z0,lateral,scale) in enumerate(orchard):
        x0 = route(z0)+lateral
        root = np.array([x0,sample(x0,z0)-.011,z0])
        acacia(s,root,scale,abs(lateral),987+i)
        if r.random()<.32:
            for k in range(r.integers(1,4)):
                a,b = x0+r.uniform(-3,3),z0+r.uniform(-2.5,2.5)
                acacia(s,np.array([a,sample(a,b),b]),r.uniform(.17,.34),
                       abs(lateral),7867+10*i+k,bush=True)
    if not s.low:
        grass(s,sample)
