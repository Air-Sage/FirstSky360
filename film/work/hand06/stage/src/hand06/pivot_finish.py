from pivot import *
from arc import bank
# Constrain the correction before writing the pose track. It should not
# reproduce perspective foreshortening by unnaturally bending the thumb.
def calibrated(s):
    points=bank(.91)[4:123]
    assert np.linalg.norm(points[0])==np.linalg.norm(points[-1])==0. and abs(points).max()<.135
    line=',\n            '.join('{'+','.join(f'{t:.9f}f'for t in row)+'}'for row in points)
    start='        const float planted=side>0.f?'
    fix='''        // Small independent rotation of the thumb saddle joint, solved
        // on the original local, unloaded hand at each half frame.
        const bool nearIce=side>0.f&&f>2984.f&&f<3043.f;
        static constexpr P twists[]={
            POINTS
        };
        P stray={};float jcos=1.f,jsin=0.f;
        if(nearIce){
            float r=(f-2984.f)*2.f;int h=std::min(117,int(r));
            P w=lerp(twists[h],twists[h+1],r-h);
            float a=len(w);
            if(a>.0000001f){stray=norm(w);jcos=cosf(a);jsin=sinf(a);}
        }
'''.replace('POINTS',line)
    s=replace(s,start,fix+start)
    tag='            P p=place(x),skinNormal=place(nor);'
    transform='''            if(nearIce&&attr.thumb>.22f){
                const P origin={-.035f,-.014f,.022f};
                float q=sm(.22f,.92f,attr.thumb)*sm(8.f,60.f,data.rest[i].z);
                auto pivot=[&](P v){
                    return v*jcos+cross(stray,v)*jsin+stray*(dot(stray,v)*(1.f-jcos));
                };
                x=lerp(x,origin+pivot(x-origin),q);
                nor=norm(lerp(nor,pivot(nor),q));
            }
'''
    s=replace(s,tag,transform+tag)
    s=replace(s,'||thumbStart>0.f){','||thumbStart>0.f||nearIce){')
    s=replace(s,'max(thumbStart,thumbSeal)*sm(.1f,.8f,data.attributes[i].thumb)','max(max(thumbStart,thumbSeal),nearIce?window(2984,2996,3039,3043):0.f)*sm(.1f,.8f,data.attributes[i].thumb)')
    return s
def make():
    init()
    v=(src/'body.hpp').read_text()
    path=work/'qa/no-arc.hpp'
    if not path.exists():
        assert 'Small independent' not in v and 'float banking=' in v
        path.write_text(v)
    (src/'body.hpp').write_text(calibrated(path.read_text()))
    compile('src/hand06/load.cpp','work/studio/load/actor')
    with (work/'studio/load/motion.new').open('wb')as f:sp.run(['work/studio/load/actor'],stdout=f,cwd=lab,check=True)
    (work/'studio/load/motion.new').replace(work/'studio/load/motion.f32')
    sp.run(['bash','src/hand06/touch.sh'],cwd=lab,check=True)
    sp.run(['bash','src/build.sh'],cwd=lab,check=True)
if __name__=='__main__':make()
