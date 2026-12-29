// The open eyes are baked into the supplied face atlas. Move a lash edge
// across each iris, carrying upper-lid skin and preserving the canthi.
export function eyelidTrack(face){
 const smooth=(a,b,f)=>{const k=Math.max(0,Math.min(1,(f-a)/(b-a)));return k*k*(3-2*k)}
 const amount={value:0},rest={value:0},previous=face.onBeforeCompile
 face.customProgramCacheKey=()=>'eyelids2'
 face.onBeforeCompile=function(shader,renderer){
   previous.call(this,shader,renderer)
   shader.uniforms.eyeClosure=amount;shader.uniforms.browRest=rest
   shader.fragmentShader='uniform float eyeClosure,browRest;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
   #include <map_fragment>
   vec2 raw=vMapUv*640.;
   if(browRest>0.){
     vec2 glabella=raw-vec2(268.,103.);
     float lineWeight=1.-smoothstep(.25,1.23,length(glabella/vec2(65.,63.)));
     vec2 forehead=vec2(raw.x,54.+.52*glabella.y)/640.;
     vec3 flatSkin=texture2D(map,forehead).rgb;
     diffuseColor.rgb=mix(diffuseColor.rgb,.91*flatSkin,browRest*lineWeight*.625);
   }
   if(eyeClosure>0.){
     float side=raw.x<287.?-1.:1.;
     vec2 q=raw-(side<0.?vec2(174.,193.):vec2(404.,161.));
     float x=side*q.x/56.,y=q.y+.138*q.x;
     if(abs(x)<1.19 && abs(y)<36.){
       float arch=max(0.,1.-x*x),r=eyeClosure;
       float openLine=3.-22.0*arch+1.85*x;
       float seal=1.7+11.33*arch+.98*x-.74*side+1.26*x*arch;
       float seam=mix(openLine,seal,r);
       float weight=smoothstep(0.,.28,r)*(1.-smoothstep(.704,1.072,abs(x)));
       float above=smoothstep(openLine-11.,openLine+2.2,y);
       float below=1.-smoothstep(seam-.8,seam+3.,y);
       float h=(y-seam)/max(3.,seam-openLine+6.);
       vec2 skinUV=(raw+vec2(0.,45.-.63*y-3.*arch))/640.;
       vec3 skin=texture2D(map,skinUV).rgb;
       float lid=.425+.31*exp(-6.*(h+.441)*(h+.441))-.145*x*x-.043*arch;
       lid+=.085*exp(-26.*(x-.045)*(x-.045)-8.*(h+.57)*(h+.57));
       float line=y-(openLine*.712+1.8+1.54*x);
       lid*=1.-.251*exp(-.26*line*line);
       float lash=y-seam+(.23*sin(1.23*q.x)+.384*cos(1.76*q.x))*arch;
       float lashWidth=.173-.048*x;
       float band=.725*exp(-lashWidth*lash*lash)+.278*exp(-.011*lash*lash);
       float tuft=cos(1.83*q.x-.39*y+sin(.712*q.x));
       float fringe=exp(-.14*(lash-1.51)*(lash-1.51))*max(0.,tuft);
       float tear=exp(-123.*(x+.956)*(x+.956)-.024*y*y);
       diffuseColor.rgb=mix(diffuseColor.rgb,skin*lid,weight*above*below);
       diffuseColor.rgb*=1.-weight*.87*min(1.,band+.177*fringe);
       diffuseColor.rgb=mix(diffuseColor.rgb,skin*.55,tear*r*.665);
     }
   }`)
 }
 return f=>{
   rest.value=smooth(2796,2827,f)*smooth(2942,2918,f)
   amount.value=smooth(2367.61,2369.21,f)*smooth(2371.74,2369.53,f)
       +smooth(2427.42,2429.37,f)*smooth(2444,2437.1,f)
       +smooth(2602.14,2603.61,f)*smooth(2608.42,2604.91,f)
       +smooth(2649,2650.24,f)*smooth(2656.4,2654.1,f)
       +smooth(2806.7,2814.93,f)*smooth(2946,2938,f)
 }
}
