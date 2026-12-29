"""Sample decoded HEVC frame numbers in actual 3D directions for visual quality checks."""
from pathlib import Path
import cv2,math,numpy as np,json,subprocess as sp,sys,os
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
out=Path('work/views');out.mkdir(exist_ok=True)
fps=24000/1001
WIDTH=3456
HEIGHT=WIDTH//2
PANO=Path('delivery/FirstFlight_8K_360.mp4')
def decode(file,keys,w=WIDTH,hw=True):
    framebytes=w*(w//2)*3
    filt='select='+'+'.join('eq(n\\,%d)'%i for i in keys)+f',scale={w}:-2:flags=area:in_color_matrix=bt709,format=bgr24'
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','4']
    if hw:cmd+=['-hwaccel','videotoolbox']
    cmd+=['-i',str(file),'-map','0:v:0','-filter_threads','4','-vf',filt,'-fps_mode','passthrough','-an','-f','rawvideo','-']
    job=sp.Popen(cmd,stdout=sp.PIPE)
    try:
        for i in keys:
            data=job.stdout.read(framebytes)
            if len(data)!=framebytes:raise RuntimeError('No complete frame for '+str(i))
            yield i,np.frombuffer(data,'uint8').reshape(w//2,w,3)
        if job.stdout.read(1) or job.wait()!=0:raise RuntimeError('decode length')
    finally:
        if job.poll() is None:job.terminate();job.wait()
@lru_cache(maxsize=14)
def rays(yaw,tilt,w,h,hfov):
    y,x=np.indices((h,w),dtype='f')
    r=2*math.tan(math.radians(hfov*.5))/w
    x=(x+.5-.5*w)*r;y=(.5*h-y-.5)*r
    c=math.cos(math.radians(tilt));s=math.sin(math.radians(tilt))
    z=c-s*y;Y=s+c*y
    m=WIDTH*np.mod(.5+np.arctan2(x,z)/(2*math.pi)+yaw/360.,1.)-.5
    n=HEIGHT*(.5-np.arctan2(Y,np.hypot(x,z))/math.pi)-.5
    return cv2.convertMaps(m.astype('f'),np.clip(n,0,HEIGHT-1).astype('f'),cv2.CV_16SC2)
def view(image,yaw,tilt,w=448,h=252,fov=102):
    coords=rays(yaw,tilt,w,h,fov)
    return cv2.remap(image,coords[0],coords[1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
def label(image,n,sub):
    i=np.pad(image,((0,23),(0,0),(0,0)),constant_values=15)
    cv2.putText(i,f'F{n:04d}   {n/fps:06.2f} s   {sub}',(10,len(i)-6),cv2.FONT_HERSHEY_SIMPLEX,.42,(237,233,226),1,cv2.LINE_AA)
    return i
def save(name,items,cols):
    rows=math.ceil(len(items)/cols);arr=list(items)+[np.full_like(items[0],15)]*(rows*cols-len(items))
    sheet=np.vstack([np.hstack(arr[j*cols:(j+1)*cols]) for j in range(rows)])
    cv2.imwrite(str(out/(name+'.jpg')),sheet,[cv2.IMWRITE_JPEG_QUALITY,92])
def check(file,extended=False,clip_start=None):
    from views_guide import choices
    manifest=[]
    tour={point[0]:point for point in choices}
    lift=lambda n:n+(96 if n>1952 and extended else 0)
    score=json.load(open('work/score.json'))['groups']
    # Representative frames of all 46 shots. Also check entrances and exits.
    hero=json.loads(Path('src/theater/anchors.json').read_text())
    assert all(g['f']<=f<g['e'] for f,g in zip(hero,score))
    anchors={lift(v):i for i,v in enumerate(hero)}
    angles={lift(i) for i in [0,155,259,655,977,1294,1468,1602,1818,1900,1951,1952,1953,1974,2111,2244,2536,2715,2844,3036,3134,3229,3314,3430,3541,3542,3658,3793,3872,3940,4007,4050,4233,4350,4526,4559,4590,4647,4719,4811,4880]}
    bridge=[1948,1950,1951,1952,1953,1955,1960,1965,1975,1990,2006,2017,2025,2034,2040,2045,2048,2049,2054,2069,2070,2071] if extended else list(range(1949,1975))
    angles.update([2107,2152,2172,2232,2252,2268,2285,2312,2355,2411,2685,2942,3059,3100,3234,3343,3479,3488,3493,3496,3497,3498,3502,3507,3514,3554,3818,3956,4198,4302,4452,4576,4589,4591,4602,4650])
    keys=sorted(set(anchors)|angles|set(bridge)|set(tour))
    if clip_start is not None:
        global out
        out=out/'sample';out.mkdir(exist_ok=True)
    if clip_start is not None:
        keys=[i for i in keys if clip_start<=i<clip_start+618]
    rows=[];overall=[];ice=[];data=[]
    cols=[(0,0),(90,0),(180,-18),(-90,0),(0,80),(0,-76)]
    start=clip_start or 0
    for idx,(x,im) in enumerate(decode(file,[v-start for v in keys],hw='--cpu' not in sys.argv)):
        n=x+start
        if n in anchors:
            which=anchors[n]+1
            overall.append(label(view(im,0,0),n,'shot %02d'%which))
            cv2.imwrite(str(out/f'pov_{which:02d}.jpg'),view(im,0,0,624,351),[cv2.IMWRITE_JPEG_QUALITY,90])
            if which==34:cv2.imwrite(str(out/'pov_cover.jpg'),view(im,0,0,1584,792,112),[cv2.IMWRITE_JPEG_QUALITY,92])
        if n in tour:
            _,yaw,pitch,title,labelName=tour[n]
            name='turn_%04d.jpg'%n
            assert cv2.imwrite(str(out/name),view(im,yaw,pitch,768,432,102),[cv2.IMWRITE_JPEG_QUALITY,92])
            manifest.append(dict(file=name,frame=n,at=n,yaw=yaw,pitch=pitch,title=title,label=labelName))
        if not extended and n in (1952,1955,1961):
            title='ice_rear' if n==1961 else f'ice_{n}'
            yaw,pitch=(180,29) if n==1961 else (0,0)
            assert cv2.imwrite(str(out/(title+'.jpg')),view(im,yaw,pitch,768,432,102),[cv2.IMWRITE_JPEG_QUALITY,92])
        if extended and n in [1953,2006,2048]:
            cv2.imwrite(str(out/f'ice_{n}.jpg'),view(im,0,0,624,351),[cv2.IMWRITE_JPEG_QUALITY,91])
            if n==2048:cv2.imwrite(str(out/'ice_rear.jpg'),view(im,180,-4,624,351),[cv2.IMWRITE_JPEG_QUALITY,91])
        if n in angles:
            sample=[]
            for yaw,pitch in cols:
                cut=view(im,yaw,pitch,352,198)
                L=cv2.cvtColor(cut,cv2.COLOR_BGR2GRAY)
                sample.append([yaw,pitch,round(L.mean(),3),round(L.std(),3),round((L<=2).mean(),5),round((L>=253).mean(),5)])
                rows.append(label(cut,n,f'{yaw:+} / {pitch:+}'))
            data.append([n,sample])
            if len(rows)==6*len(cols):save('turns%02d'%((len(data)-1)//6),rows,len(cols));rows=[]
        if n in bridge:
            ice.extend([label(view(im,*v,432,243),n,'%+d / %+d'%v) for v in [(0,0),(180,0)]])
        if idx%8==0:print(idx+1,'/',len(keys),n,flush=True)
    if rows:save('turns%02d'%((len(data)-1)//6),rows,len(cols))
    if ice:
        for j in range(0,len(ice),20):save('ridge%d'%(j//20),ice[j:j+20],4)
    if overall:
        for j in range(0,len(overall),16):save('sequence%d'%(j//16),overall[j:j+16],4)
    if clip_start is None:
        assert len(manifest)==len(tour)
        (out/'tour.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    (out/'directions.json').write_text(json.dumps(dict(file=str(file),frames=keys,views=data),indent=1))
    print('Decoded',len(keys),'presentation times;',len(data)*len(cols),'directions;',len(ice),'ice views;',len(overall),'shot samples')
if __name__=='__main__':
    cv2.setNumThreads(3)
    if '--test' in sys.argv:check(Path('delivery/FirstFlight_IcePass_Sample_4K_360.mp4'),False,1747)
    else:check(PANO)

