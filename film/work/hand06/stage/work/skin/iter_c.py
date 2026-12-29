from pathlib import Path as P
import os
os.chdir(P(__file__).resolve().parent)
s=P('v06b.metal').read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
a=s.index('        float cx=float4(')
b=s.index('        float rad=',a)
s=s[:a]+'''#ifdef HAND_ATTRIBUTES
        // Rest-space locations agree with the 06 rig's metacarpal centres
        // and proximal, middle and distal phalanx lengths.
        float cx=float4(-34.,-10.55,12.2,33.32)[j];
        float cy=float4(3.8,5.55,3.,-1.9)[j];
        float k=float4(82.7,86.2,82.2,73.8)[j];
        float b=k+float4(42.1,45.4,43.8,36.8)[j];
        float h=b+float4(25.7,29.4,26.1,19.4)[j];
        float tip=h+float4(22.8,23.4,22.4,19.65)[j];
#else
'''+s[a:b]+'''#endif
'''+s[b:]
a=s.index('        nx=(v+.052')
b=s.index('        mask=dorsal;',a)
s=s[:a]+'''#ifdef HAND_ATTRIBUTES
        nx=(x-float4(-34.37,-10.82,12.36,34.55)[j])/float4(5.02,4.93,4.97,4.16)[j];
        nz=(z-float4(166.16,177.2,167.66,142.9)[j])/float4(4.91,5.18,5.16,4.42)[j];
#else
'''+s[a:b]+'''#endif
'''+s[b:]
a=s.index('        float3 d=normalize(float3(-6.')
b=s.index('        mask=ramp(.5,6.,depth);',a)
s=s[:a]+'''#ifdef HAND_ATTRIBUTES
        float3 d=normalize(float3(-3.,1.,27.));
        float3 b=float3(-66.,-19.,78.);
        float3 t=normalize(float3(-.9,.30,-.16));
        t=normalize(t-d*dot(t,d));
        float3 l=normalize(cross(t,d));
        float h=dot(u-b,d),side=dot(u-b,l),depth=dot(u-b,t);
        float3 np=u-float3(-73.24,-17.64,94.88);
        nx=dot(np,l)/5.85;
        nz=dot(np,float3(-.321,.045,.946))/7.16;
#else
'''+s[a:b]+'''#endif
'''+s[b:]
sub('float3(.422,.216,.161),float3(.406,.124,.118)','float3(.429,.232,.168),float3(.405,.14,.129)')
sub('float pink=.17+.48*redden+wash+.23*warm-.21*load*pad;','float pink=.17+.423*redden+wash+.21*warm-.21*load*pad;')
sub('float3(.429,.212,.194),float3(.66,.48,.416)','float3(.443,.218,.204),float3(.682,.527,.474)')
sub('float white=ramp(.715,.902,nz+.096*nx*nx);','float white=ramp(.763,.962,nz+.082*nx*nx);')
sub('float3(.817,.814,.867),float3(1.047,1.066,1.113)','float3(.858,.838,.879),float3(1.047,1.066,1.113)')
sub('mappedFill+=flight*snowy*.761;','mappedFill+=flight*snowy*.898;')
sub('float3(.844,1.094,1.34)','float3(.827,1.11,1.42)')
sub('float3(.174','.dummy') if 'float3(.174' in s else None
P('v06c.metal').write_text(s)
