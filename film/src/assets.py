"""Download only the public landscape lighting and PBR maps used in the renderer."""
import subprocess, json, concurrent.futures, pathlib, sys, time
Path=pathlib.Path
def fetch(url,name):
    if Path(name).exists() and Path(name).stat().st_size>200:return
    for k in range(2):
        r=subprocess.run(['curl','--fail','--location','--silent','--show-error','-A','FirstFlightVR/1.0 (personal rendering)','--max-time','120',url,'-o',name+'.part'],capture_output=True,text=True)
        if r.returncode==0:
            Path(name+'.part').replace(name);return
        time.sleep(.3)
    raise Exception(name[:95]+' '+str(r.stderr)[:85])
def ph(d):
    try:
        file,key,size,ext=d
        detail='work/poly_'+file+'.json'
        fetch('https://api.polyhaven.com/files/'+file,detail)
        desc=json.loads(Path(detail).read_text())[key][size][ext]
        path='assets/'+file+'_'+key+'_'+size+'.'+ext
        fetch(desc['url'],path)
        assert Path(path).stat().st_size==desc['size']
        print('OK',path,flush=True)
    except Exception as e:print('failed',d,str(e),flush=True)
def nasa(d):
    try:
        name,url=d
        fetch(url,'assets/'+name+'.jpg')
        print('ok',name,flush=True)
    except Exception as e:print('failed',str(e),flush=True)
if __name__=='__main__':
    sky=['qwantani_sunrise_puresky','wasteland_clouds_puresky','kloofendal_48d_partly_cloudy_puresky','snow_field_2_puresky','scythian_tombs_puresky','lago_disola','pizzo_pernice']
    rock=['snow_02','rock_face_03','withered_grass','rocky_terrain','rusty_metal_02']
    if len(sys.argv)>1:
        tasks=[(f,'hdri','4k','hdr') for f in sys.argv[1:]];maps=[]
    else:
        tasks=[(f,'hdri','1k','hdr') for f in sky]+[(f,k,'2k','jpg') for k in ['Diffuse','nor_gl'] for f in rock]
        maps=[(n,'https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/bluemarble/images/'+n+'.jpg') for n in ['land_ocean_ice_cloud_2048','cloud_combined_2048']]
        maps+=[('world','https://eoimages.gsfc.nasa.gov/images/imagerecords/74000/74092/world.200407.3x5400x2700.jpg')]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        a=[pool.submit(ph,t) for t in tasks]
        b=[pool.submit(nasa,t) for t in maps]
        for f in a+b:f.result()
