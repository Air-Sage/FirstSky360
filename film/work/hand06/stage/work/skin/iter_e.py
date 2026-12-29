from pathlib import Path
s=Path('v06d.metal').read_text()
for a,b in [
 ('float3 d=normalize(float3(-3.,1.,27.));','float3 d=normalize(float3(-8.13,-1.08,23.86));'),
 ('float3 b=float3(-66.,-19.,78.);','float3 b=float3(-68.24,-18.9,79.35);'),
 ('float3 t=normalize(float3(-.9,.30,-.16));','float3 t=normalize(float3(-.881,.271,-.387));'),
 ('float3 np=u-float3(-73.24,-17.64,94.88);','float3 np=u-float3(-80.21,-18.84,91.90);'),
 ('nx=dot(np,l)/5.85;','nx=dot(np,float3(.211,.959,.191))/5.58;'),
 ('nz=dot(np,float3(-.321,.045,.946))/7.16;','nz=dot(np,float3(-.423,-.087,.902))/7.12;'),
 ('float y=0.;','float y=0.;'),
 ('.506*troughs*lineStrength','.432*troughs*lineStrength'),
 ('float sunPath=.14+.86*(q.scene==0?1.-inside:1.)','float sunPath=.14+.86*(q.scene==0?1.-inside:1.)'),
 ('base*=1.+.15*region+.181*tone+.147*fleck+.101*pore;', 'base*=1.+.151*region+.17*tone+.139*fleck+.092*pore;')
 ]:
 if a!=b:
  assert s.count(a)==1,a
  s=s.replace(a,b)
s=s.replace('}\n\n\nfloat3 performer','}\n\nfloat3 performer')
Path('v06e.metal').write_text(s)
