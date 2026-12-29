"""Two matched views, physical-coordinate charts and the original sample clock."""
from view04 import *
from PIL import Image,ImageDraw,ImageFont
import cv2, wave
from functools import lru_cache
from pathlib import Path as P
width,height=1920,1080
c=[(242,190,126),(98,226,210)]
grey=(159,179,192); ivory=(237,244,248);mid=(92,117,131)
pad=[24,968];top=114
names=['03','04']
routes=[np.fromfile('work/'+p+'.bin','<f4').reshape(-1,24)[::2].astype(float) for p in ('base03','path')]
@lru_cache(None)
def ff(s,k='cn'):
    if k in ('cn','lt'):return ImageFont.truetype('/System/Library/Fonts/STHeiti '+('Medium' if k=='cn' else 'Light')+'.ttc',s,index=1)
    if k=='num':return ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf',s)
    return ImageFont.truetype('/System/Library/Fonts/HelveticaNeue.ttc',s,index=10)
def label(d,xy,text,size,color=ivory,face='cn',anchor='lm'):
    d.text(xy,str(text),font=ff(size,face),fill=color,anchor=anchor)
def mark(t):return f'{int(t//60):02d}:{t%60:05.2f}'
def graphData(i,name):
    q=routes[i]
    if name=='jump':
        ids=np.arange(1269,1463)
        z=q[ids,2]-q[1269,2]
        xp=pad[i]+23+z*(874./1361.)
        yp=1006-(q[ids,1]-1.)*0.478
    else:
        ids=np.arange(*cuts[name][:2])
        xp=pad[i]+23+(ids-4656)*(874/224)
        yp=948.-np.degrees(q[ids,5])*1.91
    return ids,np.stack([xp,yp],1)
def trace(arr,pts,rgb,r=3):
    cv2.polylines(arr,[np.rint(pts*16).astype('i')],False,rgb,r,cv2.LINE_AA,shift=4)
@lru_cache(None)
def template(name):
    jump=name=='jump'
    mat=np.zeros((height,width,3),dtype='u1')
    mat[:]=np.linspace((11,21,30),(7,15,23),height,dtype='u1')[:,None]
    bg=Image.fromarray(mat)
    d=ImageDraw.Draw(bg)
    # Keep data and navigation in the matte. The action itself is unlabelled.
    label(d,(28,54),'初次飞行',45)
    d.line((233,34,233,75),fill=(72,94,109),width=2)
    label(d,(260,56),'三次跳跃' if jump else '冲出大气层',39)
    label(d,(514,57) if not jump else (467,57),'01 / 02' if jump else '02 / 02',23,grey,'num')
    label(d,(1447,55),'正前方  ·  水平视场角 98°',25,grey,'lt','rm')
    d.line((1476,39,1476,72),fill=(65,83,99),width=2)
    for i,x in enumerate(pad):
        d.rectangle((x,top-2,x+W-1,top-1),fill=c[i])
        label(d,(x+17,822),'单跳水平距离' if jump else '默认视线俯仰角',28,grey,'lt')
        if jump:
            dist=('75','118','268') if i==0 else ('200','360','801')
            for j,num in enumerate(dist):
                label(d,(x+309+115*j,820),num,38,ivory,'num','rm')
                if j<2:label(d,(x+335+115*j,822),'/',27,mid,'en','mm')
            label(d,(x+559,824),'米',25,grey,'lt')
        ids,pts=graphData(i,name)
        yt=1006 if jump else 948
        if jump:
            d.line((x+23,yt,x+897,yt),fill=(61,83,97),width=2)
            for m,t in [(0,'0'),(450,'450 m'),(900,'900 m'),(1350,'1,350 m')]:
                u=x+23+874*m/1361
                d.line((u,yt+4,u,yt+10),fill=(61,83,97),width=2)
                label(d,(u,yt+31),t,20,grey,'en','mm' if m<1350 else 'rm')
            label(d,(x+18,877),'侧视轨迹',22,grey,'lt')
        else:
            for m in range(x+23,x+894,14):d.line((m,yt,m+7,yt),fill=(68,89,104),width=1)
            label(d,(x+21,873),'抬头',21,grey,'lt')
            label(d,(x+21,1015),'低头',21,grey,'lt')
            label(d,(x+897,1035),'时间  →',23,grey,'lt','rm')
        d.line((x+14,856,x+W-13,856),fill=(35,50,64),width=1)
    mat=np.array(bg)
    for i in range(2):
        ids,pts=graphData(i,name)
        trace(mat,pts,(63,84,98),3)
    return mat
def header(i):
    lay=Image.new('RGBA',(W,135))
    lay.putalpha(Image.fromarray(np.tile(np.clip((1.-np.arange(135)/135.)**1.9*182,0,255).astype('u1')[:,None],(1,W))))
    d=ImageDraw.Draw(lay)
    x=23;d.rounded_rectangle((x,24,x+66,70),radius=7,fill=(*c[i],255))
    label(d,(x+33,46),names[i],32,(10,25,34),'num','mm')
    label(d,(x+85,48),['上一版','优化版'][i],31,(250,252,254),'cn')
    return lay
headers=[header(i) for i in range(2)]
def frame(name,f,bgr):
    image=template(name).copy()
    jump=name=='jump'
    for i,x in enumerate(pad):
        image[top:top+H,x:x+W]=bgr[i][:,:,::-1]
        ids,pts=graphData(i,name)
        at=int(np.clip(f-ids[0],0,len(ids)-1))
        a,b=np.rint(pts[at]).astype(int)
        rgb=c[i]
        if at>0:trace(image,pts[:at+1],rgb,4)
        cv2.circle(image,(a,b),10,(11,21,30),-1,cv2.LINE_AA)
        cv2.circle(image,(a,b),7,rgb,-1,cv2.LINE_AA)
        if jump:
            for p in [1321,1378,1462]:
                z=tuple(np.rint(pts[p-ids[0]]).astype(int))
                if f>=p:cv2.circle(image,z,4,rgb,-1,cv2.LINE_AA)
    out=Image.fromarray(image)
    d=ImageDraw.Draw(out)
    label(d,(1511,54),mark(f/float(FPS)),37,ivory,'num')
    label(d,(1893,55),f'F {f}',32,grey,'num','rm')
    for i,x in enumerate(pad):
        out.paste(headers[i],(x,top),headers[i])
        q=routes[i]
        if jump:
            active=max(0,min(2,np.searchsorted([1321,1378],f,side='right')))
            st=['第一跳','第二跳','第三跳'][active]
            if f<1270:st='准备起跳'
            if f>=1462:st='落地'
            if f>=1470:st='持续升空'
            label(d,(x+897,822),st,30,c[i],'cn','rm')
            dist=max(0,round(q[min(1462,f),2]-q[1269,2]))
            label(d,(x+897,878),f'三跳累计   {dist:,} 米',22,c[i],'lt','rm')
        else:
            val=np.degrees(q[f,5])
            label(d,(x+261,821),f'{val:+.1f}°',38,ivory,'num')
            st='云顶' if f<4690 else '冲出云层' if f<4719 else '地球弧线' if f<4816 else '飞向太空'
            label(d,(x+897,822),st,30,c[i],'cn','rm')
    return np.asarray(out)
def sound():
    with wave.open('work/sound_master.wav','rb') as src:
        assert src.getframerate()==48000 and src.getnchannels()==2
        args=src.getparams();byteSize=args.sampwidth
        tag={2:'<i2',4:'<i4'}[byteSize];portions=[]
        for k,(l,r,o) in cuts.items():
            src.setpos(l*2002)
            snd=np.frombuffer(src.readframes((r-l)*2002),tag).reshape(-1,2).copy()
            n=2400;fade=(1.-np.cos(np.linspace(0,np.pi,n)))*.5
            snd[:n]=snd[:n]*fade[:,None];snd[-n:]=snd[-n:]*fade[::-1,None];portions.append(snd)
    with wave.open(str(root/'excerpt.wav'),'wb') as out:
        out.setparams(args);out.writeframes(np.concatenate(portions).tobytes())
def produce(check=False):
    if not check:
        sound()
        final=outdir/'FirstFlight_03_vs_04.mp4'
        dest=root/'compare.tmp.mp4'
        encoder=sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-y','-f','rawvideo','-pixel_format','rgb24',
          '-framerate','24000/1001','-video_size','1920x1080','-i','pipe:0','-i',str(root/'excerpt.wav'),
          '-filter_threads','4','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd,format=yuv420p',
          '-c:v','libx264','-crf','16','-preset','fast','-threads:v','5','-g','48','-flags','+cgop',
          '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
          '-metadata:s:a:0','language=eng','-metadata','title=初次飞行  ·  三跳与太空同帧对照',
          '-c:a','aac','-b:a','288k','-ar','48000','-video_track_timescale','48000','-movie_timescale','48000',
          '-movflags','+faststart',str(dest)],stdin=sp.PIPE)
    for name,(a,b,o) in cuts.items():
        channels=[cv2.VideoCapture(str(file(k,name))) for k in (['03','03'] if check else names)]
        for f in range(a,b):
            rows=[ch.read()[1] for ch in channels]
            assert all(x is not None and x.shape[:2]==(H,W) for x in rows)
            if check and f not in (1424,4779):continue
            mat=frame(name,f,rows)
            if f in (1281,1345,1424,1454,4718,4779,4854):
                cv2.imwrite(str(root/f'{name}{f}.jpg'),cv2.resize(mat[:,:,::-1],(1136,639),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,97])
            if not check:encoder.stdin.write(mat.tobytes())
        for ch in channels:
            assert not ch.read()[0];ch.release()
        print(name,a,b,flush=True)
    if not check:
        encoder.stdin.close();assert not encoder.wait()
        validate(dest);dest.replace(final)
def validate(movie):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))['streams']
    n=sum(b-a for a,b,_ in cuts.values())
    assert len(info)==2 and int(info[0]['nb_frames'])==n and Fraction(info[0]['avg_frame_rate'])==FPS
    for x in info:assert abs(float(x['duration'])-float(n/FPS))<.0001
    sp.run(['ffmpeg','-v','error','-xerror','-threads','3','-i',str(movie),'-map','0','-f','null','-'],check=True)
    print('Both streams decoded',movie,n,'frames',float(n/FPS),'s')
if __name__=='__main__':produce('--check' in sys.argv)
