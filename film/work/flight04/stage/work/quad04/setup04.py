"""Make a 04-specific copy of the local review compositor. Never touch the original outputs."""
from pathlib import Path as P
import re,subprocess as sp,sys,os
wd=P(__file__).resolve().parent;os.chdir(wd)
film=wd.parents[4]
dest=film/'delivery/04_远跃与太空'
assert (dest/'FirstFlight_04_Frames.csv').is_file()
for name,src in [('frames.csv',dest/'FirstFlight_04_Frames.csv'),('view.tsv',wd.parent/'mirror04/head.tsv')]:
 p=wd/name
 if not p.is_symlink():p.symlink_to(os.path.relpath(src,wd))
 assert p.resolve().is_file()
sp.run([sys.executable,'-B','prepare.py'],check=True)
p=P('record.py')
s=p.read_text()
s=s.replace('    result=sp.run(','''    # Restore all fixed ground marks in the re-based ice field.
    for z in ('2527.967','2527.894','2528.032','2529.075'):
        source=source.replace(","+z,","+z+"+dZ")
    s0=source.index("    const settle=gate(2975,3024")
    s1=source.index(" }else if(f>=3225&&f<3239)",s0)
    source=source[:s0]+"""    // Look in from the right. The cape passes behind the planted hand.
    const settle=gate(2975,3023,f),push=gate(2985,3157,f),recoil=gate(3170,3224,f)
    const x=.206-.063*(1-push)
    const focus=sets[0].wpos(x,280.115+.188*(1-settle)+.042*recoil,2529.075+dZ)
    const az=(51.+12.*push+4.*recoil)*radians
    const span=.805-.302*settle-.114*push+.069*recoil
    place(az,.235-.091*push+.08*recoil,0,span,-.014,2*Math.atan(span/2.86)/radians,0,focus)
"""+source[s1:]
    a=source.index('  for(const top of jumps.peaks)panMark')
    b=source.index(' }else if(basin){',a)
    source=source[:a]+"""  jumps.peaks.forEach((top,i)=>{
    const horizontal=[200,360,801][i],h=[54,100,212][i]
    panMark(top,'跨 '+horizontal+' m  ·  高 '+h+' m')
  })
"""+source[b:]
    result=sp.run(''')
p.write_text(s)
p=P('record.cjs')
s=p.read_text().replace('if([0,155,259,545,977,1400,1823,1952,1955,2084,2252,3043,3226,3375,3658,3992,4526,4811].includes(v))','if(keep&&samples||[0,190,259,545,977,1424,1823,1952,1955,2084,2160,2252,3043,3226,3343,3658,3997,4526,4719,4811,4854].includes(v))')
s=s.replace('const keys=[','const keys=[1321,1349,1378,1424,1462,1823,1952,2084,2160,2252,3043,3226,3343,3658,3997,4526,4719,4811,4854,')
p.write_text(s)
mix=(film/'work/quad_flight/mix.py').read_text()
i=mix.index('TARGET=');j=mix.index('def check(',i)
mix=mix[:i]+"""TARGET=dest/'FirstFlight_04_Quad_4K.mp4'
folder=ROOT.parents[4]/'delivery'/'04_远跃与太空'
paths=[str(folder.parent/'FirstFlight_1080p_EN_ZH.mp4'),'white.mp4',str(folder/'FirstFlight_04_PICO_Preview_1080p.mp4'),str(folder/'FirstFlight_04_8K_360.mp4')]
"""+mix[j:]
mix=mix.replace("final=ROOT.parents[1]/'delivery/FirstFlight_Quad_4K.mp4'","final=folder/TARGET.name").replace('        if not final.exists():os.link(dest,final)','        if final.exists():raise FileExistsError(final)')
mix=mix.replace('初次飞行 · 四路同步对照','初次飞行 04 · 四路同步对照')
P('mix.py').write_text(mix)
s=(film/'work/quad_flight/verify.py').read_text().replace('from mix import paths,check,TARGET','from mix import paths,check,TARGET,folder')
s=s.replace('shots=[0,155,508,1400,1823,1952,1955,2107,2660,3225,3430,3658,3992,4526,4811,4880]','shots=[0,155,508,1321,1349,1424,1823,1952,1955,2107,2660,3225,3343,3658,3997,4526,4719,4811,4854,4880]')
s=s.replace('1216,2736','1216,3420').replace("if mae.max()>9:print('review pane',i,'frame',shots[mae.argmax()])","assert mae.max()<10,(i,shots[mae.argmax()])")
s=s.replace('    else:validate()', '''    else:
        validate()
        import os
        if not (folder/TARGET.name).exists():os.link(TARGET,folder/TARGET.name)''')
P('verify.py').write_text(s)
print('04 offline recording',dest)
