// Dump only the final hand vertices from the production path. Do not enable
// RENDER_HAND_ATTRIBUTES here. That switch changes the material field only.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <iostream>
#include "body.hpp"
#ifdef RENDER_HAND_ATTRIBUTES
#error "The inspection build requires the unencoded material id 55"
#endif

static void require(bool ok, const char* msg) {
    if (!ok) throw std::runtime_error(msg);
}

int main(int argc,char**argv) try {
    std::ifstream cache("assets/wardrobe/hands.bin",std::ios::binary);
    uint32_t head[4]={};
    require(bool(cache.read(reinterpret_cast<char*>(head),sizeof head)), "Cannot read hand header");
    const auto n=head[0],m=head[1];
    require(n && m && n<25000 && m<50000, "Invalid hand topology");
    std::vector<Face> ref(m);
    require(bool(cache.read(reinterpret_cast<char*>(ref.data()),m*sizeof(Face))), "Missing triangle list");
    std::ifstream path("work/path.bin",std::ios::binary);
    Actor actor;
    std::vector<double> world(size_t(2)*n*3);
    for(int arg=1; arg<argc; ++arg) {
        const double f=std::stod(argv[arg]);
        const int64_t k=std::llround(f*2.);
        require(k>=0 && std::abs(f*2.-k)<1.e-6,"Expected whole or half source frame");
        path.seekg(k*sizeof(Frame),std::ios::beg);
        Frame q{};
        require(bool(path.read(reinterpret_cast<char*>(&q),sizeof q)),"Missing frame");
        require(std::abs(q.f-f)<.0001,"Frame numbering mismatch");
        actor.build(q);
        // uniform() emits upper(-1), then upper(+1). Verify both contiguous
        // vertex domains AND the face order before reusing the cache topology.
        uint32_t first[2]={},vertices=0,faces[2]={};
        for(uint32_t i=0;i<actor.v.size();i++) {
            auto &v=actor.v[i];
            if(v.m!=55.f)continue;
            const auto side=vertices/n;
            require(side<2,"Unexpected third hand");
            if(vertices%n==0)first[side]=i;
            require(i==first[side]+vertices%n,"Non-contiguous hand vertex indices");
            // The renderer stores points relative to the camera origin but
            // already rotated into world axes. Add eye in double precision.
            world[3*vertices]=double(q.x)+v.p.x;
            world[3*vertices+1]=double(q.y)+v.p.y;
            world[3*vertices+2]=double(q.z)+v.p.z;
            ++vertices;
        }
        require(vertices==2*n,"Did not find exactly two hands");
        for(auto t:actor.tri) {
            if(actor.v[t.i].m!=55.f)continue;
            const auto side=t.i>=first[1]?1:0;
            require(faces[side]<m,"Unexpected triangle count");
            const auto r=ref[faces[side]++];
            require(t.i-first[side]==r.i && t.j-first[side]==r.j && t.k-first[side]==r.k,
                    "Renderer and cache hand triangles diverge");
        }
        require(faces[0]==m && faces[1]==m,"Hand triangle count mismatch");
        require(std::fwrite(world.data(),sizeof(double),world.size(),stdout)==world.size(),"Vertex stream error");
        std::fflush(stdout);
    }
    return 0;
} catch(const std::exception&err) {
    std::cerr<<"actor_hands: "<<err.what()<<"\n";return 2;
}
