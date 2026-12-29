// Include inside Actor, replacing its existing herd() method. Form supplies shell/ball/line.
// Animal locations are keyed to the three scatter events in the supplied sequence.
void herd(){
    if(q.scene!=1)return;
    struct Group{float z, side; int count;};
    const Group groups[]={{748,15,1},{768,10,1},{782,17,1},{793,8.5f,1},{813,-18,1},
                          {916,15,10},{938,-13,27},{953,15,26},{972,-18,9},
                          {1168,13,24},{1182,-16,15},{1221,-12,22},{1237,17,13}};
    auto terrain=[](float x,float z){
        return 1.3f*sinf(.018f*z+.014f*x)+2.8f*sinf(.011f*z-.023f*x)+
               .5f*cosf(.036f*z+.037f*x)+.3f*sinf(.053f*z-.007f*x);
    };
    auto lane=[](float z){return 19*sinf(.0057f*z)+.032f*z;};
    std::mt19937 rng(47138u);
    auto rand01=[&](){return std::generate_canonical<float,23>(rng);};
    std::vector<P> spread;
    for(const Group &g:groups){
        const bool tall=g.count==1;
        const float sign=g.side>0?1.f:-1.f;
        for(int index=0;index<g.count;index++){
            // Scatter in uneven elliptical groups. Keep individual footprints apart.
            float x0=lane(g.z)+g.side,z0=g.z;
            if(!tall){
                for(int k=0;k<80;k++){
                    float theta=rand01()*2*PI;
                    float radius=sqrtf(rand01());
                    z0=g.z+radius*sinf(theta)*(8.7f+.174f*g.count);
                    x0=lane(z0)+g.side+radius*cosf(theta)*7.05f;
                    bool clear=true;
                    for(P other:spread){
                        float dx=(other.x-x0)/2.91f,dz=(other.z-z0)/1.68f;
                        if(dx*dx+dz*dz<1.f){clear=false;break;}
                    }
                    if(clear)break;
                }
            }
            spread.push_back({x0,0,z0});
            const bool zebra=!tall && rand01()<(g.z<1000?.41f:.25f);
            float variation=rand01(),mood=rand01(),rest=rand01(),jitter=rand01();
            float scale=tall?(.83f+.19f*variation):(.825f+.255f*variation);
            const float ma=tall?67.f:zebra?68.f:65.f;
            // Exact inverse of the camera's z polynomial. The reaction front follows the flyby.
            float pass=3542.f+(7.7f-sqrtf(7.7f*7.7f-4*.0092f*z0))/(2*.0092f);
            float age=(f-pass)*(1001.f/24000.f);
            float angle=(.44f-jitter)*.37f+.23f*sinf(z0*.049f)+(tall?.48f*(mood-.51f):0.f);
            float speed=tall?1.83f+.58f*mood:6.4f+.8f*mood+.036f*fabsf(g.side);
            auto travel=[](float u){
                float w=max(0.f,u+.93f);
                return w*w/(w+.83f);
            };
            float stride=travel(age),flow=sm(-.93f,-.15f,age);
            float advance=(stride-travel(0))*speed;
            P forward{sign*cosf(angle),0,sinf(angle)}, across=cross(axisY,forward);
            float x=x0+forward.x*advance,z=z0+forward.z*advance;
            P feet=P{x,terrain(x,z),z}-eye;
            float range=len(feet);
            if(range>447.f)continue;
            bool close=range<66.f, near=range<145.f;
            int detail=close?9:near?6:4;
            float phase=2*PI*(rest+stride*(tall?.73f:2.16f+.3f*mood));
            float bounce=(tall?.026f:.063f)*flow*sinf(phase*2-.2f);
            float h=tall?2.26f:zebra?1.114f:1.064f;
            auto pt=[&](float fwd,float height,float offset=0.f){
                return feet+scale*(forward*fwd+axisY*height+across*offset);
            };
            U first=U(v.size());
            float back=h+bounce;
            float bodyLength=tall?1.2f:.86f;
            float bri=tall?1.22f:1.f;
            float hump=tall?.17f:zebra?.061f:.143f;
            // A continuous ribcage, flank and sloping quarters.
            auto chest=[&](float fwd,float rise,float depth,float width){
                return Ring{pt(fwd*bodyLength,back+rise),depth*scale*bri,width*scale*bri};
            };
            shell({chest(-1.01f,.027f,.019f,.013f),chest(-.944f,.047f,.181f,.167f),
                   chest(-.783f,.045f,.289f,.246f),chest(-.56f,.01f,.325f,.293f),
                   chest(-.33f,-.037f,.326f,.271f),chest(-.053f,-.021f,.383f,.311f),
                   chest(.273f,.0f,.39f,.304f),chest(.531f,.039f,.398f,.286f),
                   chest(.722f,hump*.51f,.341f,.241f),chest(.866f,hump,.223f,.182f),
                   chest(.944f,hump,.023f,.02f)},axisY,ma,.5,detail+2);
            float nod=.057f*sinf(phase-.54f)*flow+.031f*sinf(t*4+rest*6);
            float neckBase=back+hump;
            float headY=neckBase+(tall?1.994f:zebra?.559f:.129f)+nod;
            float headX=tall?1.456f:zebra?1.119f:1.244f;
            float turn=(rest-.5f)*.28f+.069f*sinf(jitter*8+t*3.f);
            P base=pt(bodyLength*.56f,neckBase);
            P chin=pt(headX,headY,turn);
            P neck=lerp(base,chin,.61f)+axisY*scale*(tall?.135f:zebra?.091f:.106f);
            shell({{base,.29f*scale,.356f*scale},
                   {lerp(base,neck,.46f),.216f*scale,.291f*scale},
                   {neck,.16f*scale,.211f*scale},
                   {lerp(neck,chin,.72f),.108f*scale,.148f*scale},
                   {chin,.113f*scale,.126f*scale}},across,ma,.38,detail);
            // Mane and profile. The head tapers from the brow to the nostrils.
            P bridge=pt(headX+.172f,headY-.084f,turn*1.31f);
            P nose=pt(headX+(tall?.427f:.319f),headY-(tall?.146f:.229f),turn*1.51f);
            float skull=tall?1.18f:1.f;
            P rear=chin-forward*(.104f*scale);
            shell({{rear,.048f*scale,.058f*scale},{chin,.139f*scale*skull,.174f*scale*skull},
                   {bridge,.117f*scale,.156f*scale},{nose,.083f*scale,.086f*scale}},
                  across,tall?67.f:zebra?68.f:66.f,.4f,detail);
            ball(nose,forward*.121f*scale,across*.099f*scale,axisY*.091f*scale,69,.33,3,detail);
            if(near){
                P mane=norm(cross(chin-base,across));if(mane.y<0)mane=-mane;
                shell({{base+mane*(.31f*scale),.033f*scale,.064f*scale},
                       {neck+mane*(.205f*scale),.031f*scale,.089f*scale},
                       {chin+mane*(.116f*scale),.026f*scale,.043f*scale}},across,66,.5,4);
            }
            for(float a:{-1.f,1.f}){
                P ear=chin+scale*(across*a*.082f+axisY*.106f);
                P tip=ear+scale*(across*a*(tall?.205f:.103f)+axisY*.135f-forward*.055f);
                if(near){
                    shell({{ear,.019f*scale,.029f*scale},{lerp(ear,tip,.48f),.042f*scale,.03f*scale},
                           {tip,.004f*scale,.005f*scale}},forward,ma,.45,4);
                    if(close)orb(chin+scale*(across*a*(tall?.143f:.123f)+forward*.087f+axisY*.031f),
                                 scale*.022f,70,.2,3,5);
                    if(tall){
                        P end=ear+scale*(axisY*.214f+forward*.037f);
                        line(ear,end,.047f*scale,.022f*scale,69,.16f,5);
                        orb(end,scale*.032f,66,.2,3,4);
                    }else if(!zebra){
                        P out=ear+scale*(across*a*.215f-axisY*.075f);
                        shell({{ear,.062f*scale,.047f*scale},{out,.04f*scale,.038f*scale},
                               {out+scale*(axisY*.137f+across*a*.081f),.024f*scale,.021f*scale},
                               {out+scale*(axisY*.22f+across*a*.039f),.003f*scale,.002f*scale}},forward,71,.27,4);
                    }
                }
                for(float b:{-1.f,1.f}){
                    // Stance travels backwards relative to the body. Swing clears the ground,
                    // with separate offsets for the leading foot and the second pair.
                    bool fore=b>0;
                    float leg=phase+(fore?0:PI)+(a<0?(tall?PI:1.14f):0);
                    float strideX=(tall?.43f:.589f)*flow*cosf(leg)+.092f*(a*b+rest-.45f);
                    float height=.268f*flow*max(0.f,-sinf(leg));
                    float ox=bodyLength*(fore?.55f:-.628f);
                    P hip=pt(ox,back+.011f,.158f*a*bri);
                    P foot=pt(ox+strideX+.061f*b,height+.018f,.196f*a*bri);
                    foot.y+=terrain(x+(foot.x-feet.x),z+(foot.z-feet.z))-terrain(x,z);
                    P wrist=lerp(hip,foot,.389f)+forward*(scale*(fore?-.073f:.168f));
                    P knee=lerp(hip,foot,.588f)+forward*(scale*(fore?.084f+height*.65f:-.089f-height*.72f));
                    P ankle=lerp(knee,foot,.826f)-forward*(.066f*scale);
                    auto link=[&](P p,float w,float e){return Ring{p,w*bri*scale,e*bri*scale};};
                    shell({link(hip,.121f,.193f),
                           link(lerp(hip,wrist,.43f),.114f,fore?.131f:.155f),
                           link(wrist,.059f,.087f),link(knee,.048f,.056f),
                           link(lerp(knee,ankle,.69f),.03f,.032f),link(ankle,.036f,.042f),
                           link(foot,.033f,.044f)},across,ma,.51,close?6:4);
                    if(near){
                        P toe=foot+forward*.014f*scale;
                        shell({link(toe+axisY*.066f*scale,.039f,.047f),
                               link(toe,.05f,.071f),link(toe-axisY*.032f*scale,.051f,.069f)},across,66,.21,4);
                    }
                }
            }
            P dock=pt(-.925f*bodyLength,back+.096f);
            P knot=dock+scale*(-forward*(.17f+.31f*flow)-axisY*.414f+across*(.123f*sinf(phase+.92f)));
            P tuft=knot+scale*(-forward*.122f-axisY*.24f+across*(.11f*sinf(phase+.36f)));
            shell({{dock,.038f*scale,.034f*scale},{knot,.019f*scale,.022f*scale},
                   {lerp(knot,tuft,.6f),.044f*scale,.046f*scale},{tuft,.008f*scale,.009f*scale}},axisY,66,.26,4);
            // Local coat coordinates move with the animal instead of sliding over world space.
            for(U i=first;i<v.size();++i){
                P local=(v[i].p-feet)/scale;
                v[i].u=dot(local,across);v[i].v=local.y-bounce;v[i].aux=dot(local,forward);
            }
        }
    }
}
