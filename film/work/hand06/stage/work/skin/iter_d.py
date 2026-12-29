from pathlib import Path
s=Path("v06c.metal").read_text()
def rp(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
rp('    return skinBand(d,w)+.27*skinBand(d-1.91,w*.71)+.18*skinBand(d+2.53,w*.68);','''    // One soft ridge next to the principal fold, then two fading skin lines.
    return .95*skinBand(d,w)-.23*skinBand(d+w*1.66,w*1.28)
           +.26*skinBand(d-1.91,w*.71)+.14*skinBand(d+2.53,w*.68);''')
rp('float crease=0.,vessel=0.,pressure=0.,blood=0.,redden=0.,pad=0.;','float crease=0.,vessel=0.,pressure=0.,blood=0.,redden=0.,pad=0.,relief=0.;')
rp('float phase=.71*tone+.268*fleck+.24*sin(.43*x+.31*z+.09*y);','float phase=.93*tone+.318*fleck+.26*sin(.43*x+.31*z+.09*y);')
rp('1.22*life+1.08*upper+1.13*middle+.58*wrist+.35*ridge','1.06*life+.91*upper+.91*middle+.58*wrist+.39*ridge')
rp('        redden+=palm*(.16+.47*thenar+.41*heel+.38*heads)*ramp(-4.,16.,z);','''        redden+=palm*(.16+.58*thenar+.51*heel+.51*heads)*ramp(-4.,16.,z);
        relief+=palm*(.45*thenar+.21*heel+.31*heads)*ramp(-1.,13.,z);''')
rp('        pressure=dorsal*head*(.22+.78*curl);','''        pressure=dorsal*head*(.19+.87*curl);''')
rp('        redden+=metacarpal*(.27+.57*dorsal)+across*.49*joint+.42*pad-.62*pressure-tension-.135*dorsal*tendon;', '''        float dorsalRoot=dorsal*ramp(48.,60.,z)*ramp(rad*1.15,rad*.63,dd);
        float channel=skinBand(abs(v+.46*phase)-6.8,3.1)*skinBand(z-k+1.5,13.);
        relief+=dorsalRoot*(.32*tendon+.52*head-.36*channel)*(.71+.51*curl);
        redden+=metacarpal*(.27+.68*dorsal)+across*.54*joint+.46*pad-.62*pressure-tension-.157*dorsalRoot*tendon;''')
rp('float wash=.28*region+.134*tone+.045*fleck;', 'float wash=.30*region+.17*tone+.076*fleck;')
rp('float pink=.17+.423*redden+wash+.21*warm-.21*load*pad;', 'float pink=.181+.461*redden+wash+.27*warm-.21*load*pad;')
rp('    crease+=.367*troughs*lineStrength;', '    crease=crease*(.94+.31*tone+.23*fleck)+.506*troughs*lineStrength;')
rp('float3(.429,.232,.168),float3(.405,.14,.129)','float3(.439,.236,.162),float3(.428,.144,.121)')
rp('    base*=1.+float3(.099,.189,.215)*pressure+float3(.033,.058,.072)*(palm+load*.70);','''    base*=1.+float3(.118,.201,.238)*pressure+float3(.061,.074,.084)*(palm+load*.70);
    base*=1.+float3(.141,.155,.147)*relief;''')
rp('    base*=1.-float3(.141,.052,.016)*vessel;', '    base*=1.-float3(.176,.072,.026)*vessel;')
rp('    base*=1.+.137*region+.144*tone+.121*fleck+.081*pore;', '    base*=1.+.15*region+.181*tone+.147*fleck+.101*pore;')
rp('    base*=max(.49,1.-(.057+.177*folds)*crease-.192*rim);','''    base*=max(float3(.47),1.-(.064+.185*folds)*crease*float3(.89,1.07,1.13)-.176*rim);''')
rp('    float rough=.451+.056*palm+.072*tone+.069*fleck-.04*blood-.043*pressure+.062*troughs;', '    float rough=.435+.049*palm+.078*tone+.081*fleck-.039*blood-.031*pressure+.062*troughs+.025*crease;')
rp('    bump=.099*bump+.096*float3(', '    bump=.108*bump+.116*float3(')
rp('    bump+=.054*fine*', '    bump+=.071*fine*')
rp('        float3 snowy=mix(float3(.152,.198,.248),float3(.456,.554,.696),skyWeight);\n        mappedFill+=flight*snowy*.898;', '''        // The sun lights the cloud cap, which acts as a large soft source.
        // Its falloff leaves the curled fingertips legible in the shadow.
        float cloudKey=saturate(.49+.51*dot(macro,safeunit(.48*sun+.72*UP-.16*d)));
        float3 snowy=mix(float3(.212,.259,.309),float3(.97,1.09,1.212),cloudKey*cloudKey);
        mappedFill+=flight*snowy;
        float exam=q.scene==0?win(q.f,831.,928.,1203.,1261.):0.;
        mappedFill+=exam*mix(float3(.049,.061,.072),float3(.141,.155,.171),cloudKey);''')
rp('float3 ambientOcclusion=ao+(1.-ao)*skinScatter*float3(.106,.047,.028);','float3 ambientOcclusion=ao+(1.-ao)*skinScatter*float3(.159,.085,.052);')
rp('float sunPath=.14+.86*(1.-inside)*(1.-insideIce)*(.22+.78*day);','float sunPath=.14+.86*(q.scene==0?1.-inside:1.)*(1.-insideIce)*(.22+.78*day);')
rp('(.372+.341*nail)','(.40+.311*nail)')
Path('v06d.metal').write_text(s)
