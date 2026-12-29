from pathlib import Path
p=Path('src/m_6fog.metal')
s=p.read_text()
s=s.replace('float coverage=.412+.205*smoothstep(.2,1.,t)+.151*smoothstep(.374,0.,t);','float coverage=.476+.208*ramp(.15,1.,t)+.096*ramp(.324,0.,t);')
s=s.replace('coverage-=.0475*seed;','coverage-=.011*seed;')
s=s.replace('return saturate(d+.081*m.b)*envelope;', '''if(seed>1.){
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
        return saturate((d+.42)*.78+bank)*saturate(hole)*ramp(.0,.08,t)*ramp(.999,.78,t);
    }
    return saturate(d+.076*m.b)*envelope;''')
s=s.replace('2910.f','3470.f').replace('float shade=exp(-2.15*shade0-1.6*shade1-1.03*shade2);','float shade=exp(-3.16*shade0-2.11*shade1-1.68*shade2);')
s=s.replace('float3(.044,.083,.137),float3(.401,.537,.634)','float3(.026,.049,.077),float3(.263,.368,.43)')
s=s.replace('float3(1.236,1.108,.923)*(shade+.076+glow*.27)*(1.35+.66*edge+glow)','float3(1.089,.975,.825)*(shade+.031+glow*.215)*(1.043+.53*edge+glow)')
s=s.replace('float t=enter+stride*(.272+.448*rand0);','float t=enter+stride*(.416+.154*rand0);')
s=s.replace('float stride=clamp((leave-enter)/44.f,16.f,127.f);','float stride=clamp((leave-enter)/59.f,12.f,107.f);').replace('for(int i=0;i<65;i++)','for(int i=0;i<82;i++)')
s=s.replace('float weight=(1.-exp(-c*dd*.0188))','float weight=(1.-exp(-c*dd*.0127))')
start=s.index('    if(v.z<.03)return c;')
end=s.index('    float3 first=a.skyclip',start)
s=s[:start]+'''    // Nonlinear fisheye remap reserving full angular coverage through both poles.
    float y=v.y;
    float phase=win(q.f,3240,3257,3525,3540);
    float4 warp=a.vol.sample(tile3,d*.297f+float3(q.t*.013,0.,-.053*q.t));
    float lateral=ramp(.904,-.39,v.z);
    float gate=ramp(-.533,.504,v.z+(warp.g-.5)*.372)*phase;
    if(gate<.0001)return c;
    float2 uv=.5+float2(v.x*.432f/(1.+.17*v.z), -y*.649f*rsqrt(1.+1.057*y*y));
    uv+=(warp.ga-.5)*.066*lateral;
    uv=clamp(uv,float2(.011),float2(.989));
'''+s[end:]
s=s.replace('float3 grad=linear*float3(.91,.998,1.08);','float3 grad=linear*float3(.892,.984,1.051);\\n    grad=mix(grad,sqrt(max(float3(.0005),c*grad)),.49*lateral);')
s=s.replace('float absorb=sc==0?.000762:sc==1?.000731:sc==2?.000542:sc==3?.00134:.00015;','float absorb=sc==0?.000564:sc==1?.000530:sc==2?.000526:sc==3?.000948:.00015;')
s=s.replace('float glare=(.052*pow(mu,5.)+.193*flare);','float glare=(.028*pow(mu,5.)+.117*flare);')
s=s.replace('float3 hot=float3(1.,.781,.522);','''float3 hot=float3(1.,.736,.407);
        if(q.scene==0&&f<3210.&&mu>.956){
            float heat=exp(-max(.0,1.-mu)*151.3);
            c+=hot*heat*(.74+.93*exp(-max(.0,1.-mu)*2300.))*illum*ramp(65.,212.,dist);
        }''')
s=s.replace('float3(.609,.728,.769)*(.85+g.b*.42)','float3(.547,.652,.692)*(.79+g.b*.42)').replace('ramp(.31,-.31,d.z)*ramp(.59,-.078,d.y)','ramp(.04,-.56,d.z)*ramp(.38,-.111,d.y)')
s=s.replace('float foam=ramp(.442,.88,g.r+.34*g.g)*cover;','float foam=ramp(.49,.84,g.r+.34*g.g)*cover;')
s=s.replace('float3(d.x*1.5,d.y*.31,d.z*.2+f*.031)','float3(d.x*.641+f*.004,d.y*.665,d.z*.61+f*.009)')
p.write_text(s)
p=Path('src/m_1air.metal');s=p.read_text().replace('sc==0?0:sc==2?2:1','sc==0?0:1')
s=s.replace('float bias=(q.el-angle)*ramp(1.48,.11,abs(h));\\n    uv.y=min(.498f,.5-(h-bias)/PI);','''float trueH=atan(tan(clamp(h,0.f,1.5706f))*tan(angle)/max(.034f,tan(q.el)));
    uv.y=min(.499f,.5-trueH/PI);''')
s=s.replace('(.88-.49*ramp(.044,.68,d.y))*.74','(.71-.442*ramp(.036,.616,d.y))*.525')
s=s.replace('col=mix(float3(dot(col,LUMA)),col,.74)*float3(.815,.9,.866);','''col=mix(float3(dot(col,LUMA)),col,.672)*float3(.731,.794,.782);
        if(sc==2)col=mix(float3(dot(col,LUMA)),col,.592)*float3(.42,.53,.58);''')
s=s.replace('float3(.452,.576,.668):float3(.658,.648,.565)','float3(.319,.405,.484):float3(.512,.502,.417)')
s=s.replace('float3(.357,.24,.136)*b','float3(.216,.163,.121)*b')
s=s.replace('float3(.462,.658,.729),float3(.017,.084,.179)','float3(.291,.432,.524),float3(.008,.051,.126)')
s=s.replace('float2 sur=float2(atan2(p.x,p.z),asin(p.y))*304.;','''float2 sur=float2(atan2(p.x,p.z),asin(p.y))*304.;
    float2 warped=uv+.052*(a.vol.sample(tile3,p*2.6).rg-.5)+.005*(a.vol.sample(tile3,p*14.1).ga-.5);''')
s=s.replace('fract(uv*8.37+float2(.14,.77))','fract(warped*7.+float2(.351,.36))').replace('fract(uv*31.31+float2(.65,.61))','fract(warped*26.+float2(.65,.61))')
s=s.replace('float3(.0065,.071,.128)','float3(.0055,.035,.063)').replace('float3(.042,.392,.666)','float3(.023,.247,.449)').replace('float air=.13+.84','float air=.074+.901').replace('*.61*pow(saturate(dot(reflect(rd,hit),sun)),52.)','*.524*pow(saturate(dot(reflect(rd,hit),sun)),52.)')
p.write_text(s)
p=Path('src/m_5water.metal');s=p.read_text().replace('float3(.003,.033,.047),float3(.014,.157,.186)','float3(.0025,.016,.022),float3(.014,.069,.081)').replace('float3(.59,.657,.711)','float3(.353,.413,.469)')
p.write_text(s)

