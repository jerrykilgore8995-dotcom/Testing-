"""Realistic tolerances of small compensation capacitors, plus interconnect sensitivity.
Do not change schematic nominal values; these are candidate specimen parameters only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,json
src=Path('dbx208_die_pass5.cir').read_text()
base=Path('rms_pass7_fixture.cir').read_text().replace('.options method=gear maxord=1 reltol=1e-3 abstol=1e-10 vntol=1e-5 gmin=1e-9 trtol=10 itl4=150','.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6')
def trial(x):
 i,c1,c2,c3,fb=x;n=f'rms8t_{i}';lib=n+'_sub.cir';p=Path(n+'_scratch.cir')
 d=src.replace('C1 COMP1 COMP8 15p',f'C1 COMP1 COMP8 {c1}p').replace('C2 CF IN 10p',f'C2 CF IN {c2}p').replace('C3 IN COMP1 150p',f'C3 IN COMP1 {c3}p').replace('.ends DBX208',f'CPFB IN LOG {max(fb,1e-6)}p\n.ends DBX208')
 Path(lib).write_text(d);p.write_text(base.replace('dbx208_die_pass5.cir',lib))
 code=f"""from ngspice_runner import Spice
import numpy as np,json
s=Spice();s.source('{p}');s.cmd('op');s.cmd('save v(in) v(cap) v(x208.log) v(x208.log2)');s.cmd('tran 10u .022 0 10u');t=s.vec('time');v=s.vec('v(in)');q=t>.012
print(json.dumps(dict(t=float(t[-1]),points=len(t),input_peak=float(max(abs(v[q]))),cap_end=float(s.vec('v(cap)')[-1]),cap_change=float(s.vec('v(cap)')[-1]-s.vec('v(cap)')[0]))))"""
 try:
  o=subprocess.run(['python','-c',code],capture_output=True,text=True,timeout=24);d=json.loads(o.stdout.splitlines()[-1])
 except Exception as e:d=dict(error=str(e)[:100])
 print(json.dumps(dict(i=i,c1=c1,c2=c2,c3=c3,fb=fb,**d)),flush=True)
g=[(16.5,9,150,0),(16.5,9,150,1),(16.5,9,150,2),(16.5,9,150,3),(16.5,9,150,4),(16.5,9,135,3),(16.5,9,165,3),(15,9,150,4),(16.5,10,150,4),(15,10,150,6),(15,10,150,8),(15,10,150,12),(15,8,150,2)]
with ThreadPoolExecutor(max_workers=5) as e:list(e.map(trial,[(i,*x) for i,x in enumerate(g)]))
