    // Slow mass release is spatially separate from the fast frost fragments.
    // The first debris breaks ahead of the camera as the crest fails in shear.
    void ejecta(P path,P right,P up){
        if(f<1953.5f || f>2076.f)return;
        std::mt19937 generator(364073);
        auto R=[&](){return std::generate_canonical<float,23>(generator);};
        for(int i=0;i<1654;i++){
            const bool spire=i<460;
            float launch=R(),theta=2.f*PI*R(),slope=R(),weight=R(),stone=R();
            float rate=R(),gamma=R(),drift=R(),spin=R(),tint=R(),factor=R();
            float a=f-(spire?1954.19f+4.78f*launch:1956.87f+3.23f*launch+.46f*weight);
            if(a<=0)continue;
            P radial=right*cosf(theta)+up*sinf(theta);
            P tangent=up*cosf(theta)-right*sinf(theta);
            P base=spire?P{-17.f,386.f,2336.f}:P{-15.95082f,349.f,2360.f};
            float size=spire?.042f+powf(weight,5.5f)*1.38f:.023f+powf(weight,5.25f)*1.17f;
            float radius=(spire?19.2f:7.3f)*sqrtf(slope);
            P pos=base+radial*radius+path*((factor-.5f)*(spire?11.f:3.54f));
            float T=a*.0417083333f;
            float speed=(1.f-.37f*weight)*(.51f+1.66f*rate);
            P velocity=radial*(speed*(spire?11.f:24.3f))+path*(speed*(spire?8.5f:18.f)+5.f*factor)+tangent*((drift-.5f)*10.3f);
            velocity.y+=(spire?19.1f:11.47f)*(1.25f-.31f*weight+.74f*gamma);
            float distance=T/(1.f+(.14f+.34f*(1.f-weight))*T);
            P local=pos+velocity*distance-axisY*(4.905f*T*T)-eye;
            float visible=1.f-sm(2.36f,4.26f,T);
            if(len(local)<1.2f+size||local.y+eye.y<278.f||visible<.003f)continue;
            float turn=6.28318531f*spin+T*(2.5f+10.1f*stone);
            P u=radial*cosf(turn)+path*sinf(turn);
            P w=cross(u,tangent);
            P r=tangent*cosf(turn*1.04f)+w*sinf(turn*1.04f);
            P s=cross(u,r);
            float radiusSz=visible*size*sm(-.02f,.31f,a);
            float kind=stone<.49f?77.f:75.f;
            if(radiusSz<.094f){
                if(radiusSz>.001f)swipe(local,u*(radiusSz*1.6f),r*(radiusSz*.678f),kind,tint);
            }else{
                ball(local,u*(radiusSz*(1.2f+.41f*factor)),r*(radiusSz*(.41f+.43f*rate)),s*radiusSz*.736f,kind,tint,4,6,.65f);
            }
        }
    }
    // Oblique lenses of schist and compressed snow disintegrate in sequence.
    // Never leave a perfectly clear, circular view all the way through solid rock.
    void splinters(P path,P right,P up){
        if(f<1950.f || f>1968.f)return;
        std::mt19937 gen(693417);
        auto R=[&](){return std::generate_canonical<float,22>(gen);};
        for(int j=0;j<4;j++){
            float z=6.82f+9.63f*j, hit=1952.058f+.1202f*z+.000155f*z*z;
            P origin=P{-21.f,371.f,2316.f}-eye+path*(z*1.1239f);
            for(int i=0;i<236;i++){
                float x=R()*10.84f-5.42f,y=R()*11.88f-5.94f,seed=R(),mask=R(),ws=R(),pitch=R(),cell=R(),turn=R();
                if(j%2)x=-x;
                float radius=sqrtf(x*x+y*y);
                float plane=.52f*x+.288f*y+.3f*mask-.6f;
                float age=f-hit+.19f-.041f*radius-.136f*plane;
                if(age>5.f||radius>5.91f||radius<.94f||x+y*(j%2?.51f:-.325f)<-1.92f+2.47f*cell)continue;
                P axial=right*x+up*y;
                float T=max(0.f,age);
                float u=T/(1.f+T*.598f);
                P pos=origin+axial+path*plane+norm(axial)*(u*(2.36f+4.31f*seed))+path*(u*(3.83f+5.14f*ws));
                float sz=(.17f+powf(turn,1.32f)*.556f)*(1.f-.65f*sm(.15f,1.39f,age))*(1.f-sm(2.38f,5.f,age));
                if(len(pos)<sz*2.57f+.49f)continue;
                float b=(pitch-.5f)*1.7f+(5.77f*turn+1.44f)*u;
                P A=right*cosf(b)+up*sinf(b),B=cross(path,A);
                float rot=mask*1.2f+u*4.51f;
                P C=path*cosf(rot)+B*sinf(rot);
                float material=seed<.59f?75.f:77.f;
                ball(pos,A*sz*1.56f,cross(C,A)*sz*.58f,C*sz*.44f,material,cell,8,13,.446f);
            }
        }
    }

    void pressureFront(){
        if(f<1899.f||f>=2021.f)return;
        // A smoothly withdrawing surface layer hides the churned-up track
        // until it is actually reached. The edge bunches up, then crumbles.
        const int Nx=143,Nz=233;
        float lead=2464.f;
        if(f>1974.f){
            // Only the advancing pressure wave deforms the untouched snow.
            lead=2464.f+sm(1974.f,1976.31f,f)*(eye.z+1.26f-2464.f);
            lead+=sm(1976.5f,1986.f,f)*7.42f+sm(1986.f,2007.f,f)*2.81f;
        }
        if(lead>2537.f)return;
        U id=v.size();
        float hit=sm(1975.93f,1977.f,f)*(1-sm(1981.f,2003.f,f));
        for(int kz=0;kz<=Nz;kz++){
            float lz=float(kz)/Nz;
            for(int kx=0;kx<=Nx;kx++){
                float x=34.52f*(float(kx)/Nx-.5f);
                float Z=lead+(2538.7f-lead)*lz;
                float rel=Z-lead;
                float dz=.236f*sinf(2.61f*x)+.073f*cosf(6.43f*x)+.073f*sinf(.83f*f+1.11f*x);
                float z=Z+(1.f-sm(0.f,2.58f,rel))*dz;
                float px=x+.024f*(z-2499.f);
                float teeth=.021f*sinf(1.84f*px+.526f*z)+.036f*sinf(1.73f*px-1.17f*z)+.013f*cosf(4.85f*px+2.14f*z);
                float ripple=.213f*sinf(.337f*px+.372f*z+2.16f*teeth)+.186f*cosf(.63f*px-.274f*z+.89f*teeth)+teeth;
                float width=13.14f+.92f*sinf(.32f*z)+.94f*cosf(.43f*z);
                float mask=sm(2464.f,2475.f,z)*sm(2538.f,2526.7f,z)*sm(width+3.1f,width-4.62f,fabsf(px));
                float slope=.26f*sm(2498.5f,2478.f,z);
                float mound=.319f+1.92f*sm(2493.f,2519.f,z)+slope+ripple;
                float y=278.5f+(1.62f+mound)*mask;
                // Pull down a ragged front into the actual furrow underfoot.
                float ahead=sm(1975.f,1976.47f,f)*sm(7.4f,0.f,rel);
                y-=(1.16f+3.95f*sm(2495.7f,2521.6f,z)*sm(2533.7f,2526.74f,z))*ahead;
                y+=hit*(.28f+.748f*fabsf(teeth))*expf(-rel*rel*.65f);
                v.push_back({P{x,y,z}-eye,{},x,z,78.f,teeth});
            }
        }
        grid(Nz,Nx,id,true,false);
        if(hit<=.001f)return;
        std::mt19937 gen(274192);
        auto r=[&](){return std::generate_canonical<float,20>(gen);};
        for(int i=0;i<2164;i++){
            float x=r(),z=r(),h=r(),u=r(),w=r(),q=r(),m=r();
            float phase=fmodf(13.f+f*.083f+q,1.f);
            float xx=(.175f+.694f*x+1.86f*phase*w)*(i&1?1.f:-1.f);
            float zz=(1.4f+3.7f*z-7.35f*phase)*(.42f+.58f*hit);
            float yy=-ground+(.25f+2.82f*h)*(phase*1.6f-phase*phase+.043f)+.053f*sinf(5.f*phase+12.f*m);
            float sz=(.0011f+.027f*powf(u,5.f))*hit;
            P p={xx,yy,zz};if(len(p)<.51f||sz<.0009f)continue;
            P tangent=norm(P{xx,.43f+1.91f*m,-4.2f});
            P binormal=norm(cross(tangent,p));
            float r0=1.13f+.55f*sinf(2.13f*i+f*.56f);
            if(sz>.0043f){
                P dir=norm(tangent+binormal*(.73f*xx+.71f*sinf(f*.631f+q*13.f)));
                P b=norm(cross(dir,binormal));
                float thin=sz*(.25f+.34f*w);
                ball(p,dir*(sz*r0),b*thin,norm(cross(dir,b))*(sz*(.57f+.29f*m)),m>.176f?76.f:77.f,w,3,5,.47f);
            }else swipe(p,tangent*(sz*1.28f),binormal*.543f*sz,m>.187f?76.f:77.f,w);
        }
    }

