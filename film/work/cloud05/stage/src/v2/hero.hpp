// In-class anthropometric shaping. Frame 670 is the complete near-frontal
// stride, 685 and 1087 contribute shoulder/chest and collar constraints.
    float privateStance()const{
        float rest=1.f-max(fly,max(kneel,window(1800.f,1840.f,2356.f,2384.f)));
        return rest*sm(.81f,.39f,arm)*sm(1.23f,.58f,tilt);
    }
    float acromion()const{return .226f-.0217f*privateStance();}
    float shoulderR()const{return .095f-.0079f*privateStance();}
    // Smooth anatomical cross sections fixed to the shoulder girdle. Values
    // represent the inner sculpted layer under the flexible patterned skin.
    static P thorax(float h){
        static constexpr std::array<std::pair<float,P>,30> shape={{
            {-732,{1,1,1}},{-719,{67,67,71}},{-687,{121,111,113}},
            {-652,{159,129,127}},{-615,{173,135,136}},{-571,{177,132,134}},
            {-524,{168,122,122}},{-488,{161,117,116}},{-449,{154,116,112}},
            {-411,{153,118,112}},{-381,{156,120,115}},{-333,{165,128,121}},
            {-286,{178,135,125}},{-246,{187,146,131}},{-208,{198,158,136}},
            {-173,{204,172,139}},{-146,{210,180,141}},{-121,{215,181,146}},
            {-87,{220,175,148}},{-52,{224,161,149}},{-18,{229,144,145}},
            {0,{231,127,140}},{15,{228,114,137}},{32,{226,100,131}},
            {48,{207,87,121}},{59,{187,75,113}},{68,{159,62,96}},
            {75,{134,40,81}},{81,{85,18,52}},{83,{2,1,2}}}};
        return profile(shape,h*1000.f)*.001f;
    }
    float plateFlex=0.f;
    float pec(P dims,float h,float x)const{
        float a=fabsf(x),b=min(1.f,a/dims.x);
        float norm=powf(max(.0f,1.f-powf(b,2.236f)),.4472f);
        float pad=powf(max(.0f,1.f-powf(b,3.851f)),.25967f);
        float cap=sm(-.257f,-.148f,h)*sm(.071f,-.022f,h);
        // The profile keeps its volume and the crest stays seated through
        // horizontal flight. Only the very front of the cuirass compresses.
        float depth=(dims.y-.016f*plateFlex*cap)*lerp(norm,pad,.64f*cap);
        float d=0;
        // Clavicular arch, sternum, lower pectoral fold and axillary tendon.
        float arch=h-.010f+.42f*a-.18f*max(.0f,a-.071f);
        d+=.0046f*bump(arch,.016f)*bump(a-.103f,.077f);
        d-=.0023f*bump(arch+.019f,.011f)*bump(a-.104f,.079f);
        d+=.0096f*bump(a-.091f,.064f)*bump(h+.139f,.082f);
        d-=.0047f*bump(a,.016f)*bump(h+.137f,.109f);
        float pecEdge=h+.208f-.46f*max(.0f,a-.093f);
        d-=.0078f*bump(pecEdge,.013f)*bump(a-.088f,.068f);
        d+=.0056f*bump(pecEdge-.022f,.018f)*bump(a-.106f,.061f);
        d+=.005f*bump(a-.164f-h*.05f,.017f)*bump(h+.122f,.072f);
        // Paired rectus groups with slightly offset tendinous intersections.
        float s=h+.079f*a+(x<0.f?-.0037f:.002f);
        float band=bump(a-.041f,.038f);
        d+=band*(.012f*bump(s+.244f,.035f)+.0128f*bump(s+.313f,.037f)+
                 .0104f*bump(s+.379f,.036f)+.0074f*bump(s+.444f,.046f));
        d-=.0041f*bump(a,.008f)*bump(h+.342f,.115f);
        float slant=a+.164f*h-.031f;
        d-=.0043f*bump(slant,.011f)*bump(h+.314f,.119f);
        d+=.0065f*bump(slant-.034f,.027f)*bump(h+.369f,.099f);
        float ribs=bump(a-.143f,.039f)*bump(h+.248f,.082f);
        d+=.0033f*ribs*cosf((h-.67f*a)*131.53f);
        // Side panel is an integral raised rib on the suit.
        float side=a-(.109f+.063f*sm(-.423f,-.178f,h));
        d+=(.0029f*bump(side,.0052f)+.0016f*bump(side-.013f,.0051f))*sm(-.479f,-.453f,h)*sm(-.069f,-.197f,h);
        return depth+d*sm(.012f,.074f,depth);
    }
