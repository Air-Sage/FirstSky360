"""Glacial gouge following the impact. Metres, Y up. Central values are blocked
from hand/shoulder/knee cues. The exterior shot does not give a surveyed depth."""
import numpy as np
from scipy.interpolate import PchipInterpolator
def gate(v,a,b):
    t=np.clip((v-a)/(b-a),0,1)
    return t*t*(3-2*t)
def keys(v,pts):
    x,y=np.asarray(pts).T
    return PchipInterpolator(x,y)(np.clip(v,x[0],x[-1]))
def bed(z):
    return keys(z,[(2494,280),(2496.8,279.992),(2499.7,279.79),(2504.3,279.47),
        (2513.,278.67),(2518.,278.02),(2521.4,277.681),(2523.96,277.60),(2524.52,277.63),
        (2525.15,277.71),(2525.63,277.785),(2526.26,278.013),(2526.63,278.16),
        (2527.08,278.54),(2527.42,279.01),(2527.65,279.44),(2527.774,279.929),
        (2527.836,280.),(2528.,280.)])
def earth(X,Z,G):
    from sets import fbm
    idx=(Z>2491.5)&(Z<2543.5)&(abs(X)<17.)
    x=X[idx]; z=Z[idx]; land=G[idx]
    noise=fbm(x*.74,z*.56,916,6,.52,.65)
    broad=fbm(x*.24,z*.37,173,5,.65,.48)
    grain=fbm(x*3.4,z*3.2,312,5,.51,.66)
    edge=np.abs(x-.32*np.exp(-((z-2515.)/4.8)**2))
    rough=gate(edge,.51,2.1)
    # Asymmetric sidewalls intersect the transverse lip. Snow clumps and
    # broken shelves beyond the anchors make an irregular horseshoe in plan.
    zz=z+rough*(.093*x**2+.45*noise+.61*broad)
    radius=2.68+2.05*gate(z,2498,2518)-.38*gate(z,2523,2527)+rough*(.66*broad+.22*noise)
    shoulder=gate(edge,.79,radius)
    wall=bed(zz)+(280.-bed(zz))*shoulder
    scallop=np.abs(edge-radius)+noise*.32
    bank=(.44+.21*np.cos(z*1.31)+.79*broad+.33*noise)*np.exp(-((scallop-.22)/1.22)**2)
    bank+=.22*np.exp(-((scallop-.056)/.42)**2)*(1.+grain+.5*noise)
    pressure=.064*np.exp(-((edge-.71-.098*noise)/.20)**2)
    collect=gate(z,2496.,2502.)
    scar=rough*(.53*noise+.13*grain+.41*broad+.057*np.sin(wall*17.8+.7*x+noise))
    face=wall+collect*(scar+bank+pressure)+.027*noise+.012*grain
    back=gate(zz,2527.63,2527.88)
    # Raised apron beyond the lip; a talus slope to the valley on the far side.
    drop=gate(z,2529.88,2533.84)*gate(z,2543.5,2534.3)*gate(abs(x),14.,4.)
    apron=land-drop*(1.46+.72*broad+.43*noise)
    inner=gate(edge,radius+4.7,radius+.46)
    floor=face*inner+apron*(1-inner)
    crest=gate(z,2527.71,2527.86)*gate(z,2530.,2529.55)*gate(abs(x),.94,.36)
    result=floor*(1-back)+apron*back
    roughEdge=gate(abs(x),.71,1.46)*np.exp(-((zz-2527.9)/.77)**2)
    result+=roughEdge*(.52+.47*broad+.48*noise)
    keep=gate(z,2492.,2497.)
    result=land+keep*(result-land)
    # Two palm seats and foot placement remain nearly level at 280 m.
    result+=crest*(280.+.009*noise+.007*grain-result)
    G[idx]=result
    return G
def climb(q):
    idx=(q[:,3]>1976.5)&(q[:,3]<2377)
    f=q[idx,3].astype(float)
    def k(*p): return keys(f,p)
    def s(i,v,w=1.):
        q[idx,i]+=(v-q[idx,i])*w
    drag=gate(f,1976.5,1980.)*(1-gate(f,2356,2377))
    z=k((1975.5,2489.56),(1976.5,2496.7),(1977.5,2502.23),(1980,2510.01),(1982.33,2514.57),
        (1988,2520.14),(1994,2523.72),(1999,2525.81),(2004,2526.86),
        (2009,2527.295),(2013,2527.395),(2016,2527.41),(2022,2527.396),
        (2044,2527.401),(2058,2527.408),(2074,2527.423),(2084,2527.45),
        (2093,2527.489),(2107,2527.50),(2122,2527.465),(2137,2527.48),(2169,2527.54),
        (2199,2527.66),(2217,2527.74),(2245,2528.02),(2274,2528.28),(2296,2528.36),
        (2316,2528.60),(2336,2528.83),(2357,2528.90))
    s(2,z,1-gate(f,2356,2377))
    x=k((1976.5,-.264),(1978,.11),(1981,.36),(1985,.19),(1995,.062),(2016,0),
        (2023,.004),(2047,.001),(2062,-.002),(2084,-.014),(2107,-.019),(2155,.038),(2199,.051),
        (2228,-.055),(2264,-.06),(2296,.06),(2314,-.049),(2332,-.045),(2357,0.))
    s(0,x,drag)
    # The impact carves the channel up to the far snow shoulder. The body
    # carries through under its own momentum and stops one arm from the lip.
    # The dark figure stays hidden in the wide until the cut at frame 2047.
    y=bed(z)+k((1976.5,.65),(1977.5,.49),(1980,.57),(1983,.52),(1988,.44),
        (1994,.382),(1999,.395),(2003,.512),(2007,.673),(2016,.668))
    raised=k((1994,277.99),(1999,278.238),(2003,278.713),(2007,279.262),
        (2010,279.51),(2014,279.647),(2016,279.66),(2021,279.633),(2030,279.642),
        (2040,279.636),(2052,279.651),(2062,279.667),(2075,279.705),
        (2084,279.76),(2095,279.87),(2107,279.848),(2124,279.817),(2137,279.849),
        (2155,279.97),(2169,280.11),(2199,280.39),(2217,280.52),(2228,280.567),
        (2245,280.838),(2252,280.884),(2264,280.908),(2278,280.959),(2287,281.026),
        (2296,281.105),(2306,281.156),
        (2316,281.18),(2324,281.174),(2332,281.36),(2346,281.70),(2357,281.76))
    y+=(raised-y)*gate(f,1994.,2003.)
    y+=q[idx,21]*gate(f,2013,2040)
    s(1,y,1-gate(f,2356,2377))
    support=bed(z)
    support+=gate(f,1999,2016)*(y-1.14-support)
    support+=gate(f,2228,2245)*(280.-support)
    s(15,support)
    # The eyes follow the approaching wall, the right hand, and finally
    # the opposite hand coming in from the side. Preserve a stable horizon.
    focus=gate(f,1976,1990)*(1-gate(f,2354,2377))
    def angle(i,*p):s(i,np.deg2rad(k(*p)),focus)
    angle(4,(1976,4.5),(1988,-4),(2016,-4),(2041,-4.6),(2053,-2),(2072,6),(2084,10),(2107,12),(2144,9),
        (2188,4),(2225,-16),(2256,-8),(2299,-3),(2320,-1),(2357,6))
    angle(5,(1976,-21),(1983,-19),(1993,-9),(2002,8),(2013,25),(2018,19),(2026,17.7),(2042,21),(2055,27),(2068,28),
        (2084,25),(2094,22),(2107,20),(2137,18),(2169,-15),(2199,-38),(2233,-55),
        (2245,-58),(2275,-26),(2305,-16),(2320,-27),(2340,-13),(2357,5))
    angle(6,(1976,2),(1992,-5.5),(2016,-5),(2024,-5.5),(2047,-4.1),(2084,-3),(2137,-4),(2175,-4),
        (2224,3.5),(2255,0),(2298,-3),(2318,3),(2357,0))
    angle(8,(1976,78),(1992,75),(1998,66),(2005,44),(2011,31),(2016,26),(2023,27),(2051,26),(2070,22),(2084,15),
        (2107,10),(2137,12),(2169,16),(2199,22),(2220,24),(2245,36),(2268,24),(2296,14),
        (2317,34),(2335,26),(2356,0))
    s(20,q[idx,4]*.88,gate(f,1999,2016)*(1-gate(f,2316,2356)))
    # Look toward the lifting wrist while the body remains still. Keep the
    # silhouette fixed by shifting head yaw rather than twisting the spine.
    glance=gate(f,2044,2066)*(1.-gate(f,2069,2086))
    q[idx,4]+=np.deg2rad(8.7)*glance
    q[idx,20]+=np.deg2rad(8.7)*glance
    q[idx,5]-=np.deg2rad(7.8)*glance
    s(11,k((1994,1),(2016,.32),(2047,.31),(2077,.13),(2172,.11),(2217,.32),(2245,.75),
        (2277,.55),(2296,.45),(2316,.54),(2356,0)),gate(f,1994,2016)*(1-gate(f,2356,2377)))
    # The eyes follow the occiput as it pivots over the shoulder girdle.
    # Store the eye-to-anchor delta in the two inactive auxiliary channels
    # of this take. The IK solver subtracts it in torso space so loaded
    # palms, knee and foot remain fixed in the world during the push.
    rise=k((2045,0.),(2065,.011),(2084,.044),(2108,.043),(2137,.033),
        (2166,.004),(2185,-.027),(2206,-.056),(2218,-.081),(2232,-.113),
        (2242,-.145),(2253,-.174),(2264,-.167),(2276,-.142),(2286,-.10),
        (2298,-.059),(2317,-.05),(2332,-.043),(2359,0.))
    lead=k((2045,0.),(2068,.015),(2086,.036),(2109,.035),(2137,.032),
        (2169,.049),(2196,.072),(2217,.102),(2232,.147),(2251,.182),
        (2268,.169),(2284,.139),(2298,.106),(2317,.079),(2332,.081),
        (2352,.046),(2372,0.))
    q[idx,1]+=rise
    q[idx,2]+=lead
    q[idx,18]=rise
    q[idx,23]=lead
    # Look down between the braced arms. The rise then follows the leading
    # knee to the ledge. Leave the zenith/nadir free of camera flips.
    gaze=k((2189,-31.),(2203,-46.),(2217,-55.),(2232,-68.),(2246,-80.),
           (2253,-83.),(2259,-81.2),(2273,-54.),(2287,-31.),
           (2298,-39.),(2309,-54.),(2315,-55.),(2327,-36.),(2345,-9.),(2357,5.))
    s(5,np.deg2rad(gaze),gate(f,2189.,2204.)*(1.-gate(f,2341.,2357.)))
    return newpose(q)

# The shoulder breaks the skyline before the gaze. Set the eye path in the
# same continuous lift used for the braced palms and the step onto the rim.
def newpose(q):
    f=q[:,3].astype('d')
    def key(*p):return keys(f,p)
    def adjust(idx,v,m):
        mask=(m>0.)
        q[mask,idx]+=(v[mask]-q[mask,idx])*m[mask]
    # Let the right shoulder and upper arm break the skyline ahead of the chin.
    m=gate(f,2141.,2165.)*(1.-gate(f,2201.,2228.))
    q[:,1]-=.077*m
    q[:,18]-=.077*m
    q[:,5]-=np.deg2rad(16.6)*m
    v=gate(f,2217.,2244.)*(1.-gate(f,2330.,2354.))
    forward=key((2217,-.161),(2232,-.017),(2244,.114),(2252,.187),(2261,.268),(2267,.285),
        (2273,.229),(2279,.159),(2288,.106),(2294,.124),(2300,.212),
        (2308,.438),(2315,.613),(2324,.748),(2335,.881),(2345,.937),(2354,.937))
    height=key((2217,.439),(2232,.485),(2244,.645),(2252,.706),(2261,.737),(2266,.788),
        (2271,.958),(2278,1.202),(2286,1.298),(2294,1.317),(2301,1.291),
        (2308,1.231),(2315,1.175),(2324,1.137),(2330,1.245),(2336,1.51),(2345,1.708),(2354,1.741))
    pitch=key((2217,-55),(2232,-65),(2245,-76),(2252,-78),(2258,-75),(2266,-57),
        (2276,-22),(2285,-3.5),(2293,2),(2302,-9.6),(2314,-32.5),(2321,-30.8),
        (2329,-19.7),(2339,-6.7),(2352,4.7))
    adjust(1,height+280.,v);adjust(2,forward+2528.,v);adjust(5,np.deg2rad(pitch),v)
    # After the climb, match the two glances down. The film cuts to his
    # face at 2358. Use a short continuous nod across the edit, then look
    # from the horizon towards the chest before turning back into the sun.
    focus=gate(f,2346.,2356.)*(1.-gate(f,2496.,2542.))
    glance=key((2346,-5.6),(2351,-1.7),(2357,-7.2),(2363,-10.9),
            (2367,-9.6),(2376,-.3),(2393,4.),(2409,4.2),(2424,3.8),
            (2430,1.3),(2437,-13.1),(2445,-26.4),(2454,-31.2),
            (2467,-41.3),(2473,-42.8),(2480,-37.),(2494,-10.6),(2514,1.7),(2542,2.1))
    adjust(5,np.deg2rad(glance),focus)
    glanceTurn=key((2346,0.),(2361,-4.8),(2373,-1.7),(2397,1.6),(2426,.6),
                   (2443,-1.8),(2451,-1.6),(2473,7.6),(2486,4.1),(2513,0.))
    look=np.deg2rad(glanceTurn)*focus
    q[:,4]+=look
    q[:,20]+=look
    q[:,6]-=np.deg2rad(3.2)*gate(f,2452.,2474.)*(1.-gate(f,2474.,2501.))
    # The final turn is a distinct action after collecting his breath.
    hold=gate(f,2592.,2617.)*(1.-gate(f,2677.,2695.))
    heading=key((2592,-2.1),(2617,-2.75),(2646,-3.3),(2654,-4.1),(2663,-11.),(2676,-16.2),(2695,-16.8))
    difference=(np.deg2rad(heading)-q[:,4])*hold
    q[:,4]+=difference
    q[:,20]+=difference
    adjust(5,np.deg2rad(key((2592,3.),(2618,2.1),(2645,1.1),(2654,1.2),(2666,10.8),(2679,14.4),(2695,14.))),hold)
    # From both knees, load the left shin to free the right boot. Reverse
    # the weight shift only as that boot makes contact and the pelvis rises.
    # The first two samples preserve the incoming lateral speed of the push.
    active=(f>2272.) & (f<2357.)
    t=f[active]
    q[active,0]=keys(t,[(2271,-.045285646),(2272,-.041250002),
        (2276,-.024),(2284,-.039),(2295,-.058),(2305,-.034),
        (2311,-.002),(2318,.058),(2328,.077),(2335,.067),(2345,.026),
        (2357,0.),(2358,0.)])
    def step(a,b,c,d):return gate(t,a,b)*(1.-gate(t,c,d))
    q[active,1]+=-.023*step(2299,2309,2312,2320)+.024*step(2321,2329,2331,2339)
    q[active,6]*=1.-1.72*step(2272,2288,2340,2357)
    return q
