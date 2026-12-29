from measure05 import read,d,P,cv2,np,json
from scipy.ndimage import gaussian_filter1d
# An estimated heading is used only to orient search lines through the airglow.
# The reported tangent angle comes from the measured coordinates of the boundary.
def fit(im,predict):
    B=cv2.GaussianBlur(im[:,:,0],(11,11),2.3)
    phi=np.radians(predict)
    span=650 if abs(np.sin(phi))<.55 else 336
    s,u=np.meshgrid(np.linspace(-span,span,171),np.arange(-1090,1091,2.))
    x=960+s*np.cos(phi)+u*np.sin(phi);y=540-s*np.sin(phi)+u*np.cos(phi)
    valid=(x>8)&(x<1912)&(y>147)&(y<933)
    vals=cv2.remap(B,x.astype('f'),y.astype('f'),cv2.INTER_LINEAR)
    angles=[]
    for thr in (38,48,57,66,74):
        high=(vals>=thr)&valid
        rise=high[5:] & high[10-5:] & (~high[:-5]) & valid[:-5]
        hits=rise[:-7]&high[12:]
        ip=np.argmax(hits,axis=0)+5
        xi=s[0];yi=u[ip,0]
        q=np.any(hits,axis=0)&(np.abs(yi)<800)
        if np.sum(q)<50:continue
        for _ in range(5):
            if np.sum(q)<50:break
            curve=np.polyfit(xi[q],yi[q],2)
            err=np.abs(np.polyval(curve,xi)-yi)
            q=q&(err<max(2.8,3.4*np.median(err[q])))
        if np.sum(q)<50:continue
        est=predict-np.degrees(np.arctan(curve[1]))
        if abs(est-predict)<18:angles.append([est,np.sum(q),np.median(err[q])])
    if not len(angles):return None
    return list(map(float,np.median(angles,axis=0)))
res=[]
for f,im in read(4719,4852):
    x=fit(im,23.+(f-4719)*.95)
    res.append([f,*x] if x is not None else [f,None,0,0])
a=np.array([[f,x] for f,x,_,_ in res if x is not None and f<4848])
k,b=np.polyfit(a[:,0]-4719,a[:,1],1)
err=np.abs(a[:,1]-(k*(a[:,0]-4719)+b))
print('measured frames',len(a),'orientation at F4719',b,'slope',k,'residual percentiles',np.percentile(err,[50,95,100]))
print([(i,round(x,1)if x else None) for i,x,_,_ in res if not i%10 or i>=4845 or i==4719])
(d/'measured.json').write_text(json.dumps(dict(slope=k,at4719=b,observations=res),indent=1))
