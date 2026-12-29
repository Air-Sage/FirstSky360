from pathlib import Path
s=Path('v06h.metal').read_text()
for a,b in [
 ('float3(.067,.112,.163)','float3(.059,.096,.143)'),
 ('(.055*tone+.056*fleck+.04*pore)-.157*pits-.441*hair;', '(.047*tone+.043*fleck+.034*pore)-.089*pits-.275*hair;'),
 ('ramp(.19,.61,r)', 'ramp(.29,.79,r)'),
 ('ramp(.322,.077,granular)','ramp(.301,.088,granular)'),
 ('.025*back+.049*pits+.061*hair-.018*relief;', '.023*back+.044*pits+.057*hair-.018*relief;'),
 ('float3(.019,.014,.009)*day*skin.fuzz*grazing;', 'float3(.017,.012,.008)*day*skin.fuzz*grazing;'),
 ('+1.99*hair+.28*pits;', '+1.71*hair+.21*pits;'),
 ('            float3 start=x-ng*.00017;', '            float3 start=x-ng*.00017;')
 ]:
 assert s.count(a)==1,a
 s=s.replace(a,b)
Path('v06i.metal').write_text(s)
