from pathlib import Path as P
import os
os.chdir(P(__file__).resolve().parent)
s=P('v06a.metal').read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('    float pink=.23+.24*redden+.056*tone+.062*region+.19*warm-.19*load*pad;', '''    // A broad melanin variation and a fine vascular flush are independent.
    // This keeps coloured detail visible in skylight without dark spot noise.
    float wash=.28*region+.134*tone+.045*fleck;
    float pink=.17+.48*redden+wash+.23*warm-.21*load*pad;
    float skinCells=noise(float2(.754*x+.32*z,1.31*z+.387*x-.764*y)+.5*phase);
    float cells2=noise(float2(.887*y+.625*x,.96*y-.838*z+.472*x)-phase*.67);
    float troughs=ramp(.46,.132,.6*skinCells+.4*cells2)*fine;
    float lineStrength=.7+.46*palm+.53*blood;
    crease+=.367*troughs*lineStrength;''')
sub('float3(.462,.277,.202),float3(.447,.169,.146)','float3(.422,.216,.161),float3(.406,.124,.118)')
sub('float3(.077,.095,.12)*pressure+float3(.027,.044,.06)*(palm+load*.70)','float3(.099,.189,.215)*pressure+float3(.033,.058,.072)*(palm+load*.70)')
sub('float3(.097,.029,.008)*vessel','float3(.141,.052,.016)*vessel')
sub('1.+.071*region+.073*tone+.054*fleck+.036*pore','1.+.137*region+.144*tone+.121*fleck+.081*pore')
sub('max(.62,1.-(.038+.128*folds)*crease-.138*rim)','max(.49,1.-(.057+.177*folds)*crease-.192*rim)')
sub('float3(.477,.25,.235),float3(.605,.444,.383)','float3(.429,.212,.194),float3(.66,.48,.416)')
sub('float rough=.485+.05*palm+.053*tone+.041*fleck-.034*blood-.047*pressure;','float rough=.451+.056*palm+.072*tone+.069*fleck-.04*blood-.043*pressure+.062*troughs;')
sub('bump=.047*bump+.067*float3(pore,pore-fleck*.41,skinField(uvw*1.78-7.)*micro);','''bump=.099*bump+.096*float3(pore,pore-fleck*.41,skinField(uvw*1.78-7.)*micro);
    bump+=.054*fine*float3(skinCells-.5,cells2-.5,skinCells-cells2);''')
sub('float3(.842,.897,.956),float3(1.068,1.092,1.157)','float3(.817,.814,.867),float3(1.047,1.066,1.113)')
sub('float3(.174,.237,.322),float3(.468,.647,.818)','float3(.152,.198,.248),float3(.456,.554,.696)')
sub('mappedFill+=flight*snowy*1.03;','mappedFill+=flight*snowy*.761;')
sub('float3(.812,.868,.973),ice','float3(.785,.879,.991),ice')
sub('        env=mappedFill;','''        if(q.scene==3||q.scene==1){
            mappedFill*=float3(.844,1.094,1.34);
            L*=float3(.892,.98,1.093);
        }
        env=mappedFill;''')
sub('float3(.143,.072,.045)','float3(.106,.047,.028)')
sub('float3(.179,.106,.077)','float3(.153,.079,.058)')
sub('(.439+.287*nail)','(.372+.341*nail)')
sub('light=col;','''if(m==55&&q.scene==0&&gapToSnow<.17){
            float press=win(q.f,3031.,3040.,3228.,3236.);
            float catchIce=rim*win(q.f,2105.,2108.,2264.,2277.);
            float contact=max(press,catchIce*.55)*ramp(.061,.017,gapToSnow);
            col*=mix(float3(1.),float3(.695,.735,.831),contact);
        }
        return col;''')
s=s[:s.index('    if(m==55&&q.scene==0&&gapToSnow<.17){\n        float press')] +s[s.index('    float3 col=base*(env*ao+L*vis*lambert)'):]
P('v06b.metal').write_text(s)
