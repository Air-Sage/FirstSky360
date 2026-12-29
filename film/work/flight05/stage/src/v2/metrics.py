from pathlib import Path
import sys,os,numpy as np
os.chdir(Path(__file__).resolve().parents[2])
names=['暗舱','出舱','步行','握拳','连跃','爬升','失速','翻落','山体','手撑','起身','抵地','爆发','上升','云后','草原','海岸','贴海','峡谷','云顶','轨道']
ranges=[0,70,249,893,1265,1478,1740,1849,1929,2047,2245,2940,3225,3262,3473,3542,3793,3897,4050,4590,4719,4881]
for what in sys.argv[1:]:
 a=np.loadtxt(f'work/testlook/{what}.csv',delimiter=',')
 for name,start,end in zip(names,ranges,ranges[1:]):
  c=a[(a[:,0]>=start)&(a[:,0]<end)]
  if not len(c):continue
  v=np.mean(c[:,1:],0).reshape(2,8)
  print(name, start, ' / '.join(' '.join('%d'%round(n) for n in [*q[:3][::-1],q[3],q[5],q[-1]]) for q in v))

