// Motion-resolved crust fragments. Wind, launch cone and gravity are world-space.
void footFragments(Actor& actor,const Frame& q){
    if(q.f<=1269.4f||q.f>1518.f)return;
    for(int j=0;j<4;++j){
        float event=j==0?1269.4f:j==1?1320.04f:j==2?1376.75f:1460.21f;
        float frameAge=q.f-event;
        if(frameAge<.025f||frameAge>52.f)continue;
        P origin=j==0?P{0,0,35.08f}:j==1?P{-1.6f,0,235.08f}:j==2?P{5,0,595.08f}:P{-7,0,1395.67f};
        std::mt19937 tool(59621+73*j);
        auto randF=[&](){return std::generate_canonical<float,22>(tool);};
        float scale=j==0?.547f:j==1?.86f:j==2?1.47f:1.21f;
        for(int i=0;i<327;i++){
            float angle=randF()*6.28318531f,delay=randF()*1.664f,depth=randF(),width=randF();
            float speed=randF(),lift=randF(),shape=randF(),size=randF(),incline=randF();
            float t=(frameAge-delay)*1001.f/24000.f;
            if(t<0)continue;
            float dr=.613f+.58f*depth+scale*(2.9f+36.47f*speed)*(1.f-expf(-2.96f*t));
            float h=scale*(6.7f+78.7f*lift)*(1.f-expf(-2.66f*t))-4.9f*t*t;
            if(j==2){
                dr*=.71f+.22f*incline;
                h*=.63f+.37f*speed;
            }
            P p=origin+P{cosf(angle)*dr-1.37f*t,h,sinf(angle)*dr+.13f*t}-actor.eye;
            float r=(.011f+.148f*powf(size,2.87f))*scale;
            r*=(1.f-sm(26.f,51.f,frameAge))*(j==2?.81f:1.f);
            if(h<0||len(p)<r*2.6f+.43f||r<.001f)continue;
            P x=rotY(rotZ(axisX,(incline+.082f*frameAge)*6.2831853f),angle);
            P y=norm(cross(x,axisZ));P z=norm(cross(x,y));
            actor.ball(p,x*r,y*(r*(.25f+.621f*shape)),z*((.47f+.864f*width)*r),
                       width<.43f?77.f:75.f,depth,4,6,.47f);
        }
    }
}
