"""Diagnostic only: temporarily vary documented compensation parts to localize oscillation.
No changes to the production candidate. Exact nominal case among tests."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,json
src=Path('dbx208_die_pass5.cir').read_text()
base=Path('rms_pass7_fixture.cir').read_text().replace('.options method=gear maxord=1 reltol=1e-3 abstol=1e-10 vntol=1e-5 gmin=1e-9 trtol=10 itl4=150','.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6')
def trial(item):
 k,c1,c2,c3,c4=item
 name=f'rms8c_{k}';lib=name+'_sub.cir';p=Path(name+'_scratch.cir')
 d=src.replace('C1 COMP1 COMP8 15p',f'C1 COMP1 COMP8 {c1}p').replace('C2 CF IN 10p',f'C2 CF IN {c2}p').replace('C3 IN COMP1 150p',f'C3 IN COMP1 {c3}p').replace('C4 COMP2 COMP28 15p',f'C4 COMP2 COMP28 {c4}p')
 Path(lib).write_text(d);p.write_text(base.replace('dbx208_die_pass5.cir',lib))
 code=f"""from ngspice_runner import Spice
import numpy as np,json
s=Spice();s.source('{p}');s.cmd('op');s.cmd('save v(in) v(cap) v(x208.log) v(x208.log2) v(x208.comp1)');s.cmd('tran 10u .002 0 10u')
t=s.vec('time');v=s.vec('v(in)');print(json.dumps(dict(t=float(t[-1]),points=len(t),input_peak=float(max(abs(v))),cap_change=float(s.vec('v(cap)')[-1]-s.vec('v(cap)')[0]),log_range=float(np.ptp(s.vec('v(x208.log)'))))))"""
 try:
  o=subprocess.run(['python','-c',code],capture_output=True,text=True,timeout=22);d=json.loads(o.stdout.splitlines()[-1])
 except Exception as e:d=dict(error=str(e)[:130])
 print(json.dumps(dict(k=k,c1=c1,c2=c2,c3=c3,c4=c4,**d)),flush=True)
g=[(15,10,150,15),(15,.001,150,15),(15,10,.001,15),(30,10,150,15),(60,10,150,15),(15,10,150,30),(15,10,150,60),(15,10,75,15),(15,10,300,15),(15,5,150,15),(15,20,150,15),(30,10,150,30),(15,.001,150,30),(15,10,150,150),(15,10,150,300)]
with ThreadPoolExecutor(max_workers=5) as e:list(e.map(trial,[(i,*x) for i,x in enumerate(g)]))
