"""Three impulses, a braking crouch in the snow, then sustained thrust.
Frame anchors from jump2 and jump3. Absolute heights are spatial estimates:
the screen-space size of the figure and elevation of the horizon constrain
an interval, they cannot recover the original camera calibration."""
import numpy as np
from v2.basin import keys,gate
FLIGHTS=[(1269.7,1296.,1321.,1.09,54.,1.107),
         (1321.,1349.,1378.,1.107,100.,1.071),
         (1378.,1424.,1462.,1.071,212.,1.029)]
def jumps(q):
    idx=(q[:,3]>=1268.)&(q[:,3]<=1527.)
    f=q[idx,3].astype(float)
    def k(*pts):return keys(f,pts)
    def setc(i,values,energy=1.):q[idx,i]+=(values-q[idx,i])*energy
    # Preserve the vertical impulse on both sides of a compressed knee.
    # Near a hit the body rotates, bending its knees over 2-3 frames.
    y=k((1268,1.094),(1269.7,1.09),(1462,1.029),(1464.2,.865),
        (1467,.936),(1469,1.463),(1471,3.28),(1475,10.47),
        (1481,28.11),(1495,94.35),(1513,193.),(1525,279.),(1527,294.))
    for up,crest,down,launch,height,landing in FLIGHTS:
        within=(f>=up)&(f<=down)
        t=np.where(f<=crest,(f-up)/(crest-up),(down-f)/(down-crest))
        a=np.maximum(t,0.)
        dist=np.minimum(abs(f-up),abs(f-down))
        # 0.11 s contact compression, free arc outside it.
        ratio=(2.-a)*a*(1.-.864*np.exp(-(dist/1.91)**1.65))
        lo=np.where(f<=crest,launch,landing)
        y[within]=(lo+(height-lo)*ratio)[within]
    setc(1,y+q[idx,21],gate(f,1268,1269.4)*(1-gate(f,1508,1527)))
    lateral=gate(f,1378.,1404.)*(1-gate(f,1496.,1527.))
    # Move the last impact to the observed powder burst. Absorb forward
    # momentum before launching again from the same contact patch.
    setc(2,k((1378,228.),(1424,369.),(1452,466.),(1460,491.93),
             (1462,495.67),(1466,496.),(1469,496.21),(1473,500.2),
             (1484,538.3),(1510,641.),(1525,692.)),lateral)
    setc(0,k((1378,5.),(1424,-.83),(1460,-6.94),(1463,-7.),
             (1470,-7.),(1487,-9.4),(1525,-14.)),lateral)
    # Follow the landing ahead of the eyes. The observer is free to override
    # this central gaze through the entire parabola.
    focus=gate(f,1268.,1270.5)*(1-gate(f,1494.,1515.))
    # Look into the first upward impulse. Turn to acquire the next snow lip
    # just before vertical velocity reaches zero and lead it down to contact.
    lookkeys=((1269,7),(1276,27),(1281,22),(1287,5),(1296,-24),
            (1306,-39),(1311,-36),(1321,-6),(1331,31),(1336,21),
            (1342,-3),(1349,-30),(1361,-48),(1367,-44),
            (1378,-9),(1391,39),(1399,34),(1411,4),(1424,-38),
            (1439,-54),(1449,-57),(1456,-43),(1464,-18),
            (1470,1),(1488,33),(1508,26))
    # Smooth the gaze in continuous time. Do not filter the physical contact
    # points, which must remain registered to the three snow plumes.
    from scipy.ndimage import gaussian_filter1d
    pf=np.arange(1263.,1527.01,.25)
    # Evaluate the same keys for individual-frame requests and long bakes.
    pitchv=keys(pf,lookkeys)
    smoothed=gaussian_filter1d(pitchv,10.85,mode='nearest')
    setc(5,np.deg2rad(np.interp(f,pf,smoothed)+.23*np.sin(.47*f)),focus)
    third=gate(f,1443.,1456.)*(1-gate(f,1480,1491))
    setc(11,k((1443,0),(1458,.07),(1461,.36),(1464,.86),(1468,.71),(1474,.21),(1487,.03)),third)
    setc(8,np.deg2rad(k((1443,18),(1457,14),(1461,32),(1464,52),(1468,43),(1478,47),(1490,55))),third)
    q[idx,19]+=np.exp(-((f-1461.3)/3.71)**2)*.79
    return q
