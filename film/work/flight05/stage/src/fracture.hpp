    // Shells of broken glacial ice in the measured world space of the two openings.
    // Voronoi cells agree at the boundaries at rest. There is no transparent bore
    // through the ridge until the incoming impact drives the cells apart.
    struct Plate {
        P center,spin;
        float seed,v,phase;
        std::vector<P> border;
    };
    std::array<std::vector<Plate>,2> iceCells;
    void tessellate(int k){
        auto& cells=iceCells[k];
        std::mt19937 rng(57041+137*k);
        auto r=[&](){return std::generate_canonical<float,22>(rng);};
        std::vector<P> sites;
        for(int i=0;i<491;i++)sites.push_back({18*r()-9,18*r()-9,0});
        for(int i=0;i<176;i++){
            float a=2*PI*r(),b=3.04f*sqrtf(r());
            sites.push_back({b*cosf(a),b*sinf(a),0});
        }
        for(P site:sites){
            std::vector<P> poly={{-9,-9,0},{9,-9,0},{9,9,0},{-9,9,0}};
            for(P other:sites){
                P N=other-site,mid=(other+site)*.5f;
                if(dot(N,N)<1e-11f)continue;
                std::vector<P> cut;
                P u=poly.back();float a=dot(u-mid,N);
                for(P p:poly){
                    float b=dot(p-mid,N);
                    if((a>0)!=(b>0))cut.push_back(lerp(u,p,a/(a-b)));
                    if(b<=0)cut.push_back(p);
                    u=p;a=b;
                }
                poly.swap(cut);
                if(poly.size()<3)break;
            }
            if(poly.size()<3)continue;
            P center{};
            for(P p:poly)center+=p;
            center=center/float(poly.size());
            // A layered non-planar face. Evaluated in the unbroken coordinate system.
            auto depth=[=](P p){
                float x=p.x,y=p.y;
                return .285f*sinf(.751f*x+1.515f*y+2.4f*k)+.174f*sinf(2.83f*x-.87f*y)+.093f*cosf(6.3f*x+2.1f*y)+.043f*sinf(21.f*y+7.7f*x);
            };
            center.z=depth(center);
            for(P& p:poly)p.z=depth(p);
            cells.push_back({center,norm(P{r()-.5f,r()-.5f,r()-.5f}),r(),r(),r(),poly});
        }
    }
    #include "v2/mass.hpp"
    void iceShatter(){
        if(f<1814.f||f>=2099.f)return;
        P path=norm(P{14.f,-61.f,122.f}),right=norm(cross(axisY,path)),up=cross(path,right);
        pressureFront();
        ejecta(path,right,up);
        splinters(path,right,up);
        for(int k=0;k<2;k++){
            float z=k?2358.28f:2317.62f;
            float trigger=k?1957.40f:1952.08f;
            P origin={-21.f+(z-2316.f)*14.f/122.f,371.f-.5f*(z-2316.f),z};
            if(len(origin-eye)>502.f)continue;
            if(iceCells[k].empty())tessellate(k);
            for(const Plate& s:iceCells[k]){
                float r=len(P{s.center.x,s.center.y,0});
                float a=(f-trigger)-.033f*r-.052f*s.phase;
                float T=max(0.f,a);
                float fast=T/(1.f+T*(k?.68f:1.48f));
                float size=(1.f-.65f*sm(1.14f,4.1f,T))*(1.f-sm(k?19.f:5.7f,k?31.f:8.6f,T));
                if(size<.001f)continue;
                float radial=fast*(5.41f+5.28f*s.v+1.58f*s.phase)/(1.f+r*.11f);
                float along=fast*((k?8.3f:7.64f)+4.8f*s.seed)-radial*.38f;
                P diag=norm(P{s.center.x,s.center.y,.0f});
                P center=(origin-eye)+s.center+diag*radial+path*along-axisY*(.008524f*T*T);
                if(T>0.f&&len(center)<.72f)continue;
                float angle=fast*(2.65f+4.31f*s.v)+T*.137f;
                float sa=sinf(angle),ca=cosf(angle);
                auto spin=[&](P q){return (q*ca+cross(s.spin,q)*sa+s.spin*dot(s.spin,q)*(1-ca))*size;};
                float m=k?74.f:73.f;
                float thick=.245f+.56f*s.seed;
                P back=P{0,0,thick};
                P c={0,0,-.051f-.113f*s.v};
                U b=v.size();U n=s.border.size();
                auto vertex=[&](P pos,float edge,float z){
                    v.push_back({center+spin(pos),{},edge,z,m,s.seed});
                };
                vertex(c,1,0);vertex(back,1,1);
                for(P p:s.border){
                    vertex(p-s.center,0,0);vertex((p-s.center)*.83f+back,0,1);
                }
                for(U j=0;j<n;j++){
                    U a=b+2+j*2,l=b+2+((j+1)%n)*2;
                    tri.push_back({b,l,a});tri.push_back({b+1,a+1,l+1});
                    tri.push_back({a,l,l+1});tri.push_back({a,l+1,a+1});
                }
            }
        }
        if(f<1952.12f||f>=2070.f)return;
        // Spalled splinters and ice dust. Each has an immutable launch time, size,
        // orientation and velocity. Subframe positions use the physical impact clock.
        std::mt19937 gen(104427);
        auto rnd=[&](){return std::generate_canonical<float,23>(gen);};
        for(int i=0;i<11960;i++){
            int kind=i<2280?0:i<5450?1:2;
            float pos=kind==0?1.5f:kind==1?42.4f:1.64f+40.8f*rnd();
            float b=rnd()*2*PI,wind=rnd(),grain=rnd(),launch=rnd(),toss=rnd(),shape=rnd(),turn=rnd(),scatter=rnd();
            float start=kind==0?1952.125f:kind==1?1957.485f:1952.114f+.1204f*pos+.0001494f*pos*pos;
            float age=f-start-(kind==2?.36f:.31f)*launch;
            if(age<0||age>(kind==2?4.3f:18.7f))continue;
            float radius=kind==2?4.87f-.63f*scatter:.39f+powf(toss,1.4f)*4.23f;
            float V=age/(1+age*.224f);
            float dr=kind==2?(-.7f-4.68f*turn):.64f+4.31f*wind;
            float r=radius+dr*V;
            P rad=cosf(b)*right+sinf(b)*up,tan=cosf(b)*up-sinf(b)*right;
            float advance=kind==2?V*(.74f+10.1f*wind):V*((kind==0?18.f:14.f)*scatter+3.75f);
            P p=P{-21.f,371.f,2316.f}-eye+path*(pos*1.123904f+advance)+rad*r+tan*(V*(shape-.5f)*2.4f);
            p.y-=.00853f*age*age;
            if(len(p)>76.f||len(p)<.48f)continue;
            float sz=(.00184f+powf(grain,6.1f)*.149f)*(kind==2?.68f:1.04f)*(1.f-sm(kind==2?2.4f:9.f,kind==2?4.3f:18.7f,age));
            if(sz<.00075f)continue;
            if(sz<.020f){
                P speed=norm(rad*dr+path*(scatter*6.f-8.1f)+up*.33f);
                swipe(p,speed*sz*(1.5f+2.96f*wind),norm(cross(speed,p))*sz*.57f,76.f,scatter);
            }else{
                float spin=age*(1.42f+3.77f*turn)+b;
                P A=rad*cosf(spin)+path*sinf(spin),B=tan,C=cross(A,B);
                ball(p,A*sz*(1.32f+shape),B*sz*(.31f+.33f*wind),C*sz*(.48f+.49f*toss),75.f,scatter,3,4,.435f);
            }
        }
    }
