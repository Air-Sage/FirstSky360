"""On-device geometry fitting. The only pictures used are from the supplied local feature."""
from pathlib import Path
import os,sys,io,zipfile,struct,importlib.util,types
root=Path(__file__).resolve().parents[2]
os.chdir(root); cache=root/'work/hero'
sys.path.insert(0,str(cache/'py'));sys.path.insert(0,str(root/'src'))
from shotcheck import movie
import numpy as np,cv2
def getTask():
    if importlib.util.find_spec('matplotlib') is None:
        # MediaPipe's separate plotting utility is never used headlessly.
        sys.modules['matplotlib']=types.ModuleType('matplotlib')
        sys.modules['matplotlib.pyplot']=types.ModuleType('matplotlib.pyplot')
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    options=vision.FaceLandmarkerOptions(
         base_options=python.BaseOptions(model_asset_path=str(cache/'face_landmarker.task')),
         running_mode=vision.RunningMode.IMAGE,num_faces=1,min_face_detection_confidence=.42,
         min_face_presence_confidence=.49,output_facial_transformation_matrixes=True)
    return mp,vision.FaceLandmarker.create_from_options(options)
def fields(s):
    s=io.BytesIO(s)
    def integer():
        a=0;i=0
        while True:
            b=s.read(1)[0];a+= (b&127)<<i;i+=7
            if b<128:return a
    while s.tell()<len(s.getbuffer()):
        key=integer();field=key//8
        yield field, {0:integer,2:lambda:s.read(integer()),5:lambda:struct.unpack('<f',s.read(4))[0]}[key%8]()
def template():
    with zipfile.ZipFile(cache/'face_landmarker.task') as b:
        header=next(fields(b.read('geometry_pipeline_metadata_landmarks.binarypb')))[1]
        data=list(fields(header))
    v=np.array([n for i,n in data if i==3]).reshape(-1,5)
    tri=np.array([n for i,n in data if i==4],np.int32).reshape(-1,3)
    print(v.shape,tri.shape, v[:,:3].min(0),v[:,:3].max(0))
    return v,tri
def grab(ids):
    mp,det=getTask()
    for frame,img in movie(ids,True):
        im=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
        x=0;w=1920
        crop=np.ascontiguousarray(im[:,480:1440])
        captured=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=crop))
        if captured.face_landmarks:
            arr=captured.facial_transformation_matrixes[0]
            xyz=np.array([(p.x*960+480,p.y*804,p.z*960) for p in captured.face_landmarks[0]][:468])
            np.savez(cache/f'fit{frame}.npz',lm=xyz,pose=arr)
            print(frame,np.round(xyz[:,:2].min(0)).astype(int),np.round(xyz[:,:2].max(0)).astype(int), 'yaw pitch',np.round(np.degrees(np.arcsin(np.clip(arr[:2,2],-1,1))),1))
        cv2.imwrite(str(cache/f'frame{frame}.jpg'),img,[cv2.IMWRITE_JPEG_QUALITY,98])
    det.close()
if __name__=='__main__':
    template()
    grab(list(map(int,sys.argv[1:])))
