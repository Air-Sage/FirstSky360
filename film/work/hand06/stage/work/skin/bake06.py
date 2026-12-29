from pathlib import Path as P
import sys,numpy as np,os
sys.path.insert(0,'src')
from hand06.rig import Hand,normals
h=Hand()
pose=P('work/skin/assets/wardrobe')
if pose.is_symlink():
 old=pose.resolve()
 assert old==P('../../../assets/wardrobe').resolve()
 pose.unlink()
 pose.mkdir()
 for f in old.iterdir():
  if f.name!='hands.bin':(pose/f.name).symlink_to(os.path.relpath(f,pose))
assert not pose.is_symlink()
target=pose/'hands.bin'
assert not target.is_symlink()
steps=14
with target.open('wb')as fd:
 np.array([len(h.rest),len(h.t2),steps,1],'<u4').tofile(fd)
 h.t2.astype('<u4').tofile(fd)
 h.rest.astype('<f4').tofile(fd)
 for s in [0,1]:
  for c in np.linspace(0,1,steps+1):
   p=h.pose(c,s)
   n=normals(p,h.t2)
   np.hstack([p*.001,n]).astype('<f4').tofile(fd)
 np.c_[h.nail,h.warm].astype('<f4').tofile(fd)
print(target,target.stat().st_size)
os.chdir('work/skin')
s=P('../../../../cloud05/stage/src/body.hpp').read_text()
s=s.replace('std::vector<Pose> poses;','std::vector<Pose> poses;std::vector<std::array<float,2>> probes;')
a=s.index('                // The silhouette of a closed hand')
b=s.index('        static const Cache data;',a)
s=s[:a]+'''                probes.resize(count);
                inp.read(reinterpret_cast<char*>(probes.data()),probes.size()*8);
            }
        };
'''+s[b:]
a=s.index('            if(side>0.f&&f>2970.f&&')
b=s.index('            P p=place(x);',a)
s=s[:a]+s[b:]
s=s.replace('v.push_back({at,skinNormal,u.x,u.z,55,u.y});','''U sca=U(round(127*data.probes[i][0]))+128*U(round(15*sat(closure)))+2048*U(round(7*sat(grip)))+16384*U(round(7*data.probes[i][1]));
            v.push_back({at,skinNormal,u.x,u.z,55.f+float(sca)*(1.f/262144.f),u.y});''')
P('src/body.hpp').write_text(s)
s=P('../../../../cloud05/stage/src/m_0base.metal').read_text()
s=s.replace('struct Surface{','#define HAND_ATTRIBUTES 1\nstruct Surface{').replace('float distance,aux;int mat;};','float distance,aux;int mat;float4 hand;};')
s=s.replace('Surface unpack(','''float4 testA(float x){
    uint e=uint(clamp((x-55.f)*262144.f,0.f,131071.f));
    return float4(e&127u,(e>>7)&15u,(e>>11)&7u,e>>14)/float4(127,15,7,7);
}
Surface unpack(''')
s=s.replace('    return {ro+rd*h.distance,sn,N,uv.xy,h.distance,uv.z,int(a.mat+.5)};', '''    float4 out=(1.-h.bary.x-h.bary.y)*testA(a.mat)+h.bary.x*testA(b.mat)+h.bary.y*testA(c.mat);
    return {ro+rd*h.distance,sn,N,uv.xy,h.distance,uv.z,int(a.mat+.5),out};''')
P('src/m_0base.metal').write_text(s)
