"""Offline UV maps derived from the actual render material, no photographs."""
import numpy as np,subprocess as sp,sys,os
from pathlib import Path as P
def uv_split(uv):
    right=np.roll(uv,-1,axis=1)
    edge=(uv+right)*.5
    centre=np.broadcast_to(uv.mean(1)[:,None,:],uv.shape)
    return np.stack([uv,edge,centre,np.roll(edge,1,1)],axis=2).reshape(-1,4,2)
def generate(tag,side):
    from rig import Hand
    h=Hand();src=P('src')
    model=P('work/hand')/tag
    atlas=P('work/studio/atlas')
    atlas.mkdir(exist_ok=True)
    a=uv_split(h.uv);t=h.t2
    uv=np.vstack([a[:,(0,1,2)],a[:,(0,2,3)]])
    data=np.concatenate([uv,np.c_[h.rest,h.nail,h.warm][t]],axis=-1).astype('<f')
    np.save(model/'uv.npy',a.astype('f'))
    head=(src/'m_0base.metal').read_text()
    skin=(src/'m_4body.metal').read_text()
    head=head[:head.index('float fb(float2')]
    skin=skin[:skin.index('return {base,bump*')] + '''float grain=.62*pore+.28*fleck+.15*tone-.39*crease-.20*troughs-.39*pits+.41*hair;
    float level=.5+.45*grain*(1.-.82*nail)-.15*rim;
    return {base,bump,clamp(rough,.265,.61),.0,nail,level};
}
struct Coord {float x,y,z,n,w;};
struct Shade {uchar ch[9];};
inline float3 encodeRGB(float3 c){
    return select(1.055*pow(saturate(c),float3(1./2.4))-.055,12.92*c,c<.0031308);
}
kernel void bake(device Coord* coord [[buffer(0)]],device Shade* texture [[buffer(1)]],constant uint &first [[buffer(2)]],uint idx [[thread_position_in_grid]]){
    uint i=first+idx;
    Coord pt=coord[i];
    if(pt.w==0.){
        for(int j=0;j<9;j++)texture[i].ch[j]=0;
        return;
    }
    float3 uv=float3(pt.x,pt.y,pt.z);
    SkinLobes open=skinMaterial(uv,.073,float4(pt.n,0.,0.,pt.w));
    SkinLobes shut=skinMaterial(uv,.073,float4(pt.n,1.,.31,pt.w));
    float3 maps[3]={encodeRGB(open.diffuse),encodeRGB(shut.diffuse),float3(open.rough,open.fuzz,open.nail)};
    for(int k=0;k<3;k++)for(int j=0;j<3;j++)
        texture[i].ch[k*3+j]=uchar(round(255.*saturate(maps[k][j])));
}
'''
    code=atlas/'atlas.metal';code.write_text(head+skin)
    exe=atlas/'project'
    sp.run(['clang++','-std=c++17','-fobjc-arc','-framework','Metal','-framework','Foundation','-O3','src/hand06/atlas.mm','-o',exe],check=True)
    pbr='--pbr' in sys.argv
    maps=sp.check_output([exe,str(side),code]+(['pbr']if pbr else[]),input=data.tobytes())
    n=side*side*3
    labels=['ORM','Normal']if pbr else['Pigment','Flexion','Surface']
    assert len(maps)==len(labels)*n
    for j,name in enumerate(labels):
        f=model/(name+'.png')
        sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{side}x{side}','-i','-','-compression_level','7','-frames:v','1','-update','1',f],input=maps[j*n:(j+1)*n],check=True)
        print(f,round(f.stat().st_size/1.e6,2),'MB',flush=True)
if __name__=='__main__':generate(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 4096)
