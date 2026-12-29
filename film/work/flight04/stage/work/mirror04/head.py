"""04 demonstration only. The headset owner always controls their own gaze."""
from pathlib import Path as P
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import numpy as np
import json
fps=24000./1001.
k=[
# Look into the ship before turning to the snow. Give dialogue room at centre.
(0,0,0),(30,0,0),(51,8,4),(81,48,10),(118,126,0),(144,164,-4),(158,165,-4),(199,82,-11),(236,9,-37),(260,0,-72),(272,-2,-73),(316,-19,-21),(349,-28,1),(362,-27,3),(420,-2,0),
(455,0,-1),(545,1,-.4),(625,-2,-1),(700,-1,1),(783,1,0),(841,1,-1),(888,-2,.2),(975,-1,-2),(1018,0,-.8),(1095,0,0),
# Three jumps. Follow their landings, keep the flat horizon in the picture.
(1145,9,-14),(1166,10,-13),(1212,2,1),(1248,0,1),(1269,0,-2),(1296,-4,-5),(1315,-2,-2),(1322,1,0),(1349,9,-3),(1360,8,-4),(1377,0,1),(1407,-5,-2),(1424,-2,-2),(1442,0,-4),(1460,0,0),(1499,0,2),
# A look towards the wing, then track the cloud floor as we lose lift.
(1555,4,-2),(1612,22,-7),(1640,24,-8),(1696,3,2),(1738,1,0),(1762,-4,-1),(1802,-19,-20),(1818,-20,-22),(1842,-12,-12),(1870,-1,-3),(1898,0,.5),(1928,0,0),
(1949,0,0),(1998,.5,-1),(2025,3,-3),(2067,6,-1),(2108,7,0),(2175,3,-2),(2235,-3,-2),(2312,-3,-4),(2365,0,0),
(2423,-2,-1),(2476,1,1),(2554,3,0),(2621,0,1),(2708,-3,-1),(2770,-1,0),(2840,2,1),(2919,0,0),
# Keep F3343 centred. Never look backwards through the pressure front.
(2960,3,-1),(3001,7,-5),(3055,9,-7),(3106,5,-4),(3182,1,0),(3225,0,0),(3247,1,1),(3275,11,-5),(3296,15,-7),(3315,5,-3),(3332,0,0),(3354,0,0),(3387,-13,-5),(3414,-18,-7),(3466,-1,-2),(3517,2,-2),(3542,0,0),
# Track the herd, then the ripples next to the hands before the skimming burst.
(3580,4,-3),(3617,27,-4),(3654,48,-5),(3677,45,-5),(3710,15,-3),(3740,0,0),(3775,0,0),(3814,-14,-3),(3843,-22,-6),(3877,-7,-4),(3905,3,-3),(3933,28,-7),(3944,31,-8),(3976,3,-2),(3996,0,-.8),(4016,0,-1),(4045,3,-1),(4050,1,0),
# Follow the bend once, anticipate the exit of the arch, leave space above Earth.
(4100,-2,1),(4152,-9,3),(4197,-14,4),(4250,1,1),(4322,7,-3),(4365,6,-1),(4402,2,1),(4443,0,0),(4526,0,0),(4569,-1,0),(4612,1,-4),(4645,12,-16),(4662,11,-16),(4696,0,-1),(4716,0,-1),(4740,0,-2),(4776,-21,-9),(4793,-23,-10),(4820,-10,-6),(4841,-1,-1),(4852,0,0),(4880,0,0)]
q=np.array(k,dtype='d');assert np.min(np.diff(q[:,0]))>0
track=gaussian_filter1d(PchipInterpolator(q[:,0],q[:,1:],axis=0)(np.arange(4881)),2.8,axis=0,mode='nearest')
assert np.isfinite(track).all()
with open('head.tsv','w') as out:
 for i,(y,p) in enumerate(track):out.write(f'{i}\t{y:.5f}\t{p:.5f}\n')
for a,b in [(0,4881),(1248,1471),(3328,3355),(3983,4009),(4691,4719),(4848,4881)]:
 print(a,b, np.abs(track[a:b]).max(axis=0).round(2),round(np.max(np.linalg.norm(np.diff(track[a:b],axis=0),axis=1)*fps),2))
