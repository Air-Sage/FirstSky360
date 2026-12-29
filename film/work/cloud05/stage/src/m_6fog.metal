float density(float3 p,Assets a,float base,float top,float seed){
    float t=(p.y-base)/(top-base);
    float3 uv=(p+float3(237.6*seed,-45.1,356.43*seed))*.000352;
    float4 v=a.vol.sample(tile3,uv);
    float4 m=a.vol.sample(tile3,uv*3.61+float3(.167,.413,.061));
    float weather=.748*v.r+.24*v.b+.119*m.r+.11*v.g-.16*m.g;
    float coverage=.518+.188*ramp(.17,1.,t)+.074*ramp(.285,0.,t);
    coverage-=.011*seed;
    float d=(weather-coverage)*5.4;
    float envelope=ramp(.0,.155,t)*ramp(1.,.59,t);
    if(seed>1.){
        // The viewer hovers inside a gap between clouds. Cumulus towers are seeded at the edge of the gap.
        float3 o=p+float3(176.,0.,263.);
        float rim=length(o.xz);
        float3 warped=o+287.*(v.gar-.5);
        float b1=length((warped-float3(968.,1880.,412.))/float3(924.,1168.,771.));
        float b2=length((warped-float3(-1192.,1758.,631.))/float3(794.,1174.,753.));
        float b3=length((warped-float3(-255.,1779.,-917.))/float3(703.,766.,665.));
        float core=1.-min(min(b1,b2),b3)+.444*(v.b-.5)+.249*(m.r-.5);
        float bank=ramp(1660.,973.,p.y)+ramp(.025,.43,core);
        float hole=ramp(240.,784.,rim)+ramp(2090.,1060.,p.y);
        float lane=ramp(1540.,622.,abs(o.x-.238*o.z))*ramp(-692.,-107.,o.z)*ramp(1450.,2180.,o.y);
        return saturate((d+.093)*.61+bank)*saturate(hole)*(1.-lane)*ramp(.0,.08,t)*ramp(.999,.78,t);
    }
    float3 w=p+float3(228.,58.,176.)*(v.gbr-.5)+61.*(m.agr-.5);
    // Keep cold air broken by irregular towers. From beneath the cloud deck
    // the same lane is visible that the camera will enter a few seconds later.
    float laneX=seed>.3?-56.+.119*(w.z-3160.):44.+.21*(w.z-1086.);
    float gap=abs(w.x-laneX);
    if(seed>.3){
        float bank=abs(w.z-3710.);
        gap=length(float2(gap+.21*(w.y-2473.)*(v.r-.5)+222.*(m.a-.48),.323*bank));
        gap+=175.*(v.b-.5)+137.*(m.r-.52);
    }
    float gate=ramp(seed>.3?414.:69.,seed>.3?1096.:397.,gap+.048*abs(w.z-(seed>.3?3570.:1102.)));
    float lightBand=ramp(.03,.45,t)*ramp(.92,.49,t);
    float push=seed>.3?1.:.721;
    float plate=saturate(d+.033*m.b+.041*(v.a-.5));
    float fine=saturate(.36*d+.41*m.r+.066*v.a-.126);
    return mix(plate,fine,.12)*envelope*(1.-push*(1.-gate)*(1.-(seed>.3?.012:.27)*lightBand));
}
float4 cumulus(float3 ro,float3 rd,float3 sun,float dist,Frame q,Assets a,float2 seed,constant Params& p){
    float sec=q.scene==4?1.:0.;
    float rise=step(3000.f,q.f);
    float base=sec>0.?630.f:rise>.5f?1390.f:983.f;
    float top=sec>0.?3470.f:rise>.5f?4230.f:2380.f;
    float riseToSpace=sec*ramp(4693.,4708.,q.f);
    float distMax=min(dist,6850.f+riseToSpace*min(105000.f,3.39f*ro.y));
    float inv=1.f/copysign(max(abs(rd.y),.000001f),rd.y);
    float y0=(base-ro.y)*inv,y1=(top-ro.y)*inv;
    float enter=max(0.f,min(y0,y1)),leave=min(distMax,max(y0,y1));
    if(enter>=leave)return float4(0.);
    float3 origin=ro-float3(q.t*.91,0.,q.t*1.57);
    float alpha=0.;float3 col=0.;
    float mu=saturate(dot(rd,sun));
    float glow=pow(mu,9.)*.478+pow(mu,86.)*.629;
    // The upper and lower cloud planes can be nearly parallel to the
    // viewing ray. Don't phase-lock depth samples to either intersection.
    // Subdivide in radial distance from the eye, with short near cells.
    // Each cell covers [B*j+A*j^2, B*(j+1)+A*(j+1)^2) metres.
    const float B=8.0f, A=.046f;
    float cell=floor(2.f*enter/(B+sqrt(B*B+4.f*A*enter)));
    float left=enter;
    // The four aperture samples occupy disjoint depth strata. Rotate the
    // strata for successive cells, with a static pixel phase across time.
    float2 pix=floor(seed);
    float scramble=fract(52.982f*fract(dot(pix,float2(.06711056f,.00583715f))));
    float phase=scramble+fract(seed.x);
    float layer=sec>0.?1.47:rise>.5f?.52:.04;
    for(int i=0;i<1600;i++){
        if(left>=leave||alpha>.99975f)break;
        float xi=fract(phase+cell*.38196601125f);
        cell+=1.f;
        float right=min(leave,cell*(B+A*cell));
        float dd=max(0.f,right-left);
        float t=left+dd*xi;
        left=max(left,right);
        float3 pos=origin+t*rd;
        float c=density(pos,a,base,top,layer);
        if(c>.00004f){
            float altitude=saturate((pos.y-base)/(top-base));
            float shade0=density(pos+sun*62.,a,base,top,layer);
            float shade1=density(pos+sun*183.,a,base,top,layer);
            float shade2=density(pos+sun*397.,a,base,top,layer);
            float shade=exp(-3.16*shade0-2.11*shade1-1.68*shade2);
            float3 light=mix(float3(.085,.125,.152),float3(.295,.387,.453),altitude);
            light*=1.-.307*c;
            float edge=(1.-c)*(1.-c);
            float3 silver=float3(1.089,.975,.825)*(shade+.031+glow*.215)*(1.043+.53*edge+glow);
            float3 scatter=mix(light+silver,float3(.267,.407,.498),ramp(1811.,7189.+riseToSpace*11057.,t)*(.642-.17*riseToSpace));
            float weight=(1.-exp(-c*dd*.0081))*(1.-alpha);
            col+=weight*scatter;alpha+=weight;
        }
    }
    return float4(col,alpha);
}
float3 primaryCloud(float3 c,float3 d,float dist,Frame q,Assets a,constant Params& p){
    // A forward cloud plate is placed on a curved atmospheric layer; its contribution fades into 3D vapour.
    if(p.cloud<0||dist<360.)return c;
    // World-space projected cloud light. The pilot turns inside it.
    float3 v=rx(ry(d,.038),.187);
    float eyeH=q.y;
    float3 center=float3(-37.,3250.,3980.);
    v=normalize(v+.000036*(float3(q.x,q.y,q.z)-center));
    // Nonlinear fisheye remap reserving full angular coverage through both poles.
    float y=v.y;
    float phase=win(q.f,3249,3293,3487,3495)*ramp(410.,1760.,eyeH)*ramp(382.,1672.,dist);
    float4 warp=a.vol.sample(tile3,d*.297f+float3(q.t*.013,0.,-.053*q.t));
    float lateral=ramp(.904,-.39,v.z);
    float gate=ramp(-.533,.504,v.z+(warp.g-.5)*.372)*phase;
    if(gate<.0001)return c;
    float2 uv=.5+float2(v.x*.432f/(1.+.17*v.z), -y*.649f*rsqrt(1.+1.057*y*y));
    uv+=(warp.ga-.5)*.066*lateral;
    uv=clamp(uv,float2(.011),float2(.989));
    float3 first=a.skyclip.sample(flatS,uv,0).rgb;
    float3 last=a.skyclip.sample(flatS,uv,1).rgb;
    float3 value=mix(first,last,p.cloud);
    float3 linear=from709(value);
    float3 grad=linear*float3(.892,.984,1.051);
    grad=mix(grad,sqrt(max(float3(.0005),c*grad)),.49*lateral);
    float cap=ramp(-.93,.13,v.y);
    float white=dot(grad,LUMA);
    float3 aerial=mix(grad,sqrt(max(float3(.000001),c*grad)),.178+.067*cap);
    float closer=ramp(3382.,3451.,q.f)*ramp(.11,.814,v.z);
    float cover=mix((.628+.323*cap)*(.78+.22*ramp(.042,.41,white)),1.f,closer);
    // Hide the glassy secondary bubble in the sky source while the
    // three-dimensional pressure front passes around both shoulders.
    return mix(c,aerial,gate*cover*(1.-.98*win(q.f,3335.,3339.,3344.,3348.)));
}
float3 atmosphere(float3 c,float dist,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p,float2 seed,int matID){
    Frame q=p.q;float f=q.f;int sc=int(q.scene);
    float b=dot(d,sun);
    float mu=saturate(b);
    float3 h=airColor(d,sun,q);
    float absorb=sc==0?.000392:sc==1?.000391:sc==2?.000461:sc==3?.000628:.00015;
    if(sc==0)absorb*=mix(1.,.455,ramp(260.,2200.,eye.y))*(1.+.285*win(f,1256.,1291.,1487.,1594.));
    if(sc==0&&eye.y>1000.)h=mix(h,float3(.282,.448,.558),ramp(740.,2740.,eye.y)*.58);
    if(sc==3)h=float3(.201,.283,.294)+float3(.148,.126,.096)*pow(mu,6.);
    if(sc==2)h*=float3(.765,.815,.837);
    if(sc==1){
        float field=ramp(246.,1112.,dist);
        h=mix(h,float3(.19,.244,.281)+float3(.12,.103,.069)*pow(mu,6.),field);
        absorb*=.668;
    }
    if(dist<1e6){
        float transmission=exp(-absorb*max(.0f,dist-3.));
        c=mix(h,c,transmission);
    }
    if(matID==-1&&dist>1.e6)c=backdrop(c,dist,eye,d,sun,q,a,p);
    float cloudOn=sc==4?(.636+.198*ramp(4693.,4703.,f))*(1.-ramp(14500.,35100.,q.y)):0.;
    if(sc==0){
        float A=win(f,1239.,1575.,1875.,1944.)*(.109+.891*ramp(1430.,1615.,f));
        float B=win(f,3118.,3305.,3500.,3558.);
        cloudOn=max(A,B);
        // Camera height controls transmittance into the deck and back out,
        // without removing the sky sphere as an arbitrary frame is crossed.
        cloudOn=max(cloudOn,ramp(370.,1090.,eye.y));
    }
    if(sc==3)cloudOn=.53*ramp(4458.,4583.,f);
    if(sc==1)cloudOn=win(f,3524,3526,3533,3564)*.246;
    if(p.cloud>=0){
        c=primaryCloud(c,d,dist,q,a,p);
        float opaque=ramp(3380.,3445.,f);
        cloudOn*=1.-mix(.629,.988,opaque)*win(q.f,3253.,3296.,3488.,3495.)*ramp(-.27,.74-.27*opaque,d.z);
    }
    if(dist>8.&&cloudOn>.0){
        float3 start=eye;
        if(sc==0 && f>1269. && f<1632.)start.z-=900.*ramp(1270.,1462.,f);
        if(sc==1)start.y+=1267.;
        if(sc==3)start.y+=1076.;
        float4 cc=cumulus(start,d,sun,dist,q,a,seed,p);
        c=mix(c,c*(1.-cc.w)+cc.rgb,cloudOn);
    }
    // While passing through the core, expose only the lighting that will
    // surround the eye above the bank. Both frames use the exact same
    // ray and origin transform as the summit volume on exit.
    if(sc==3&&f>4573.&&dist>8.){
        Frame high=q;
        high.scene=4.;high.az=-.6632251;high.el=.3665191;
        float3 point=eye+float3(265.34,1156.,-4996.5);
        high.x=point.x;high.y=point.y;high.z=point.z;
        float3 sunlight=sunDir(high);
        float3 horizon=backdrop(sky(d,sunlight,high,a),1.e7,point,d,sunlight,high,a,p);
        float4 above=cumulus(point,d,sunlight,1.e7,high,a,seed,p);
        horizon=mix(horizon,horizon*(1.-above.w)+above.rgb,.636);
        float weight=ramp(4573.,4584.,f)*ramp(7.,59.,dist);
        c=mix(c,horizon,weight);
    }
    if(f>3523. && f<3558. && dist>1.){
        float3 flow=float3(.041,.128,-.213)*(f-3530.);
        float3 coord=d*.711+flow*.38;
        float4 nA=a.vol.sample(tile3,.54*coord+float3(.12,.48,.22));
        float4 nB=a.vol.sample(tile3,.834*coord+.17*nA.bgr);
        float soft=win(f,3523.,3527.,3529.,3558.)*ramp(.9,8.,dist);
        float alpha=ramp(.213,.99,soft*(.45+.44*nA.r+.438*nB.g));
        float3 vapor=float3(.462,.497,.516)*(.714+.39*nA.g+.303*nB.g+.18*ramp(-.814,.72,d.y));
        c=mix(c,vapor,alpha*.833);
    }
    if(f>3332.&&f<3374.){
        float opening=win(f,3332.,3340.,3347.,3362.)*ramp(.13,.91,d.z)*ramp(.21,2.1,dist);
        float ext=ramp(-.05,.77,d.y);
        c=mix(c,c*float3(.503,.672,.814)+float3(.001,.016,.023),opening*(.31+.63*ext));
        c=condensation(c,d,dist,sun,q,a,seed);
    }
    // Ground-coupled powder impulses, radiating debris, vapour halo and slipstream spray.
    if(sc==0){
        if(f>1953.7&&f<2176.){
            c=snowVortex(c,dist,eye,d,sun,a,q,seed,0);
            c=snowVortex(c,dist,eye,d,sun,a,q,seed,1);
            if(f>1976.43)c=snowVortex(c,dist,eye,d,sun,a,q,seed,2);
        }
        float blink=win(f,2804.,2827.,2890.,2914.);
        float flash=.13*win(f,1952.07,1952.32,1952.56,1953.23)+.23*win(f,1957.48,1957.87,1958.15,1959.28)+.216*win(f,1975.88,1977.94,1978.6,1982.15)+.26*win(f,1979.42,1982.11,1983.32,1992.);
        float drift=.16*win(f,1952.13,1952.64,1957.43,1959.72)+.32*win(f,1957.38,1958.21,1959.41,1966.23)+.86*win(f,1976.13,1979.42,1992.,2117.);
        float push=win(f,3140.,3234.,3239.,3252.);
        float blast=win(f,3222.,3235.,3239.,3253.);
        float burst=win(f,1268,1274,1276,1289)+win(f,1318,1323,1324,1334)+win(f,1375,1380,1384,1396)+win(f,1458.6,1462.5,1466.,1477.);
        burst*=.44;
        float dust=win(f,0.,82.,1220.,1296.)*.259;
        if(eye.z<0) dust*=ramp(16.,95.,f);
        float nearFog=flash+drift*.46+push*.41+blast+burst+dust;
        if(nearFog>0){
            float r=min(dist,8.23f);
            float3 pos=eye+d*r;
            float3 puffCoord=(pos-float3(q.t*.961,.13*q.t,.2*q.t))*.045;
            float4 puff=a.vol.sample(tile3,puffCoord);
            float height=saturate(1.-(pos.y-q.ground)*.59);
            float n=.412+.58*puff.g+.289*puff.r;
            float mist=(dust*.42*height*height+burst*(.177+.245*height+.074*ramp(.14,-.89,d.y))+drift*.241+push*.288+blast*.24)*n;
            float coverage=saturate(ramp(.0,1.35,r)*mist+(flash*.66+blast*.15)*ramp(.09,1.23,r));
            float3 ice=mix(float3(.276,.411,.531),float3(1.32,1.179,1.05),pow(mu,4.)*.59+.32*puff.b);
            ice*=(.64+.42*puff.a+flash*.45)*float3(.856,.947,.97);
            c=mix(c,ice,coverage);
        }
        if(f>1268. && f<1559.)c=launchFlour(c,eye,d,dist,sun,a,q,seed);
        if(f<248){
            bool outView=d.z>0.&&dist>max(.0f,-eye.z/max(.001f,d.z))+.67f;
            float white=win(f,10,41,117,215);
            float aperture=ramp(10.,111.,f);
            float facing=pow(saturate(d.z),11.);
            if(outView){
                c*=1.+1.86*white;
                c=mix(c,float3(3.18,2.73,2.11),white*pow(saturate(d.z),3.4)*.333);
            }
            float gap=3.46*ramp(4.,136.,f);
            float boundary=(abs(eye.x-eye.z*d.x/max(.001f,d.z))-gap);
            float gl=exp(-max(0.f,boundary)*2.98)*win(f,7.,32.,87.,145.);
            c+=float3(.14,.123,.099)*white*facing*(.13+.87*aperture);
            c+=float3(.348,.281,.193)*gl*facing;
            c+=float3(.16,.252,.316)*win(f,12,26,47,141)*exp(-abs(d.y-.042)*76.)*smoothstep(.481,1.,d.z);
        }
        // Wind-blown spindrift hugs the basin floor. A near crystal
        // cannot occlude a closer hand or continue through a rock face.
        float shelfAir=win(f,2011.,2113.,3236.,3259.)*ramp(364.,295.,eye.y);
        if(shelfAir>.0001 && dist>3.8){
            float shadow=ramp(3.8,9.2,dist)*ramp(98.,22.,dist);
            c*=mix(1.,0.914,shadow*shelfAir);
            float range=min(172.f,dist);
            float density=0.;
            if(range>5.3 && d.y<.48 && d.y>-.92){
                float3 origin=eye-float3(0.,276.5,2528.);
                float end=range-4.8;
                for(int j=0;j<5;++j){
                    float t0=4.8+end*sq((j+.48)/5.);
                    float3 v=origin+t0*d;
                    float ht=v.y+.018*v.z;
                    float exposure=exp2(-max(0.f,ht)*.538)*ramp(-3.8,-.29,ht);
                    float time=(f-2187.)*(1./23.976);
                    float3 pos=(v-float3(1.53*time,.092*time,.51*time))*float3(.0124,.049,.018);
                    float4 a0=a.vol.sample(tile3,pos*.124);
                    float4 a1=a.vol.sample(tile3,pos*.283+.035*a0.bra);
                    float4 a2=a.vol.sample(tile3,pos*.753+.04*a1.rga);
                    float dust=ramp(.274,.665,.451*a0.g+.278*a1.b+.111*a2.r+.16*a2.g);
                    float depth=2.*(j+.48)*end*.04;
                    density+=depth*exposure*(.067+.933*dust);
                }
            }
            float forward=pow(mu,5.);
            float extinction=(1.-exp(-density*.157))*0.168;
            float3 powder=mix(float3(.247,.299,.351),float3(.428,.41,.376),forward);
            float veil=ramp(46.,365.,dist)*ramp(.526,.016,abs(d.y))*0.149;
            c=mix(c,powder,saturate(extinction+veil*(.642+.358*forward))*shelfAir);
        }
        c*=1.-blink*.641;
    }
    if(sc==1){
        float dust=win(f,3572,3629,3781,3793);
        if(dist>1.5){
            float3 pos=eye+d*min(37.f,dist);
            float puff=a.vol.sample(tile3,(pos-float3(q.t*1.84,.3*q.t,0.))*.0098).g;
            float haze=dust*ramp(2.,42.,dist)*ramp(.252,-.39,d.y)*.194;
            c=mix(c,float3(.867,.652,.372),haze*(.45+.83*puff));
        }
    }
    if(sc==2)c=spindrift(c,eye,d,dist,q,a);
    if(sc==3)c=canyonAir(c,dist,eye,d,sun,q,a,seed);
    if(sc==3||sc==4)c=summitAir(c,dist,eye,d,sun,q,a,seed);
    if(sc==4 && dist>8. && q.y>3560.){
        // A single ray in the local tangent frame. The atmosphere fades
        // from dense scattering through cobalt to the actual planetary limb.
        float air=ramp(3600.,13200.,q.y);
        float3 skytop=float3(.031,.137,.317)*(.46+.54*exp(-3.4*max(0.f,d.y)))+disk(d,sun)*.64;
        float tilt=ramp(-.135,.34,d.y);
        c=mix(c,skytop,.91*air*tilt);
        if(q.y>9950.){
            float3 earth=orbit(d,sun,q,a);
            // Scatter the waning lower cloud deck on the way up. Avoid
            // turning the nadir into a flat patch in the transitional shot.
            float fading=ramp(11000.,30200.,q.y);
            c=mix(c,c*float3(.71,.85,.94),fading);
            float u=ramp(10000.,36800.-9200.*tilt,q.y);
            c=mix(c,earth,u);
        }
    }
    // Anamorphic streak follows the actual direction of the sun in the environment.
    if(mu>.31&&dist>1.5){
        if(q.f>=3250. && q.f<3542. && q.scene==0.){
            // The live cloud plate carries its own solar aureole.
            return insideBank(c,dist,eye,d,sun,q,a,seed);
        }
        // Only the unobstructed sun can generate long lens streaks.
        if(matID>=0&&dist<1.e6)return insideBank(c,dist,eye,d,sun,q,a,seed);
        float illum=sc==0?ramp(28.,153.,f):1.;
        if(sc==4)illum*=1.-ramp(4698.,4715.,f);
        if(sc==3)illum*=1.-ramp(4571.,4582.,f);
        if(sc==4)illum*=ramp(4590.,4598.,f);
        if(sc==0)illum*=1.-win(f,1943.,1956.,2061.,2181.)*.87;
        float flare=exp(-max(.0,1.-mu)*64.);
        float diff=abs(d.y-sun.y);
        float bar=pow(mu,14.)*exp(-diff*228.);
        float streak=pow(mu,5.)*exp(-abs(d.y-sun.y-.028)*352.);
        float glare=(.016*pow(mu,5.)+.059*flare);
        float3 hot=float3(1.,.736,.407);
        if(q.scene==0&&f<3210.&&mu>.956){
            float heat=exp(-max(.0,1.-mu)*151.3);
            c+=hot*heat*(.196+.45*exp(-max(.0,1.-mu)*2300.))*illum*ramp(65.,212.,dist);
        }
        c+=hot*glare*illum;
        c+=float3(.058,.093,.168)*illum*(bar+.27*streak);
        if(sc==0&&f<3253.){
            float vision=win(f,225.,275.,380.,503.)*.429+win(f,876.,1045.,1170.,1296.)*.372+
                         win(f,2320.,2493.,2811.,3024.)*.848;
            if(vision>.0&&mu>.69){
                float source=dot(d,sun);
                float golden=exp(-61.2*max(.0,1.-source))+1.728*exp(-432.8*max(.0,1.-source));
                float lens=exp(-diff*185.)*pow(mu,8.);
                float thin=exp(-abs(d.y-sun.y+.0088)*380.)*pow(mu,10.);
                float cold=exp(-abs(d.y-sun.y+.096)*157.)*pow(mu,4.);
                float eyeLine=ramp(39.,520.,dist);
                c+=(float3(1.07,1.022,.958)*golden*.636+float3(.164,.145,.209)*lens+
                     float3(.367,.165,.119)*thin+.074*float3(.272,.44,1.)*cold)*vision*eyeLine;
            }
        }
    }
    return insideBank(c,dist,eye,d,sun,q,a,seed);
}

