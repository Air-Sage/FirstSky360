// The valley cut and the precise snow ledge share the same deposition
// layers. Both fragments use metres relative to the upper lip.
export const strata=` float hash(vec2 p){
   vec3 x=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
   x+=dot(x,x.yzx+33.33);
   return fract((x.x+x.y)*x.z);
 }
 float noise(vec2 p){
   vec2 q=floor(p),f=fract(p);
   f=f*f*(3.-2.*f);
   return mix(mix(hash(q),hash(q+vec2(1,0)),f.x),mix(hash(q+vec2(0,1)),hash(q+1.),f.x),f.y);
 }

 vec3 iceStrata(vec2 q,float depth){
   float w=length(fwidth(q));
   float a=noise(q*vec2(.39,1.6)),b=noise(q*vec2(1.6,5.7));
   float s=q.y+.29*sin(q.x*.59)+.15*sin(.48*q.y-q.x*.83)+a*.13+b*.05;
   float lamina=sin(6.*s)*.051+sin(13.2*s)*.029+sin(32.*s)*.015;
   float grain=noise(q*vec2(15.5,54.))-.5;
   float score=abs(fract(s*1.2+.1*b)-.5);
   float light=1.+lamina+.15*(a-.5)+.073*(b-.5)+.07*grain*(1.-smoothstep(.012,.1,w));
   light+=.068*(1.-smoothstep(.008,.027+w,score));
   vec3 color=mix(vec3(.40,.696,.785),vec3(.116,.303,.403),smoothstep(.05,8.6,depth));
   color*=light;
   float ch=depth+.083*(a-.5)+.037*(b-.5)+.017*grain;
   color=mix(vec3(.78,.881,.936),color,smoothstep(.09,.21,ch));
   color=mix(vec3(.038,.178,.237),color,smoothstep(.001,.023+.67*w,depth));
   return color;
 }
`
