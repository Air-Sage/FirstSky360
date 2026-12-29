"""Export the 04 white-model track in the same 4881 frame clock as the feature.
This is a creative reconstruction. Locally repositioned terrain must be unwrapped
before speed estimation. At high altitude Z is a ground arc, Y is altitude.
"""
from pathlib import Path
import json,sys,csv,math
import numpy as np
BASE=Path(__file__).resolve().parents[2]
OUT=BASE.parents[2]/'delivery'/'05_翻身掠地'
FPS=24000/1001
m=BASE/'work'
cut=[3542,3793,4050,4590]
R=6371000.
q=np.fromfile(m/'path.bin','<f4').reshape(-1,24).astype('d')
t=np.fromfile(m/'base03.bin','<f4').reshape(-1,24).astype('d')
assert q.shape==t.shape==(9762,24)
assert np.all(np.isfinite(q)) and np.max(np.abs(q[:,3]-np.arange(9762)*.5))==0
q[3264:7084,2]+=900
Q=q[::2].copy();T=t[::2].copy()
def deltas(arr,axes,skip=cut):
    res=[]
    for a,b in zip([0]+skip,skip+[len(arr)]):res.append(np.gradient(arr[a:b,axes],axis=0)*FPS)
    return np.vstack(res)
def derive(a,orbital):
    model=a.copy()
    p=model[:,:3]
    if orbital:
        u=p[4590:]
        az=u[:,2].copy()/R
        u[:,1],u[:,2]=(R+u[:,1])*np.cos(az)-R,(R+u[:,1])*np.sin(az)
    edits=cut if orbital else cut+[4719]
    seg=np.linalg.norm(np.diff(p,axis=0),axis=1);seg[np.asarray(edits)-1]=0
    dist=np.r_[0,seg.cumsum()]
    vel=np.linalg.norm(deltas(p,[0,1,2],edits),axis=1)
    angle=np.degrees(deltas(model,[4,5,6],edits))
    hspeed=np.linalg.norm(deltas(a,[0,2],edits),axis=1)
    yspeed=deltas(a,[1],edits)[:,0]
    return dict(dist=dist,v=vel,angle=angle,hs=hspeed,vs=yspeed)
new=derive(Q,True);old=derive(T,False)
data=json.loads((m/'track_speed.json').read_text())
# The browser imports float32 positions. Its Earth values are independently recomputed above.
assert np.max(np.abs(new['v']-data['speed']))<.03
assert np.max(np.abs(new['dist']-data['distance']))<.07
stages=data['stages']
g=json.loads((m/'score04.json').read_text())['groups']
rows=list(csv.reader((OUT.parent/'FirstFlight_Frames.csv').open(encoding='utf-8-sig')))
assert len(g)==46 and len(stages)==31 and len(rows)==4882
notes={1248:'屈膝准备',1270:'蹬离雪地',1296:'第一跳高点',1321:'第一跳落地',1349:'第二跳高点',1378:'第二跳落地',
       1424:'第三跳高点',1462:'第三跳落地',1470:'转入持续爬升',1823:'前冲收住',1896:'俯冲，看到冰峰',
       1977:'触雪，转入滑行',2256:'双手撑起，抬头',3225:'蹬地升空',3339:'入云',3343:'穿过凝结环',3351:'冲出云隙',
       3542:'换景至草原',3793:'换景至海崖',3908:'水面拉平',3997:'贴水加速',4050:'换景至峡谷',4559:'过岩拱',
       4590:'换景至云顶',4690:'冲出云顶',4719:'由高空过渡到球面，轨迹连续',4818:'向两侧展开手臂',4852:'沿地球弧线前冲'}
notes.update({4686:'离开云顶，开始绕前进方向翻身',4719:'进入地球远景，弧线在右下方',4789:'侧身，地球在右方',4847:'原片弧线连续可测段结束',4852:'镜头越过人物，继续前冲并收臂',4879:'滚转减速',4880:'背朝地球，胸口朝向太空'})
rim={f:d for f,d,_,_ in json.loads((m/'roll05/measured.json').read_text())['observations'] if f<=4847}
coords=['极地局部','草原局部','海崖局部','峡谷局部','地球切向','地球切向']
head=rows[0][:19]+['坐标系','Z的含义','沿地表水平估速(m/s)','垂直估速(m/s)','偏航角速度(°/s)','俯仰角速度(°/s)','侧倾角速度(°/s)','地理切场(不累加跨场距离)','单跳序号','已跃水平位移(m)']
from scipy.interpolate import RegularGridInterpolator
valley=np.load(m/'valley04.npz')
terrain=RegularGridInterpolator((valley['z'],valley['u']),valley['h'])
ag=Q[1264:1471]
land_elevation=terrain(ag[:,[2,0]])
clearance=ag[:,1]-land_elevation
assert min(clearance)>.8
head+=['三跳脚下地形Y(m)','三跳视点垂直离地(m)']
head[0]='片段帧(0起)';head[12]='视点Y或海拔(m)';head[13]='前向Z或地表弧长(m)'
outfile=OUT/'FirstFlight_05_Frames.csv'
short=lambda v:round(float(v),6)
def span(a,b):return float(np.linalg.norm(a[[0,2]]-b[[0,2]]))
jumps=[(1269,1296,1321),(1321,1349,1378),(1378,1424,1462)]
head+=['第一视角翻身角(°)','原片弧线拟合角(°)','翻身依据']
with outfile.open('w',encoding='utf-8-sig',newline='') as fd:
 w=csv.writer(fd);w.writerow(head)
 for i,(v,r) in enumerate(zip(Q,rows[1:])):
    assert int(r[0])==i and int(r[1])==i+70432 and int(r[4])==2002*i
    sc=int(v[7]);z='地表弧长' if i>=4590 else '场内前向坐标'
    stage=next(x for x in stages if i<x['e'])
    group=next(x for x in g if i<x['e'])
    assert stage['f']<=i and group['f']<=i and group['i']==int(r[6])
    jump=['','']
    for j,(start,apex,land) in enumerate(jumps):
        if start<=i<=land:
            jump=[j+1,round(span(Q[start],v),3)];break
    row=r[:5]+[stage['label'],group['i'],group['title'],r[8],notes.get(i,r[9]),sc+1]+list(map(short,[*v[:3],*np.degrees(v[4:7])]))+[data['speed'][i],data['distance'][i],coords[sc],z]+list(map(short,[new['hs'][i],new['vs'][i],*new['angle'][i]]))+['是' if i in cut else '',*jump]
    if 1264<=i<=1470:
        row.extend([short(land_elevation[i-1264]),short(clearance[i-1264])])
    else:row.extend(['',''])
    row+=[round(float(-np.degrees(v[6])),3) if i>=4686 else '',round(rim[i],3) if rim.get(i)!=None else '',('弧线测量拟合' if i in rim else '起转过渡' if i<4719 else '依背朝地球姿态补完') if i>=4686 else '']
    assert len(row)==len(head)
    w.writerow(row)
audit={'coordinates':'Metres, angles in degrees. At and after 4590 Y is altitude and Z is the surface arc. Geographic cuts omitted from all derivatives.','cuts':cut,'jumps':[],'angular':[],'speeds':[]}
assert np.array_equal(Q[1264:1471,1],T[1264:1471,1])
for start,apex,land in jumps:
    core=Q[start:land+1]
    assert np.all(np.diff(core[:,2])>0) and abs(start+np.argmax(core[:,1])-apex)<=1
    d=dict(start=start,apex=apex,land=land,old=round(span(T[start],T[land]),3),new=round(span(Q[start],Q[land]),3),peak=round(core[:,1].max(),3),speed_mps=round(float(max(new['hs'][start:land])),3))
    d.update(clearance_at_peak=short(clearance[apex-1264]),max_clearance=short(clearance[start-1264:land-1263].max()))
    audit['jumps'].append(d)
for l,r in [(1264,1470),(1747,1952),(2070,2358),(2934,3542),(3542,3793),(3793,4050),(4050,4590),(4590,4881)]:
  audit['angular'].append(dict(start=l,end=r,old=np.round(np.abs(old['angle'][l:r]).max(axis=0),3).tolist(),new=np.round(np.abs(new['angle'][l:r]).max(axis=0),3).tolist()))
for i in [1632,1823,1896,1929,2256,3339,3343,3351,3430,3791,3997,4572,4688,4719,4852,4854]:
  audit['speeds'].append(dict(f=i,old=round(float(old['v'][i]),3) if i<4719 else None,new=round(float(new['v'][i]),3),pitch03=round(math.degrees(T[i,5]),3),pitch04=round(math.degrees(Q[i,5]),3)))
for d in audit['jumps']:print(d)
(m/'v05'/'trajectory.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print('Verified',outfile.stat().st_size,'bytes. Independent centre-difference speed error',max(abs(new['v']-data['speed'])))
