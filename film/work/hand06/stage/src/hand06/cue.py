import numpy as np, json,sys
from pathlib import Path as P
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
out=P('work/contact')
out.mkdir(exist_ok=True)
# Around the pinky side, following the movement. Continuous interpolation in perspective.
def camera_path():
    controls=np.array([
        [2982,1.2,11.1,11.5,2080,200,230],
        [2986,1.4,11.0,13.0,2090,219,266],
        [2991,2.1,10.1,15.9,2130,236,308],
        [2997,3.1,9.5,18.9,2210,259,325],
        [3002,5.1,8.8,20.8,2322,278,319],
        [3008,8.2,8.2,21.1,2421,286,302],
        [3013,12.1,7.7,19.8,2467,283,266],
        [3018,15.4,7.1,16.0,2452,287,237],
        [3022,17.7,6.5,11.1,2393,306,219],
        [3026,21.5,5.8,7.6,2344,316,203],
        [3029,26.8,5.4,5.7,2330,317,205],
        [3035,36,4.9,3.8,2332,321,216],
        [3041,37,4.7,4.3,2350,314,217],
        [3048,37.75,4.6,4.6,2396,313,215],
        [3056,38.6,4.65,4.65,2420,313,215],
        [3065,38.4,4.75,4.9,2450,313,216],
        [3078,38.1,4.9,5.,2490,312,220],
    ])
    time=np.arange(2982,3078,.5)
    pars=PchipInterpolator(controls[:,0],controls[:,1:],axis=0)(time)
    pars=gaussian_filter1d(pars,3.,axis=0,mode='nearest')
    if not __import__('os').getenv('INITIAL'):
        # Keep the contact landmark in place as the camera moves round the
        # thumb. A low approach leaves the tip just outside the index.
        offsets=np.array([
            [2982,-4,-3.2,0],[3002,-5.5,-3.8,0],[3011,-5.3,-4.2,.4],
            [3015,-3.9,-3.4,.4],[3019,1.8,-.25,-.65],[3026,9.8,2.1,-3.3],
            [3031,8.,.5,-2.6],[3036,4.5,0.,-1.1],[3043,.25,0.,.1],[3050,0.,0.,0.],[3078,0.,0.,0.]])
        diff=PchipInterpolator(offsets[:,0],offsets[:,1:],axis=0)(time)
        diff=gaussian_filter1d(diff,3.,axis=0,mode='nearest')
        from touch_fit import proj
        anim=np.memmap('../pivot/work/studio/load/motion.f32',np.float32,mode='r',shape=(192,24361,3))
        att=np.fromfile('work/hand/close/skin.bin','<f4').reshape(-1,4)
        track=[]
        for i in range(len(pars)):
            old=pars[i].copy();pars[i,:3]+=diff[i]
            pts=anim[i,:13194][att[:,2]==2]
            before=proj(pts,old);after=proj(pts,pars[i])
            track.append(np.mean((before-after)[before[:,1]>np.percentile(before[:,1],95)],0))
        pars[:,4:]+=gaussian_filter1d(track,4,axis=0)
    return pars
def overlay():
    from touch_fit import a,proj,film,ref_mask,cv2
    fs=[2982,2986,2992,3001,3008,3013,3018,3023,3026,3030,3035,3040,3043,3050,3068,3077]
    outp=[];reference=film()
    path=camera_path()
    for f in fs:
        i=f-2982
        pt=a[i*2,:-2]
        fr=reference[i].copy()
        xy=proj(pt,path[i*2])
        m=np.zeros_like(fr[:,:,0])
        for k,x in enumerate((xy[:13194],xy[13194:])):
            pix=x.astype(np.int32)
            v=pix[(pix[:,0]>=0)&(pix[:,0]<560)&(pix[:,1]>=0)&(pix[:,1]<536)]
            m[v[:,1],v[:,0]]=k+1
        m=cv2.morphologyEx(cv2.dilate(m,np.ones((5,5),np.uint8)),cv2.MORPH_CLOSE,np.ones((11,11),np.uint8))
        c=fr.copy();c[m==1]=[246,180,65];c[m==2]=[68,132,221]
        fr=cv2.addWeighted(c,.45,fr,.55,0)
        fr=cv2.resize(fr,(280,268),interpolation=cv2.INTER_AREA)
        cv2.putText(fr,str(f),(9,23),cv2.FONT_HERSHEY_DUPLEX,.65,(28,130,180),1,cv2.LINE_AA)
        outp.append(fr)
    cv2.imwrite(str(out/'track.jpg'),np.vstack([np.hstack(outp[i:i+4])for i in range(0,len(fs),4)]))
if __name__=='__main__':overlay()
