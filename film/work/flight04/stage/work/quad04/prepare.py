from pathlib import Path
import subprocess as sp,os,json
r=Path(__file__).resolve().parent
p=r.parents[1]/'src/spatial'
src=(p/'record.py').read_text()
src=src.replace("(comp/'record.js').read_text()","(comp/'record.js').read_text().replace('plate.width=1120,H=plate.height=772','plate.width=1600,H=plate.height=900').replace('600 17px','600 22px')")
src=src.replace("Path(__file__).resolve().parents[2]","Path(__file__).resolve().parents[2]").replace("comp=Path(__file__).resolve().parent","comp=root/'src/spatial'")
(r/'record.py').write_text(src)
cap=(p/'record.cjs').read_text().replace('1120','1600').replace('772','900').replace('1840*1024**2','480*1024**2').replace("if(keep)fs.writeFileSync","if([0,155,259,545,977,1400,1823,1952,1955,2084,2252,3043,3226,3375,3658,3992,4526,4811].includes(v))fs.writeFileSync")
(r/'record.cjs').write_text(cap)
(r/'plate.cjs').write_text((p/'plate.cjs').read_text())
