// Snow-bank support. Stations are metres relative to the lip at
// Z=2528. The shoulder and hip paths can move while a support stays fixed.
struct Purchase {float x,z;};
struct SupportPose{P at,normal,heading;float load;};
P localAxis(P w)const{return rotY(w,q.head-q.yaw);}
SupportPose purchase(Purchase key,bool boot,float side)const{
    P g=anchored({key.x,280.f,2528.f+key.z});
    P ahead=localAxis(axisZ);
    float d=boot?.081f:.054f;
    float slope=(snow(g+ahead*d)-snow(g-ahead*d))/(2.f*d);
    slope=std::clamp(slope,-.08f,3.25f);
    P tangent=localAxis(norm({.095f*side,slope,1.f}));
    P normal=localAxis(norm({0,1.f,-slope}));
    g.y=snow(g);
    if(boot){
        // The boot pivots about the ball of the foot.
        g+=normal*.104f-tangent*.139f;
    }else{
        // Offset the heel of the palm along the inclined surface normal.
        g+=normal*.0395f;
    }
    return {g,normal,tangent,1.f};
}
void braceHands(bool rt,P& aim,P& guide,P& dorsal,P& bearing,float& curl,float& fan,float& grip)const{
    if(f<=1973.0f||f>2221)return;
    // After the slide, both palms are already within reach of the lip.
    float side=rt?1.f:-1.f;
    P outside=localAxis(axisX*side);
    const Purchase key=rt?Purchase{.292f,-.475f}:Purchase{-.316f,-.412f};
    auto p=purchase(key,false,side);
    float w=step(2000,2016);
    float lift=rt?step(2058,2066):step(2126,2137);
    auto pole=outside*.76f-.68f*axisY-.71f*axisZ;
    // Brace across the slope. The left hand leaves once, transferring
    // load to the extended right arm as the left shoulder comes through.
    p.heading=norm(p.heading-outside*(rt?.36f:.63f));
    if(!rt){
        float drift=step(2129,2198);
        P trail=chest+localAxis({-.417f,-.37f,.109f});
        trail+=localAxis({-.037f,.151f,.044f})*step(2175,2198);
        p.at=lerp(p.at,trail,drift);
        p.at+=localAxis({-.046f,.04f,-.034f})*window(2129,2145,2173,2195);
        // The loaded left hand stays on the same tangent as the wrist.
        // Turn it across the slope only after the weight has shifted.
        p.at+=localAxis({-.008f,.032f,-.041f})*window(2127,2140,2154,2167);
        p.heading=norm(lerp(p.heading,localAxis({.868f,.42f,.241f}),step(2126,2146)));
        p.heading=norm(lerp(p.heading,localAxis({.34f,-.604f,.78f}),step(2144,2182)));
        // Cross the bank with a continuous dorsal frame. A straight blend
        // through an antiparallel finger axis would abruptly flip the thumb.
        p.normal=norm(lerp(p.normal,localAxis({-.17f,.95f,.28f}),step(2136,2167)));
        p.normal=norm(lerp(p.normal,localAxis({-.781f,.464f,.73f}),step(2162,2193)));
        pole=lerp(pole,outside*.83f-.33f*axisY-.87f*axisZ,step(2136,2189));
        pole+=axisY*(.52f*window(2121,2142,2151,2172));
    }

    // Both hands coast on the snow until the body runs out of momentum.
    // Blend the ground contact first. The short, changing slope below
    // the metacarpals turns the palm before the finger pads take weight.
    if(f<2016.f){
        float bank=step(1973.0f,1976.5f),seat=step(2011,2016);
        P forward=localAxis(axisZ);
        P pin=anchored({key.x,280.f,2528.f+key.z});
        P g=lerp(aim,pin,w);
        float skim=window(1973.0f,1976.5f,1986.5f,1995);
        // Pull the forearm under the falling shoulder as the palm meets
        // the ice. Keep the elbow inside its reach and the fingers relaxed.
        float follow=step(1977.4f,1981.1f);
        float absorb=step(1976.45f,1977.4f);
        float extend=step(1981.4f,1986.1f);
        float track=lerp(lerp(0.045f,0.208f,absorb),lerp(0.13f,0.198f,extend),follow);
        g.z=lerp(g.z,track,skim);
        if(!rt)g.z-=.012f*skim*(1.f-follow);
        g.x+=side*absorb*(1.f-follow)*0.057f;
        g.x-=side*skim*0.019f;
        g.y=snow(g);
        float sh=lerp(.315f,0.2f,skim),sl=lerp(.273f,0.15f,skim);
        float slope=(snow(g+forward*sh)-snow(g-forward*sl))/(sh+sl);
        // Prepare with a soft elbow just before the wall of kicked-up snow.
        g.y=max(-0.6140f-(.105f*step(1976.f,1976.6f)),g.y);
        slope+=skim*(1.f-absorb)*0.003f;
        slope=std::clamp(slope,-.14f,3.25f);
        float pitch=atanf(slope)+.018f*bank+0.021f*skim+0.009f*window(1986,1993,2007,2016);
        P normal=axisY*cosf(pitch)-forward*sinf(pitch);
        P tangent=forward*cosf(pitch)+axisY*sinf(pitch);
        P away=normal*lerp(.03f,0.0365f,skim);
        P heading=norm(tangent-outside*lerp(.25f,rt?.265f:.535f,w));
        aim=lerp(aim,lerp(g+away,p.at,seat),bank);
        dorsal=lerp(dorsal,lerp(normal,p.normal,seat),bank);
        bearing=lerp(bearing,lerp(heading,p.heading,seat),bank);
        guide=lerp(guide,pole,step(1987,2003));
        guide+=skim*(1.f-follow)*outside*0.420f;
        curl=lerp(curl,.073f,w);
        fan=lerp(fan,.92f,w);
        grip=lerp(lerp(grip,1.f,w),.89f,bank*(1.f-seat));
        grip=lerp(grip,.59f*step(1976.3f,1976.5f),skim);
        grip*=step(1976,1976.5f);
        return;
    }
    aim=lerp(aim,p.at,w);
    guide=lerp(guide,pole,w);
    dorsal=lerp(dorsal,p.normal,w);
    bearing=lerp(bearing,p.heading,w);
    curl=lerp(curl,.073f+.092f*(1.f-p.load),w);
    fan=lerp(fan,.92f-.19f*(1.f-p.load),w);
    grip=lerp(grip,p.load*(1.f-lift),w);
}
// The right foot takes one purchase below the ledge. Keep its toe fixed
// as the knee extends. The unloaded left leg draws underneath in one sweep.
void toeHold(bool rt,P& ankle,P& pole,float& angle,float& load)const{
    if(f<=1999.f||f>=(rt?2316.f:2244.f))return;
    float w=window(1999,2012,rt?2312:2230,rt?2316:2239);
    float side=rt?1.f:-1.f;
    float roll=-.742f;
    // While braking the heels trail the pelvis on the bank. Easing a
    // target fixed to the rim in too early would make both feet overshoot.
    float slide=0.f;
    if(f<2016.f){
        float dz=dot(hip,localAxis(axisZ))+(q.z-2528.f)+.95f;
        slide=min(0.f,dz)*(1.f-step(2011,2016));
    }
    auto pin=[&](float x,float z,float tilt){
        P g=anchored({x,280.f,2528.f+z+slide});
        g.y=snow(g);
        P d=localAxis(norm({side*.095f*cosf(tilt),sinf(tilt),cosf(tilt)}));
        return g-d*.229f+norm(cross(d,localAxis(axisX)))*.084f;
    };
    P p{};
    float held=1.f;
    if(rt){
        // The ball of the foot has stopped with the slide. Keep it here until
        // the forearm takes the load. Roll the heel over this single contact.
        float heel=step(2126,2162);
        roll=-.595f-.387f*heel;
        p=pin(.168f,-1.098f,roll);
        // The right hand remains caught over the lip while the left knee
        // comes under the body. The unloaded right leg follows the hip.
        float release=step(2161,2181);
        static constexpr std::array<std::pair<float,P>,13> trail={{
            {2158,{.15f,-1.406f,-1.177f}},{2173,{.18f,-1.271f,-1.131f}},
            {2187,{.206f,-1.168f,-1.034f}},{2198,{.223f,-1.086f,-.961f}},{2208,{.235f,-1.046f,-.935f}},
            {2224,{.202f,-.949f,-.881f}},{2233,{.211f,-.853f,-.834f}},
            {2241,{.230f,-.695f,-.762f}},{2248,{.225f,-.561f,-.699f}},
            {2257,{.186f,-.507f,-.622f}},{2261,{.160f,-.466f,-.589f}},
            {2264,{.174f,-.356f,-.552f}},{2266,{.182f,-.242f,-.556f}}}};
        p=lerp(p,anchored(P{0.f,280.f,2528.f}+profile(trail,f)),release);
        roll=lerp(roll,-.627f,release);
        held=1.f-step(2161,2171);
        // Once the raised shin is keyed by the knee-over arc, restore
        // the common toe-off target for the transition back to standing.
        if(f>=2266.f){
            roll=-.91f;
            p=pin(.164f,-.352f,roll);
            held=1.f;
        }
    }else{
        p=pin(-.185f,-1.267f,roll);
        float draw=step(2120,2168);
        P rise=localAxis({-.009f,.001f,.014f});
        p=lerp(p,pin(-.208f,-.535f,-.19f),draw)+rise*(4.f*draw*(1.f-draw));
        roll=lerp(roll,-.19f,draw);
        held=1.f-window(2120,2126,2163,2168);
    }
    float bank=window(1998,2011,2107,2132);
    P guide=localAxis({side*(.92f-.406f*bank),-.05f-.238f*bank,.495f+.279f*bank});
    if(rt)guide=lerp(guide,localAxis({.581f,-.156f,.468f}),window(1999,2008,2177,2202));
    ankle=lerp(ankle,p,w);
    pole=lerp(pole,guide,w*(1.f-step(2208,2218)));
    // Load passes from the left toe to both palms. The left heel
    // folds under the shin as the knee comes onto the shelf.
    load=lerp(load,held,w);
    if(!rt&&f>2230.f){
        roll-=.472f*step(2230,2243);
        ankle.y+=.108f*window(2230,2236,2236,2242);
        angle=lerp(roll,angle,step(2242,2244));
        load*=1.f-step(2230,2232);
    }else angle=lerp(angle,roll,w);
}
void braceBoot(bool rt,P& ankle,P& pole,float& toeAngle,float& load)const{
    float w=window(2138,2160,rt?2312:2230,rt?2325:2248);
    if(w<=0.f)return;
    float side=rt?1.f:-1.f;
    auto p=purchase(rt?Purchase{.164f,-.286f}:Purchase{-.208f,-.535f},true,side);
    ankle=lerp(ankle,p.at,w);
    float angle=atan2f(p.heading.y,dot(p.heading,localAxis(axisZ)));
    toeAngle=lerp(toeAngle,angle,w);
    P outside=localAxis(axisX*side);
    P guide=outside*.438f+axisY*.418f+axisZ*.928f;
    guide=lerp(guide,outside*.642f+axisY*.057f+axisZ*.493f,step(2074,2093));
    pole=lerp(pole,guide,w);
    load=w*p.load;
}
// Carry the left knee over the edge while both hands still bear weight.
// Push the knee up into the chest and place the sole before releasing the rear boot.
void leadStep(P& ankle,P& pole,float& angle,float& load)const{
    float w=window(2228,2242,2312,2316);
    if(w<=0.f)return;
    static constexpr std::array<std::pair<float,P>,14> lead={{
        {2228,{-.208f,-.831f,-.698f}},{2237,{-.246f,-.518f,-.716f}},
        {2246,{-.247f,-.207f,-.627f}},{2253,{-.221f,-.018f,-.558f}},
        {2263,{-.212f,.056f,-.54f}},{2274,{-.213f,.089f,-.543f}},
        {2285,{-.218f,.098f,-.528f}},{2291,{-.295f,.182f,-.468f}},
        {2297,{-.348f,.287f,-.263f}},{2302,{-.316f,.286f,.087f}},
        {2306,{-.255f,.207f,.434f}},{2310,{-.185f,.147f,.702f}},
        {2312,{-.154f,.105f,.77f}},{2316,{-.154f,.105f,.77f}}}};
    P p=profile(lead,f)+P{0.f,280.f,2528.f};
    ankle=lerp(ankle,anchored(p),w);
    angle=lerp(angle,.61f-2.389f*step(2230,2255)+.311f*step(2290,2299)+1.532f*step(2297,2306)-.064f*step(2302,2311),w);
    float pull=step(2281,2304);
    pole=lerp(pole,axisZ*.92f+axisX*(-.184f-.201f*pull)+axisY*(.294f+1.17f*pull),w);
    load*=1.f-w;
}
void rearStep(P& ankle,float& angle,float& load)const{
    float w=window(2306,2309,2330,2339);
    if(w<=0.f)return;
    static constexpr std::array<std::pair<float,P>,9> follow={{
        {2309,{.16f,-.301f,-.426f}},{2312,{.160f,-.301f,-.426f}},
        {2316,{.185f,-.218f,-.418f}},{2320,{.205f,-.043f,-.365f}},
        {2324,{.207f,.126f,-.202f}},{2328,{.185f,.205f,.12f}},
        {2331,{.178f,.226f,.337f}},{2334,{.168f,.238f,.468f}},
        {2339,{.161f,.144f,.655f}}}};
    P up=profile(follow,f)+P{0.f,280.f,2528.f};
    float weight=step(2312,2316);
    ankle=lerp(ankle,anchored(up),w*weight);
    angle=lerp(angle,1.135f*(1.f-step(2316,2327)),w*weight);
    load*=1.f-w*weight;
}
// Roll around the hip-ankle axis until the patella clears the bank.
// A vertical correction here would visibly change the shin length.
void bankKnee(bool rt,P top,P ankle,P& knee)const{
    float weight=window(2010,2016,2215,2227);
    if(weight<=0.f||knee.y>=snow(knee)+.097f)return;
    P shaft=norm(ankle-top);
    P center=top+shaft*dot(shaft,knee-top);
    P bend=knee-center;
    float radius=len(bend);
    if(radius<.012f)return;
    P out=localAxis({rt?.68f:-.68f,.55f,-.83f});
    P axis=norm(out-shaft*dot(shaft,out));
    if(dot(axis,bend)<-.993f*radius)return;
    auto angleAt=[&](float t){return center+norm(lerp(bend/radius,axis,t))*radius;};
    float a=0,b=1;
    for(int k=0;k<13;k++){
        float t=(a+b)*.5f;
        P probe=angleAt(t);
        if(probe.y>snow(probe)+.097f)b=t;else a=t;
    }
    knee=lerp(knee,angleAt(b),weight);
}
void propKnee(bool rt,P top,P ankle,P& knee)const{
    bankKnee(rt,top,ankle,knee);
    if(f<2024||f>2339)return;
    if(rt&&f>=2210.f){
        float w=window(2210,2227,2305,2320);
        P axis=norm(ankle-top);
        P turn=localAxis({.92f,0,.142f});
        P lateral=norm(turn-axis*dot(turn,axis));
        P centre=lerp(top,ankle,.507f);
        float span=len(ankle-top);
        float r=sqrtf(max(.00072f,.216f-.25f*span*span));
        P rear=norm(localAxis({.27f,0,-.9f})-axis*dot(localAxis({.27f,0,-.9f}),axis));
        P bound=centre+lateral*r;
        if(bound.y<snow(bound)+.097f){
            float lo=0,hi=1;
            for(int i=0;i<8;i++){
                float t=(lo+hi)*.5f;
                P test=centre+norm(lerp(lateral,rear,t))*r;
                if(test.y>snow(test)+.097f)hi=t;else lo=t;
            }
            bound=centre+norm(lerp(lateral,rear,hi))*r;
        }
        knee=lerp(knee,bound,w);
        // Bring the other knee up before unweighting the leading one.
        // The rear toe stays on its ledge until the sole above is flat.
        P support=anchored({.171f,280.052f,2527.937f});
        knee=lerp(knee,support,window(2264,2275,2313,2328));
        float advance=window(2308,2312,2330,2336);
        if(advance>0.f){
            static constexpr std::array<std::pair<float,P>,8> carry={{
                {2308,{.171f,.052f,-.063f}},{2312,{.171f,.052f,-.063f}},
                {2316,{.235f,.082f,-.014f}},{2320,{.341f,.141f,.046f}},
                {2324,{.348f,.224f,.246f}},{2328,{.328f,.325f,.564f}},
                {2332,{.241f,.531f,.738f}},{2336,{.226f,.551f,.768f}}}};
            P up=profile(carry,f)+P{0.f,280.f,2528.f};
            knee=lerp(knee,anchored(up),advance);
        }
    }
    float mount=rt?0.f:window(2228,2251,2286,2305);
    if(mount>0.f){
        static constexpr std::array<std::pair<float,P>,8> cap={{
            {2228,{-.276f,-.291f,-.464f}},{2238,{-.29f,-.072f,-.368f}},
            {2245,{-.251f,.13f,-.223f}},{2251,{-.216f,.049f,-.094f}},
            {2258,{-.216f,.046f,-.091f}},{2286,{-.216f,.045f,-.091f}},
            {2293,{-.274f,.245f,-.012f}},{2305,{-.222f,.651f,.349f}}}};
        P p=anchored(profile(cap,f)+P{0.f,280.f,2528.f});
        knee=lerp(knee,p,mount);
        P pin=anchored({-.216f,280.046f,2527.909f});
        knee=lerp(knee,pin,window(2246,2252,2284,2293));
    }
}
void reachOver(){
    tilt+=.122f*window(2155,2178,2207,2224);
    float push=window(2229,2245,2301,2317);
    if(push>.0f){
        static constexpr std::array<std::pair<float,P>,9> fold={{
            {2229,{.663f,0,0}},{2245,{.927f,0,0}},{2252,{1.052f,0,0}},
            {2261,{1.141f,0,0}},{2274,{1.158f,0,0}},{2284,{1.025f,0,0}},
            {2291,{.848f,0,0}},{2302,{.699f,0,0}},{2317,{.70f,0,0}}}};
        tilt=lerp(tilt,profile(fold,f).x,push);
        tilt+=.089f*window(2280,2294,2305,2313);
    }
    const float stand=window(2221,2244,2326,2350);
    if(stand>0.f){
        static constexpr std::array<std::pair<float,P>,17> spine={{
            {2221,{.588f,0,0}},{2232,{.685f,0,0}},{2244,{.846f,0,0}},
            {2252,{.848f,0,0}},{2261,{.904f,0,0}},{2266,{.907f,0,0}},
            {2271,{.704f,0,0}},{2278,{.382f,0,0}},{2286,{.191f,0,0}},
            {2294,{.149f,0,0}},{2301,{.223f,0,0}},{2308,{.405f,0,0}},
            {2315,{.556f,0,0}},{2324,{.617f,0,0}},{2330,{.517f,0,0}},
            {2340,{.219f,0,0}},{2350,{.039f,0,0}}}};
        tilt=lerp(tilt,profile(spine,f).x,stand);
    }
}
void loadShoulders(){
    chest.y+=.061f*window(2140,2161,2197,2228);
    // Raise the leading shoulder into the collar as the chin comes over the lip.
    chest+=(.024f*axisY+.038f*axisZ)*window(2165,2195,2219,2232);
    float press=window(2202,2232,2271,2295);
    float chin=window(2271,2290,2326,2356);
    chest.y+=.037f*chin;
    chest.z+=.043f*chin;
    if(press>.0f){
        float drop=.203f+.031f*step(2230,2256)-.008f*step(2256,2268);
        float rake=.069f+.036f*step(2248,2269);
        P center=axisY*(-drop)-axisZ*rake+axisX*(.018f*window(2220,2244,2252,2270));
        chest=lerp(chest,center-up*.009f+front*.018f,press);
    }
    // Follow the physical camera's parallax without dragging the chest
    // with it. The wrist/boot targets are expressed in absolute metres.
    if(f>=2045.f && f<2373.f){
        chest=chest-localAxis({0,q.open,q.pad})*(1.f-step(2344,2357));
        chest=chest-(axisY*.018f+axisZ*.009f)*window(2061,2084,2138,2171);
        // Keep the occiput and shoulder girdle in one local frame while
        // rising on the knees. Look up before bringing the leading foot out.
        float stand=window(2222,2244,2329,2350);
        if(stand>0.f){
           P ref=-up*.161f-axisZ*.016f-rotX(P{0,.093f,.065f},-q.pitch);
           ref.y-=.019f*window(2251,2258,2265,2271);
           ref.x+=.013f*window(2227,2242,2258,2269);
           chest=lerp(chest,ref,stand);
        }
    }
}


// After both knees settle, lift the near (right) boot first. Stay on
// that sole while the far leg swings forward beneath the mantle. All knots
// are defined relative to the snow bank, not to the moving gaze.
P weightShift(bool rt,bool knee,P origin)const{
    float w=knee?window(2279,2284,2346,2355):window(2279,2284,2915,2933);
    if(w<=0.f)return origin;
    static constexpr std::array<std::pair<float,P>,22> leadShin={{
        {2278,{0.171f,0.033f,-0.063f}},{2284,{0.171f,0.033f,-0.063f}},
        {2288,{0.20793f,0.06031f,-0.05166f}},{2291,{0.25811f,0.09979f,0.00137f}},
        {2294,{0.30543f,0.17003f,0.10125f}},{2297,{0.32713f,0.29316f,0.2331f}},
        {2300,{0.30429f,0.45429f,0.33355f}},{2303,{0.25833f,0.5848f,0.37412f}},
        {2306,{0.22419f,0.60934f,0.40689f}},{2309,{0.19739f,0.55283f,0.46033f}},
        {2312,{0.17973f,0.49491f,0.50283f}},{2315,{0.17619f,0.51022f,0.53594f}},
        {2319,{0.1798f,0.52575f,0.57598f}},{2323,{0.19221f,0.53706f,0.6181f}},
        {2327,{0.20967f,0.54765f,0.70115f}},{2331,{0.22396f,0.53541f,0.8145f}},
        {2335,{0.21902f,0.52188f,0.86665f}},{2338,{0.20708f,0.51898f,0.87429f}},
        {2341,{0.18813f,0.52153f,0.86086f}},{2345,{0.169f,0.5168f,0.83973f}},
        {2350,{0.15167f,0.50079f,0.85587f}},{2355,{0.127f,0.5f,0.783f}}}};
    static constexpr std::array<std::pair<float,P>,13> leadHeel={{
        {2278,{0.177f,0.109f,-0.515f}},{2284,{0.177f,0.109f,-0.515f}},
        {2288,{0.2095f,0.14203f,-0.48733f}},{2291,{0.25827f,0.19215f,-0.43214f}},
        {2294,{0.30606f,0.2519f,-0.33359f}},{2297,{0.33751f,0.28589f,-0.20995f}},
        {2300,{0.35068f,0.27026f,-0.06781f}},{2303,{0.33478f,0.22449f,0.12639f}},
        {2306,{0.27933f,0.17047f,0.37159f}},{2309,{0.20243f,0.13077f,0.59532f}},
        {2311,{0.1634f,0.11479f,0.69611f}},{2312,{0.154f,0.105f,0.721f}},
        {2315,{0.154f,0.105f,0.721f}}}};
    static constexpr std::array<std::pair<float,P>,18> trailShin={{
        {2278,{-0.216f,0.046f,-0.091f}},{2285,{-0.216f,0.045f,-0.091f}},
        {2291,{-0.216f,0.042f,-0.091f}},{2300,{-0.216f,0.041f,-0.091f}},
        {2311,{-0.216f,0.041f,-0.091f}},{2315,{-0.22169f,0.10061f,-0.08174f}},
        {2319,{-0.23276f,0.10962f,-0.01467f}},{2323,{-0.25081f,0.10317f,0.09022f}},
        {2326,{-0.24017f,0.10372f,0.22899f}},{2329,{-0.21453f,0.15085f,0.43461f}},
        {2332,{-0.20029f,0.27796f,0.62864f}},{2335,{-0.19146f,0.44045f,0.75939f}},
        {2338,{-0.20126f,0.53746f,0.83682f}},{2341,{-0.19929f,0.56743f,0.86621f}},
        {2344,{-0.1837f,0.55289f,0.87112f}},{2347,{-0.17497f,0.53584f,0.8934f}},
        {2350,{-0.1746f,0.52121f,0.91967f}},{2355,{-0.141f,0.505f,0.898f}}}};
    static constexpr std::array<std::pair<float,P>,16> trailHeel={{
        {2278,{-0.213f,0.089f,-0.543f}},{2285,{-0.213f,0.089f,-0.543f}},
        {2300,{-0.213f,0.089f,-0.543f}},{2312,{-0.213f,0.089f,-0.543f}},
        {2316,{-0.22808f,0.13874f,-0.51435f}},{2320,{-0.24481f,0.21796f,-0.42169f}},
        {2323,{-0.24913f,0.27366f,-0.31843f}},{2326,{-0.24391f,0.30258f,-0.16659f}},
        {2329,{-0.23155f,0.30436f,0.01894f}},{2332,{-0.21883f,0.29297f,0.18575f}},
        {2335,{-0.20787f,0.26616f,0.35208f}},{2338,{-0.19854f,0.21169f,0.53679f}},
        {2341,{-0.19231f,0.15015f,0.71797f}},{2344,{-0.18859f,0.11241f,0.85755f}},
        {2345,{-0.188f,0.105f,0.882f}},{2347,{-0.188f,0.105f,0.882f}}}};
    P offset=knee?(rt?profile(leadShin,f):profile(trailShin,f)):
                  (rt?profile(leadHeel,f):profile(trailHeel,f));
    // Settle horizontal travel before the soles load up. Clamp the
    // end knots exactly so a centred tangent cannot pull a planted
    // heel a few millimetres forward and back again.
    float landing=rt?2312.f:2345.f;
    float rise=rt?2284.f:2312.f;
    if(!knee){
        if(f<=rise)offset=rt?leadHeel.front().second:trailHeel.front().second;
        if(f>=landing)offset=rt?leadHeel.back().second:trailHeel.back().second;
        if(f>landing-2.5f&&f<landing){
            float t=lerp(f,landing,step(landing-2.5f,landing));
            P floor=rt?profile(leadHeel,t):profile(trailHeel,t);
            offset.x=floor.x;
            offset.z=floor.z;
        }
        offset.y+=rt?.006f*window(2305,2309,2311,2312):.014f*window(2334,2338,2343,2345);
    }
    return lerp(origin,anchored(P{0.f,280.f,2528.f}+offset),w);
}
void bootFollow(bool rt,float& angle,float& load)const{
    float w=window(2279,2284,2915,2933);
    if(w<=0.f)return;
    static constexpr std::array<std::pair<float,P>,8> leadTilt={{
        {2279,{-1.624f,0.f,0.f}},{2288,{-1.665f,0.f,0.f}},
        {2295,{-1.512f,0.f,0.f}},{2299,{-1.146f,0.f,0.f}},
        {2302,{-0.549f,0.f,0.f}},{2306,{0.028f,0.f,0.f}},
        {2309,{0.013f,0.f,0.f}},{2312,{0.f,0.f,0.f}}}};
    static constexpr std::array<std::pair<float,P>,10> trailTilt={{
        {2279,{-1.779f,0.f,0.f}},{2309,{-1.779f,0.f,0.f}},
        {2316,{-1.589f,0.f,0.f}},{2324,{-1.333f,0.f,0.f}},
        {2331,{-1.235f,0.f,0.f}},{2335,{-0.968f,0.f,0.f}},
        {2339,{-0.537f,0.f,0.f}},{2342,{-0.157f,0.f,0.f}},
        {2345,{0.f,0.f,0.f}},{2348,{0.f,0.f,0.f}}}};
    float tilt=rt?profile(leadTilt,f).x:profile(trailTilt,f).x;
    if(!rt)tilt+=.089f*window(2333,2337,2341,2345);
    if(f>=(rt?2312.f:2345.f))tilt=0.f;
    angle=lerp(angle,tilt,w);
    load=lerp(load,rt?step(2311,2312):step(2344,2345),w);
}
