from pathlib import Path
p=Path('src/body.hpp');s=p.read_text();Path('work/prev_body.hpp').write_text(s)
s=s.replace('P{0,-.245f,-.213f},P{0,-.233f,-.212f}','P{0,-.255f,-.264f},P{0,-.269f,-.249f}')
s=s.replace('float tail=-len(hip-chest);','float tail=-len(hip-chest);U startTorso=v.size();')
s=s.replace('{at(.049f,-.004f),.232,.136},{at(-.009f,.0f),.247,.153},{at(-.061f,.014f),.236,.166},{at(-.119f,.018f),.215,.168},{at(-.19f,.006f),.195,.151},{at(-.252f,.004f),.178,.139}', '{at(.049f,-.012f),.232,.129},{at(.009f,-.009f),.241,.135},{at(-.009f,-.008f),.247,.141},{at(-.039f,-.002f),.243,.153},{at(-.061f,.006f),.236,.164},{at(-.098f,.013f),.224,.176},{at(-.119f,.018f),.215,.176},{at(-.158f,.026f),.209,.169},{at(-.19f,.043f),.196,.154},{at(-.218f,.041f),.191,.148},{at(-.252f,.026f),.178,.144}')
a=s.index('        // Curved shield.')
b=s.index('        // Raised oval neckline',a)
s=s[:a]+'''        // The emblem is sampled on the suit surface. It remains flush to the chest.
        for(U k=startTorso;k<v.size();k++){
            P rel=v[k].p-chest;
            if(dot(rel,front)>.019f){
                v[k].u=.5f+dot(rel,right)/.332f;
                v[k].v=(-dot(rel,up)-.005f)/.226f;
                v[k].aux=.102f;
            }
        }
'''+s[b:]
s=s.replace('shell(seam,up,(j==2?53:51),.35f,7);','shell(seam,up,51,.35f,7);')
s=s.replace('float s=j/float(n),c=.074f+s*len0;', 'float s=j/float(n),c=.006f+s*len0;')
s=s.replace('float span=.244f+.4f*powf(s,.61f)+.08f*s+.073f*s*sinf(6.27f*travel);','float span=.243f+.438f*powf(s,.674f)+.075f*s+.061f*s*sinf(6.27f*travel);')
s=s.replace('float wave=.029f*sinf(w*16.75f','float wave=.024f*sinf(w*16.75f')
s=s.replace('wave*=.5f+.63f*s;','wave*=sm(.0f,.127f,s)*(.72f+.72f*s);')
s=s.replace('P base=chest+up*.074f-front*(.144f-.078f*w*w);','P base=chest+up*.054f-front*(.133f-.066f*w*w);')
s=s.replace('float d=disp*sinf(alpha)+.035f;', 'float d=disp*sinf(alpha)+.006f;')
s=s.replace('y+=fly*(.104f+.023f*cosf(travel*8.f))*sm(0,.24f,s);','y+=fly*(.134f+.048f*cosf(travel*6.4f))*sm(.047f,.49f,s);')
s=s.replace('P point=base+right*x+axisY*(y+wave*sinf(alpha))-axisZ*(d+wave*cosf(alpha));','''P point=base+right*x+axisY*(y+wave*sinf(alpha))-axisZ*(d+wave*cosf(alpha));
                // Anchor the leading edge into the actual shoulders.
                P pin=chest+right*(w*.239f)+up*(.064f-.024f*w*w)-front*(.102f-.044f*w*w);
                point=lerp(pin,point,sm(.0f,.061f,s));''')
a=s.index('        // Raised crimson pleats')
b=s.index('    void uniform()',a)
s=s[:a]+'''        // Drape from one collarbone to the other. No unattached edges at the beginning of flight.
        U first=v.size();
        int h=21;
        for(int j=0;j<=h;j++)for(int i=0;i<=m;i++){
            float u=i/float(m),r=j/float(h),w=u*2-1;
            P e=v[b+4*(m+1)+i].p;
            float fold=.006f*sinf(w*24.2f)+.0026f*sinf(w*43.f);
            P nape=chest+right*(.219f*w)+up*(.1245f-.017f*w*w+fold)-front*(.026f-.058f*w*w);
            P pt=lerp(nape,e,r)+up*((.019f+.027f*(1-fly))*sinf(PI*r)) - front*(.037f*sinf(PI*r));
            v.push_back({pt,{},u,r*.074f,53,.81f});
        }
        grid(h,m,first);
        for(float k:{-1.f,1.f}){
            U u0=v.size();
            for(int j=0;j<=26;j++)for(int i=0;i<=25;i++){
                float x=i/25.f,y=j/26.f;
                float fold=(
                   .0084f*sinf(x*5.3f*PI-.582f*y)+.0023f*cosf(12.3f*x*PI+.23f)
                   )*(.84f+.31f*cosf(y*PI));
                P p=chest+right*(k*(.084f+.194f*x-.012f*y-.034f*x*y))
                   +up*(.092f*sinf(PI*y)+.043f-.094f*y*y-.051f*x+fold-.018f*sinf(.83f*x*PI)*y)
                   -front*(.131f-.237f*y-.009f*x);
                v.push_back({p,{},x,y*.31f,53,.64});
            }
            grid(26,25,u0);
        }
    }
'''+s[b:]
s=s.replace('.249f+side*.011f','.26f+side*.012f').replace('axisY*(-.139f','axisY*(-.149f')
s=s.replace('float air=fly*sm(.12f,.87f,rise);','float air=fly*sm(.12f,.87f,rise);')
s=s.replace('if(air>0){','''float reachChange=window(3260,3339,3353,3396)+window(4190,4243,4266,4304)+window(4700,4770,4811,4851);
        target+=R*(.044f*reachChange)+axisZ*(-.068f*reachChange)+axisY*(-.033f*reachChange);
        target+=side*axisY*(.031f*sinf(t*2.58f+.782f*side)+.035f*window(3400,3443,3454,3473));
        target+=R*.03f*(sinf(t*1.43f)+.37f*cosf(t*2.22f));
        if(air>0){''')
# Fold hands part way as in the original shot. Remove excessive thumb/forefinger gaps.
s=s.replace('(.063f+.146f*spread)','(.043f+.095f*spread)')
s=s.replace('(.008f+j*.055f)','(.008f+j*.032f)')
p.write_text(s)
p=Path('src/m_4body.metal');s=p.read_text()
s=s.replace('float2 tex=float2(uv.x*circumference,uv.y);','''float2 tex=float2(uv.x*circumference,uv.y);
        float ratio=uv.y<.30?.643+1.18*uv.y:(1.-uv.y)/.70;
        bool patch=s.aux>.10&&s.aux<.107;
        if(patch)tex=float2(.332*uv.x,.226*uv.y);''')
s=s.replace('ks=.056+.131*wd;','ks=.043+.088*wd;')
s=s.replace('fresnel=.039;','''fresnel=.035;
            if(patch&&uv.y>=0.&&uv.y<1.&&abs(uv.x-.5)<.5*ratio){
                float2 tx=float2((322.+213.*uv.x)/960.,(264.+125.*uv.y)/400.);
                float3 crest=a.film.sample(clampS,tx,1,level(.11)).rgb;
                float red=max(0.f,crest.r-crest.g);
                float gold=ramp(.106,.008,red+.01-crest.g*.37);
                float edge=min(.5*ratio-abs(uv.x-.5),uv.y);
                gold*=ramp(.019,.051,edge);
                base=mix(float3(.396,.006,.013),float3(.603,.286,.059),gold);
                base*=.74+dot(crest,LUMA)*2.4;
                rough=.332;ks=.147;fresnel=.069;
            }''')
s=s.replace('float3(.316,.0082,.024)','float3(.229,.0044,.016)').replace('float3(.199,.053,.067)','float3(.14,.03,.039)')
s=s.replace('float3(.591,.326,.211),float3(.558,.231,.15)','float3(.452,.246,.172),float3(.428,.177,.119)').replace('float3(.628,.355,.30)','float3(.50,.279,.233)')
p.write_text(s)

