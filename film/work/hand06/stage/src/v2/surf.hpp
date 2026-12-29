// Two pressure waves split off the shoulders. Use short-lived particles seeded
// in world space, rather than screen-space white points or a screen overlay.
void bowSpray(Actor& mesh,const Frame& q){
    if(q.scene!=2.f||q.f<3894.f||q.f>4040.f)return;
    std::mt19937 g(4319);
    auto R=[&](){return std::generate_canonical<float,21>(g);};
    const float f=q.f;
    const float phase=sm(3894.f,3925.f,f)*(1.f-sm(4014.f,4040.f,f));
    const float rush=sm(3969.f,3989.f,f)*(1.f-sm(3999.f,4020.f,f));
    float speed=.12f+.46f*phase+.53f*rush;
    for(int i=0;i<7268;++i){
        float side=i%2?-1.f:1.f;
        float clock=R(),shine=R(),splatter=R(),spread=R(),fan=R(),mask=R(),s=R();
        if(mask>speed)continue;
        float life=(.117f+.203f*spread);
        float age=fmodf((f-3893.f)*.04170833f+life*clock,life);
        float t=age/life;
        float z=2.34f+.61f*fan-(31.f+6.27f*spread)*age;
        float x=side*(.566f+.65f*s+age*(6.1f+9.8f*spread))+.11f*z*cosf(.005f*q.z);
        float y=(.127f+(.11f+.64f*rush)*spread+.13f*s)+age*(3.7f+17.4f*splatter)*(1.f-.63f*t)*(.61f+.4f*rush)-4.9f*age*age;
        P loc={x,y-q.y,z};
        float growth=sm(0.f,.214f,t)*(1.f-sm(.54f,1.f,t));
        float size=(.00075f+.0068f*powf(shine,4.5f))*(.38f+.66f*phase+.49f*rush)*growth;
        if(size<.000281f||y<0||fabsf(x)<.44f||len(loc)<.556f)continue;
        P velocity=norm(P{side*(1.27f+spread),2.37f*splatter*(1.f-t),-3.43f});
        P transverse=norm(cross(loc,velocity));
        float length=1.695f+1.839f*mask+.75f*growth;
        if(size>.00411f&&len(loc)<4.12f)
            mesh.ball(loc,velocity*size*length,transverse*size,cross(velocity,transverse)*size*.85f,79.f,fan,3,5,.064f);
        else mesh.swipe(loc,velocity*size*length*1.3f,transverse*size*.724f,79.f,fan);
    }
}

