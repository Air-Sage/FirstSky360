"""Local turntable with the tightly sampled poses from the headset rig."""
from pathlib import Path
import os,sys,json,base64,subprocess as sp
root=Path(__file__).resolve().parents[2]
os.chdir(root);sys.path.insert(0,str(root/'src/spatial'))
from suit import build
from shotcheck import movie,cv2
poses=[
 # native frame, in, out (inclusive), heading, camera elevation, range, teaching note
 [685,666,720,'出舱行走','身体重心随支撑脚向前移动，披风从两肩悬下。',20,3,3.65],
 [900,844,940,'雪原站定','观察肩宽、腰线、胸徽，以及长靴与披风的比例。',14,1,3.72],
 [977,942,1017,'掌心转腕','双手沿不同弧线抬起，拇指离开掌心。',12,8,1.53],
 [1070,1033,1150,'抬头蓄力','下颌抬起，肩头向下放松，胸徽贴着胸廓弯曲。',22,1,1.67],
 [1269,1250,1277,'起跳前压','小腿前倾，鞋底着地，髋部向后坐。',-69,6,3.07],
 [1321,1313,1335,'第一跃落地','第一跳结束，双脚压雪后再次起跳。',62,3,3.34],
 [1378,1368,1385,'第二跃落地','再次压低重心，膝与踝在同一个方向发力。',76,4,3.11],
 [1462,1456,1473,'第三跃落地','陷进卷起的雪幕，先接地再向上发力。',76,1,3.26],
 [1660,1608,1700,'迎风伸臂','视线前移，身体转成水平飞行。',32,21,3.53],
 [1910,1840,1932,'失速翻落','身体翻落，手肘随惯性散开。',112,22,3.58],
 [1952,1937,1962,'交叉格挡','前臂护在面前，掌指松开。山体遮挡时的防御姿势按设想补足。',5,10,2.14],
 [1964,1958,1977,'脱力下垂','穿出山脊后，双臂失去支撑，手腕被动下垂。',64,14,3.04],
 [2016,1977,2057,'贴沿缓气','身体随惯性滑到沿口下方，两脚稳住，披风随滑行速度降低而落下。',94,14,3.43],
 [2084,2047,2106,'指尖探出','左手仍撑在身前，右手一次伸到雪沿上。',-96,18,2.31],
 [2107,2083,2158,'右手扣沿','右腕落定，指尖抓住碎雪。头部仍在坑沿下。',-89,23,2.39],
 [2169,2155,2214,'右臂支撑','右掌扣稳，肩背抬起，左手接着找支点。',-84,19,2.82],
 [2232,2208,2254,'左手撑稳','左手向外张开压住雪沿，两肩共同承担身体重量。',-38,23,2.98],
 [2252,2220,2295,'双掌撑起','双手扣紧雪沿，上半身向前倾。左膝抵住雪沿时，重心留在掌根。',80,11,3.04],
 [2285,2252,2304,'跪直抬眼','双膝接过体重。先松开手，背部逐渐直起，再抬眼看向远处。',86,6,3.76],
 [2305,2284,2324,'提膝站起','重心留在左膝，右膝从外侧抬起，右脚掌转平。',64,12,3.64],
 [2312,2296,2331,'前脚落稳','右靴落地，身体前倾。左膝离开雪面，重量转到右脚。',-85,7,3.83],
 [2336,2316,2355,'后脚跟进','左臂向前摆，稳住重心。左脚从右腿后方跟上，披风随之扬起。',98,8,4.14],
 [2355,2316,2372,'坑沿站起','左脚落在右脚前方，双臂放松，抬眼望向山谷。',51,0,3.69],
 [2740,2682,2786,'转向阳光','从背面核对衣领、肩部褶皱和披风的下垂。',165,-3,3.69],
 [3040,2918,3233,'握拳抵地','右手四指先收，拇指留在食指外侧。拳锋先斜触雪面，肩膀再压上去。',50,7,2.45],
 [3233,3198,3249,'第二次起飞','重心上提，右拳离开雪面。',85,4,3.03],
 [3343,3290,3400,'音爆加速','双拳前伸，披风拉长，查看肩肘和手腕的衔接。',34,14,3.13],
 [3997,3943,4038,'贴水飞行','沿身体侧面核对水平方向的展臂与披风振幅。',101,17,3.93],
 [4526,4488,4546,'贴崖掠过','转动肩轴，在飞行中调整双臂。',143,31,4.03],
 [4559,4539,4588,'穿过石拱','由低掠转为拔升，检查穿过拱顶时的身体朝向。',73,16,3.72],
 [4590,4560,4614,'离谷上冲','左拳先越过头顶，肩膀逐渐回到眼睛后方。低头时能看见胸口。',83,3,4.52],
 [4617,4595,4646,'双臂展开','胳膊越过头顶，双手松开，手肘分向两侧。',11,4,4.65],
 [4647,4614,4695,'云顶悬停','双臂收拢，双腿伸展，披风逐渐回落。',-33,0,3.75],
 [4705,4680,4742,'冲向太空','抬头追上双手，身体由直立转回平飞。',67,10,4.14],
 [4777,4719,4840,'掠入轨道','在弧形地平线上方转向。',110,21,4.06]]
def slide_edges(grid,ix,iz,pack):
    """Native side samples for the approach. The last cell follows the cut."""
    import numpy as np
    x=grid[0,:,0]
    inner=x[ix[-1]]
    outer=x[(x>inner)&(x<=.97)]
    def ease(a,b,t):
        u=np.clip((t-a)/(b-a),0.,1.)
        return u*u*(3.-2.*u)
    # Keep both elbows and the trailing boots on the measured slope. The
    # narrow section returns before the crest and the close-up of the fist.
    z=grid[iz,0,2]-2528.
    width=inner+ease(-.32,-.69,z)*(.61-inner+(outer[-1]-.61)*ease(-3.,-10.,z))
    counts=[];radii=[];heights=[]
    for j,w in zip(iz,width):
        if w<=inner+.001:break
        r=np.r_[outer[outer<w-.001],w]
        y=np.interp(np.stack((-r,r),axis=1),x,grid[j,:,1])
        counts.append(len(r));radii.append(r);heights.append(y)
    return dict(rows=counts,x=pack(np.concatenate(radii)),
                y=pack(np.rint((np.concatenate(heights)-280.)*4000),'<i2'))

def make(test=False):
    d=build(test and 'existing' not in sys.argv,existing=test and 'existing' in sys.argv)
    if test and "existing" not in sys.argv:
        for item in poses:item[0]=min(d['time'],key=lambda f:abs(item[0]-f))
    from landing import field,pack
    import numpy as np
    grid=field();ix=np.flatnonzero(abs(grid[0,:,0])<=.437);iz=np.flatnonzero((grid[:,0,2]>=2494.5)&(grid[:,0,2]<=2531.5))
    path=np.fromfile('work/path.bin','f').reshape(-1,24)[::2]
    ice=dict(x=pack(grid[0,ix,0]),z=pack(grid[iz,0,2]-2528.),y=pack(np.rint((grid[iz[:,None],ix,1]-280.)*4000),'<i2'),track=pack(path[:,:3]))
    ice["slide"]=slide_edges(grid,ix,iz,pack)
    # Use the same two resident PBR maps as the spherical camera. The
    # interactive close-up is self-contained, even on a disconnected Mac.
    ice['crust']=['data:image/jpeg;base64,'+base64.b64encode(Path('assets',name).read_bytes()).decode()
                  for name in ('snow_02_Diffuse_2k.jpg','snow_02_nor_gl_2k.jpg')]
    film={}
    store=Path("work/hero/film");store.mkdir(exist_ok=True)
    stills=sorted(set(k[0] for k in poses)|{2975,2991,3004,3015,3024,3025,3030,3036,3040,3054,3114,3224,3225,3230,3232})
    for f in stills:
        path=store/f"{f}.jpg"
        if path.exists():film[f]="data:image/jpeg;base64,"+base64.b64encode(path.read_bytes()).decode("ascii")
    missing=[f for f in stills if f not in film]
    for f,im in movie(missing) if missing else ():
        cv2.imwrite(str(store/f"{f}.jpg"),im,[cv2.IMWRITE_JPEG_QUALITY,93])
        film[f]='data:image/jpeg;base64,'+base64.b64encode(cv2.imencode('.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,93])[1]).decode('ascii')
    lib=Path(os.getenv('NODE_PATH',str(Path.home()/'projects/icg-studio-vr/node_modules')))
    path=Path('work/hero/stage.js')
    sp.run([str(lib/'.bin/esbuild'),'src/v2/stage.js','--bundle','--minify','--legal-comments=inline','--format=iife',f'--outfile={path}'],check=True,env={**os.environ,'NODE_PATH':str(lib)})
    original=base64.b64encode(Path('work/orbits/reference.mp4').read_bytes()).decode('ascii')
    text=Path('src/v2/stage.html').read_text().replace('/*DATA*/',json.dumps(dict(poses=poses,suit=d,film=film,ice=ice,original=original),separators=(',',':'),ensure_ascii=False))
    text=text.replace('/*RUNTIME*/',path.read_text().replace('</script>','<\\/script>'))
    text+='<!-- '+(lib/'three/LICENSE').read_text()+' -->'
    out=Path('work/hero/test.html' if test else 'delivery/FirstFlight_Performer.html')
    out.with_suffix('.writing').write_text(text)
    os.replace(out.with_suffix('.writing'),out)
    print('Stage ready',out,out.stat().st_size)
if __name__=='__main__':make('test' in sys.argv)
