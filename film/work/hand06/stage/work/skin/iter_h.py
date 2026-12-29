from pathlib import Path
s=Path('v06f.metal').read_text()
def rp(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
def span(a,b,new):
    global s
    i=s.index(a);j=s.index(b,i);s=s[:i]+new+s[j:]
rp('float rough,spec,nail;', 'float rough,spec,nail,fuzz;')
rp('SkinLobes skinMaterial(float3 u,float mmpp,float4 hand){','''// A few curved, subpixel hairs on the back of the hand. Integrate their
// width over the footprint so a distant highlight does not pop on or off.
float skinHair(float2 q,float mmpp){
    float2 tile=q/float2(3.3,4.35);
    float2 id=floor(tile);
    float2 p=(fract(tile)-.5)*float2(3.3,4.35);
    float r=hash(id+float2(31.,13.));
    float u=hash(id+float2(-17.,27.));
    float v=hash(id+float2(11.,-19.));
    float h=.48+.89*r;
    p.y+=.86*(v-.5);
    float dx=p.x+1.32*(u-.5)+.31*p.y*(v-.43)+.171*(u-.28)*p.y*p.y;
    float w=max(.096,mmpp*.69);
    float strand=skinBand(dx,w)*ramp(h+.32,h-.39,abs(p.y));
    float root=skinBand(dx,1.25*w)*skinBand(p.y+h,max(w,.27));
    return (.89*strand+.47*root)*(.11/w)*ramp(.19,.61,r)
           *ramp(1.46,1.15,abs(p.x))*ramp(1.21,.59,mmpp);
}
SkinLobes skinMaterial(float3 u,float mmpp,float4 hand){''')
rp('    float nx=12.,nz=-20.,mask=0.;','''    float nx=12.,nz=-20.,mask=0.;
    float back=ramp(-2.5,10.2,y);
    back=max(back,ramp(-31.,-57.,x)*ramp(-15.,-.5,y)*.76);
    float follicle=back*ramp(-19.,4.,z)*ramp(132.,85.,z);''')
span('        float life=skinCrease(', '        float wrist=skinCrease(', '''        // Same primary folds as the displacement field in hand06/detail.py.
        float life=skinCrease(x+3.+.013*sq(z-29.)+.65*phase,.65)*ramp(5.,18.,z)*ramp(73.,56.,z);
        float upper=skinCrease(z-67.+.18*x+.004*x*x+.67*phase,.58)*ramp(-44.,-26.,x);
        float middle=skinCrease(z-52.-.334*x+.64*phase,.68)*ramp(-42.,-29.,x)*ramp(44.,28.,x);
''')
rp('        float thenar=skinBand(x+24.-.167*z,15.)*skinBand(z-24.,24.);','        float thenar=skinBand(x+27.-.189*(z-24.),13.65)*skinBand(z-32.,25.);')
rp('        float heel=skinBand(x-25.+.075*z,12.5)*skinBand(z-32.,26.);','        float heel=skinBand(x-27.-.037*z,12.1)*skinBand(z-37.,25.3);')
span('        float v0=x+11.5', '    }\n    if(z>48.', '''        float hollow=skinBand(x-3.,13.4)*skinBand(z-47.,25.1);
        relief+=palm*(.17*thenar+.12*heel-.34*hollow);
        float u=x-.15*z+.29*phase;
        float v0=u+11.8-2.*sin(.087*z);
        float v1=u+.3-2.*sin(.087*z+1.);
        float v2=u-11.2-2.*sin(.087*z+2.);
        vessel=skinBand(v0,2.1)+.81*skinBand(v1,2.18)+.63*skinBand(v2,2.11);
        vessel*=ramp(3.4,16.2,y)*skinBand(z-23.,24.)*(.6+.32*curl);
        // Match the longitudinal glow of the sculpted extensor tendons.
        float4 xx=float4(-34.,-10.55,12.2,33.32);
        float4 zz=float4(82.7,86.2,82.2,73.8);
        float4 t=saturate((z-5.)/(zz+5.));t=t*t*(3.-2.*t);
        float4 axis=xx*(.655+.345*t)+1.8*(1.-t);
        float4 dx=x-axis+.71*sin(.13*z+float4(0,1,2,3))+.18*phase;
        float4 dy=z-zz+29.;
        float4 e=exp2(-.86*(dx*dx/11.+dy*dy/625.));
        relief+=dot(e,float4(.97,1.,.83,.67))*back*(.29+.23*curl);
        float thumbBase=z-52.-.43*(x+54.)-.009*sq(x+54.)+phase;
        float saddle=ramp(-28.,-51.,x)*ramp(-72.,-61.,x)*ramp(8.,-3.,y);
        crease+=saddle*(.44+.37*curl)*(skinCrease(thumbBase,.56)+.41*skinCrease(thumbBase-3.4+.125*(x+54.),.47));
        redden+=saddle*(.25+.31*curl)*skinBand(thumbBase,12.);
''')
rp('        float ta=z-b+phase+.024*v*v*(1.-2.*dorsal);\n        float tb=z-h+phase+.029*v*v*(1.-2.*dorsal);','''        float arc=.024*v*v+.035*v;
        float ta=z-b+.57*phase+arc*(2.*dorsal-1.);
        float tb=z-h+.56*phase+arc*(2.*dorsal-1.);''')
span('        float crown=skinCrease(', '        blood=metacarpal*', '''        float crown=skinBand(ta+1.3,.66)+.81*skinBand(ta-2.,.63)+.42*skinBand(ta-4.,.53);
        float endFold=skinBand(tb+.9,.57)+.5*skinBand(tb+3.,.49);
        float ridge=skinCrease(z-k-.022*v*v-1.45+.52*phase,.48);
        // The back of a bent knuckle stretches while its inside folds deepen.
        crease+=across*dorsal*(.87*crown+.61*ridge+.76*endFold)*(1.-.41*curl);
        float fold1=skinCrease(ta-.2,.62)+.58*skinBand(ta+3.,.64);
        float fold2=skinCrease(tb-.2,.55);
        crease+=across*(1.-dorsal)*(.93*fold1+.82*fold2+skinCrease(z-k-9.5+phase-.018*v*v,.66))*(.89+.39*curl);
''')
rp('        mask=dorsal;','        mask=dorsal;back=mix(back,dorsal,ramp(84.,109.,z));')
rp('        crease+=skinCrease(h+phase-.024*side*side,.57)*ramp(12.,4.,abs(side))*(1.-.56*mask);','''        float thumbArc=(x+65.)*(-.406)+(z-77.)*.911-(y+18.)*.08;
        float thumbFold=skinCrease(thumbArc+.61*phase,.65)+.42*skinBand(thumbArc+3.1+.55*phase,.58);
        crease+=thumbFold*ramp(12.,4.,abs(side))*(1.-.41*mask);
        back=mix(back,mask,ramp(55.,81.,z));''')
rp('    float3 bed=mix(','''    // Dorsal skin sees more sun than the palm. Its tiny, uneven follicles
    // give the grazing sheen a direction without dirtying the palmar pads.
    float hair=0.,pits=0.;
    if(follicle>.001){
        float2 q=float2(x+.371*y+.098*z,z-.16*y);
        hair=skinHair(q+.29*region,mmpp)*follicle;
        float granular=noise(q*1.147+.22*phase);
        pits=ramp(.322,.077,granular)*fine*follicle;
    }
    base*=1.-back*float3(.067,.112,.163);
    base*=1.+back*(.055*tone+.056*fleck+.04*pore)-.157*pits-.441*hair;
    float3 bed=mix(''')
rp('    rough=mix(rough,.314', '    rough+=.025*back+.049*pits+.061*hair-.018*relief;\n    rough=mix(rough,.314')
rp('    return {base,bump*(1.-.73*nail),clamp(rough,.265,.61),mix(.028,.041,nail),nail};','''    float fuzz=follicle*(.64+.27*sheen)+1.99*hair+.28*pits;
    return {base,bump*(1.-.73*nail),clamp(rough,.265,.61),mix(.028,.041,nail),nail,fuzz};''')
rp('        nail=skin.nail;','''        nail=skin.nail;
        velvet+=float3(.019,.014,.009)*day*skin.fuzz*grazing;''')
Path("v06h.metal").write_text(s)
