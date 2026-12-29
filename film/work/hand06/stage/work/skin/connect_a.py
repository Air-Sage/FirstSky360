from pathlib import Path as P
import json,sys,os,subprocess as sp
os.chdir(P(__file__).resolve().parent)
s=P('base/m_4body.metal').read_text()
s=P('dermis.metal').read_text()+'\n'+s[s.index('float3 performer('):]
s=s.replace('    float fresnel=.018;','''    float fresnel=.018;
    float nail=0.,skinScatter=0.;
    float3 tissue=0.;''')
s=s.replace('        SkinLobes skin=skinMaterial(float3(uv.x,s.aux,uv.y),p.w/(dist*5760.),q.fist);','''        float4 hand=skinControls(s,q);
        float mmpp=(dist*6283.185/p.w)*(1.+1.2*grazing);
        SkinLobes skin=skinMaterial(float3(uv.x,s.aux,uv.y),mmpp,hand);
        nail=skin.nail;
        skinScatter=(1.-.51*nail)*(1.-.18*hand.z);''')
s=s.replace('float grains=ramp(.579,.832,seed)*ramp(.391,.78,noise(frostUV*.151));','float grains=ramp(.679,.882,seed)*ramp(.49,.85,noise(frostUV*.151));')
s=s.replace('base=mix(base,float3(.612,.736,.832),wet*grains*.73);','base=mix(base,float3(.612,.736,.832),wet*grains*.49);')
s=s.replace('''        n=safeunit(n+skin.bump);
        // Thin areas take on a warm transmission tint against the snow and sun.
        float back=saturate(dot(sun,d));
        float trans=pow(back,4.)*grazing;
        light+=float3(.153,.029,.012)*trans;
''','''        n=safeunit(n+skin.bump-n*dot(n,skin.bump));
''')
a=s.index('    if(m==55){\n        // A thin')
b=s.index('    }else if(m==53){',a)
s=s[:a]+'''    if(m==55 || m==56){
        // Preserve the shape of the knuckles. Keep the fine surface normal
        // for reflections only; skin receives a much wider diffuse lobe.
        float nl=dot(s.N,sun);
        float3 U=safeunit(cross(sun,UP)),B=cross(U,sun);
        float cone=q.scene>=4 ? mix(.063,.022,ramp(4500.,35400.,q.y)) : .114;
        float covered=0.,bounce=0.;
        if(nl>-.27){
            for(int j=0;j<6;j++){
                float a=2.399963*float(j);
                float2 k=float2(cos(a),sin(a))*cone*sqrt(float(j)*.2);
                Hit h=intersectScene(actor,origin,safeunit(sun+U*k.x+B*k.y),.00041,3.4);
                if(h.distance<3.4){
                    covered+=1.;
                    bounce+=exp(-h.distance*110.);
                }
            }
            vis=saturate(1.-covered*(1./6.));
            tissue+=skinScatter*float3(.036,.012,.007)*(bounce/6.)*ramp(-.19,.52,nl);
        }else vis=0.;
        // A second ray starts just inside the surface. Only thin, backlit
        // patches transmit a warm glow. A folded fist or cuff stops this ray.
        float back=ramp(.04,.74,dot(d,sun))*ramp(.04,-.53,nl);
        if(back>.002){
            float3 start=x-ng*.00017;
            Hit exitSkin=intersectScene(actor,start,sun,.000027,.032);
            if(exitSkin.distance<.032 && !blocked(actor,start+sun*exitSkin.distance,sun,.36,.00046)){
                float mm=max(.14,exitSkin.distance*1.e3);
                float3 scatter=exp(-mm*float3(.246,.59,.89));
                tissue+=skinScatter*back*float3(.256,.097,.047)*scatter;
            }
        }
''' +s[b:]
s=s.replace('ao=m==55?aoFactor(origin,n,actor,.082,11)','ao=(m==55||m==56)?aoFactor(origin,s.N,actor,.069,15)')
a=s.index('    if(m==55||m==56){',s.index('    float lambert='))
b=s.index('    if(m==53){',a)
s=s[:a]+'''    if(m==55||m==56){
        // Broad sky fill and snow bounce stay coupled to the scene. The
        // flight sees a larger solid angle of illuminated cloud from below.
        float3 macro=s.N;
        float skyWeight=ramp(-.69,.88,macro.y);
        float flight=q.scene==0?ramp(26.,568.,eye.y-surfaceY)*win(q.f,1270.,1492.,1860.,1952.):0.;
        float ice=q.scene==0?win(q.f,1978.,2077.,3251.,3295.):0.;
        float insideIce=q.scene==0?win(q.f,1951.,1953.,1957.,1958.):0.;
        float3 mappedFill=env*mix(float3(.842,.897,.956),float3(1.068,1.092,1.157),skyWeight);
        float3 snowy=mix(float3(.174,.237,.322),float3(.468,.647,.818),skyWeight);
        mappedFill+=flight*snowy*1.03;
        mappedFill*=mix(float3(1.),float3(.812,.868,.973),ice);
        env=mappedFill;
        L*=mix(float3(1.),float3(.79,.838,.95),ice);
        if(q.scene>=4){
            float outside=ramp(5500.,39500.,q.y);
            env+=float3(.023,.029,.046)*outside;
            L*=mix(float3(1.),float3(.718,.776,.859),outside);
        }
        float nl=dot(macro,sun);
        float3 wrap=skinScatter*float3(.179,.106,.077);
        float3 diffuse=saturate((nl+wrap)/(1.+wrap));
        float3 ambientOcclusion=ao+(1.-ao)*skinScatter*float3(.143,.072,.045);
        float3 col=base*(env*ambientOcclusion+L*vis*diffuse)+velvet*ao;
        float sunPath=.14+.86*(1.-inside)*(1.-insideIce)*(.22+.78*day);
        col+=tissue*L*sunPath*(.37+.63*ao);
        float dry=shine(n,sun,-d,rough,ks);
        float broad=shine(macro,sun,-d,min(.74,rough+.142),ks);
        col+=L*vis*min(1.41f,mix(broad,dry,.52+.31*nail))*(.71+.135*nail);
        float3 reflected=reflect(d,safeunit(mix(n,macro,.44)));
        float3 dome=mix(float3(.11,.137,.159),float3(.417,.534,.644),ramp(-.74,.64,reflected.y));
        if(q.scene<5){
            float2 lookup=pano(reflected);lookup.x+=.09985-q.az/TWO;
            float3 sampleSky=min(float3(1.86),float3(a.env.sample(planetS,lookup,q.scene==0?0:1,level(4.1+rough*5.2)).rgb));
            dome=mix(dome,mix(float3(dot(sampleSky,LUMA)),sampleSky,.38),.235+.224*nail);
        }else dome*=float3(.49,.61,.744);
        float fr=ks+(.181+.083*nail-ks)*grazing;
        col+=dome*fr*ao*(.439+.287*nail)*(.36+.64*day)*(1.-.57*insideIce);
        light=col;
    }
''' +s[b:]
s=s.replace('''        ao*=1.-.43*contact;
        base*=mix(float3(1.),float3(.879,.952,.994),contact);
    }
    float3 col=''','''        light*=mix(float3(1.),float3(.695,.735,.831),contact);
    }
    if(m==55||m==56)return light;
    float3 col=''')
assert 'surfaceY' in s and 'if(m==55||m==56)return light;' in s
P('trial.metal').write_text(s)
