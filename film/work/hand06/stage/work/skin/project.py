import numpy as np,subprocess,sys
def unit(v):return v/np.maximum(1.e-8,np.linalg.norm(v,axis=-1,keepdims=True))
def raster(f):
 p=subprocess.check_output(['work/field',str(f)])
 q=np.frombuffer(p,dtype=np.float32,count=24)
 v=np.frombuffer(p,dtype=np.float32,offset=24*4).reshape(-1,10)
 skin=np.fromfile('assets/wardrobe/skin.bin',dtype='<f4').reshape(-1,4)
 tri=np.fromfile('assets/wardrobe/hands.bin',dtype='<u4',offset=16,count=26384*3).reshape(-1,3)
 z=unit(v[:,:3].mean(0))
 yaw,pitch,roll=q[4:7];sy,sp,sr=np.sin([yaw,pitch,roll]);cy,cp,cr=np.cos([yaw,pitch,roll])
 up=np.array([-sr*cy-cr*sp*sy,cr*cp,sr*sy-cr*sp*cy])
 x=unit(np.cross(up,z));y=unit(np.cross(z,x))
 cam=v[:,:3]@np.array([x,-y,z]).T
 xy=cam[:,:2]*896/.456+np.array([448,224])
 attr=np.concatenate([cam[:,2:],v[:,[6,9,7]],v[:,3:6],skin[:,2:]],1)
 result=np.zeros((448,896,9),dtype='f');result[:,:,0]=100
 for a,b,c in tri:
  u=xy[a];r=xy[b]-u;s=xy[c]-u
  d=r[0]*s[1]-r[1]*s[0]
  if abs(d)<1.e-7:continue
  mn=np.ceil(np.maximum(0,np.minimum(np.minimum(xy[a],xy[b]),xy[c]))).astype(int)
  mx=np.floor(np.minimum((895,447),np.maximum(np.maximum(xy[a],xy[b]),xy[c]))).astype(int)
  if any(mn>mx):continue
  yy,xx=np.mgrid[mn[1]:mx[1]+1,mn[0]:mx[0]+1]
  I=((xx-u[0])*s[1]-(yy-u[1])*s[0])/d;J=((yy-u[1])*r[0]-(xx-u[0])*r[1])/d
  inside=(I>=0)&(J>=0)&(I+J<=1)
  I=I[inside].reshape(-1,1);J=J[inside].reshape(-1,1);xx=xx[inside];yy=yy[inside]
  vals=(1-I-J)*attr[a]+I*attr[b]+J*attr[c]
  ok=vals[:,0]<result[yy,xx,0]
  result[yy[ok],xx[ok]]=vals[ok]
 return result
def report(f):
 r=raster(f)
 np.save('scratch/rest_'+str(f)+'.npy',r[:,::2,:].astype('f2'))
 print('Frame',f)
 x,y,z=r[:,:,1],r[:,:,2],r[:,:,3]
 for cx,k in zip([-34.,-10.55,12.2,33.32],[82.7,86.2,82.2,73.8]):
  for zref,h in ((k,8),(k-26,18)):
   a=(abs(x-cx)<6)&(abs(z-zref)<h)&(y>1)
   i,j=np.where(a)
   if not i.size:print(cx,round(zref),'off');continue
   print(cx,round(zref),i.size,'bbox',j.min(),j.max(),i.min(),i.max(),'y',np.percentile(y[a],[5,95]).round(1),'normal',r[a][:,4:7].mean(0).round(1))
 ok=(r[:,:,0]<5)
 print('ranges',np.percentile(r[ok][:,1:4],[1,30,65,99],axis=0).round(1))
if __name__=='__main__':
 for f in sys.argv[1:]:report(int(f))
