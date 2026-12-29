from pathlib import Path
s=Path('v06f.metal').read_text()
def rp(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rp('SkinLobes skinMaterial(float3 u,float mmpp,float4 hand){','''// Slight local lightening over tense subcutaneous extensor tendons, with
// softer, shallow grooves either side. Kept narrower than a metacarpal.
float extensorTint(float dx,float radius){
    float h=dx/radius;
    return skinBand(h,.86)-.45*skinBand(abs(h)-1.32,.78);
}
SkinLobes skinMaterial(float3 u,float mmpp,float4 hand){''')
rp('        vessel*=ramp(3.7,16.8,y)*ramp(-8.,12.,z)*ramp(73.,51.,z)*(.72+.35*curl);','''        vessel*=ramp(3.7,16.8,y)*ramp(-8.,12.,z)*ramp(73.,51.,z)*(.72+.35*curl);
        // Extensors share a narrow channel at the wrist. Follow the fan of
        // metacarpals without imposing perfectly straight or parallel lines.
        float t=ramp(-14.,106.,z);
        float arch=ramp(-4.,11.,y)*ramp(-15.,14.,z)*ramp(89.,69.,z);
        float fan=x+1.18*sin(.061*z)+.57*phase;
        float e0=extensorTint(fan+mix(12.,37.,t),4.7);
        float e1=extensorTint(fan+mix(3.,11.,t),4.1);
        float e2=extensorTint(fan-mix(5.,14.,t),4.3);
        float e3=extensorTint(fan-mix(15.,39.,t),4.5);
        relief+=(.91*e0+e1+.90*e2+.61*e3)*arch*(.46+.31*curl);
        float snuff=x+31.6+.32*z+.84*sin(z*.157)+.54*phase;
        float alongThumb=ramp(-15.,18.,z)*ramp(76.,51.,z)*ramp(-9.,5.,y);
        relief+=alongThumb*(.52*extensorTint(snuff,5.11)-.32*skinBand(snuff-7.,5.7));
        vessel+=.31*skinBand(snuff-4.7,2.48)*alongThumb;
        // The soft mounds of the palm bend around the central hollow.
        float hollow=skinBand(x-4.-.16*z,14.8)*skinBand(z-47.,20.);
        relief+=palm*(.21*thenar+.13*heel-.51*hollow);
        float thumbBase=z-52.-.43*(x+54.)-.009*sq(x+54.)+phase;
        float saddle=ramp(-28.,-51.,x)*ramp(-72.,-61.,x)*ramp(7.,-3.,y);
        crease+=saddle*(.44+.37*curl)*(skinCrease(thumbBase,.56)+.41*skinCrease(thumbBase-3.4+.125*(x+54.),.47));
        redden+=saddle*(.25+.31*curl)*skinBand(thumbBase,12.);
''')
rp('float3(.141,.155,.147)*relief;', 'float3(.175,.191,.19)*relief;')
rp('float ridge=skinCrease(z-k-.022*v*v-1.45+.52*phase,.41);','float ridge=skinCrease(z-k-.022*v*v-1.45+.52*phase,.52);')
rp('(.55*crown+.54*ridge+.52*skinCrease(ta,.52)+.34*skinCrease(tb,.49))*(1.-.48*curl);','(.71*crown+.61*ridge+.59*skinCrease(ta,.52)+.42*skinCrease(tb,.49))*(1.-.39*curl);')
rp('float lineStrength=.7+.46*palm+.53*blood;', 'float lineStrength=.68+.48*palm+.71*blood;')
rp('float rough=.435+.049*palm+.078*tone+.081*fleck-.039*blood-.031*pressure+.062*troughs+.025*crease;', 'float rough=.435+.049*palm+.078*tone+.081*fleck-.039*blood-.031*pressure+.062*troughs+.025*crease-.032*relief;')
Path('v06g.metal').write_text(s)
