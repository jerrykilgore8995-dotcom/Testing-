"""Sensitivity to uncertain CA3083 low-current and package capacitance estimates.
Not a substitute for an original die measurement; no external component changes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,re,json
src=Path('dbx208_die_pass5.cir').read_text();base=Path('rms_pass7_fixture.cir').read_text()
def run(x):
 i,sub,cj,ise,r=x
 name=f'rms7_ca_{i}'
 m=src.replace('SUBCJ=2p',f'SUBCJ={sub}p').replace('CJC=.99171p',f'CJC={cj*.99171}p').replace('CJE=1.02p',f'CJE={cj*1.02}p').replace('ISE=99.086f',f'ISE={99.086*ise}f')
 Path(name+'_sub.cir').write_text(m)
 p=Path(name+'_scratch.cir');p.write_text(base.replace('dbx208_die_pass5.cir',name+'_sub.cir').replace('38300.0',str(r)))
 code=f"""from ngspice_runner import Spice
import numpy as np,json
s=Spice();s.source('{p}');s.cmd('op');op=float(s.vec('v(in)')[0]);s.cmd('save v(in) v(out) v(cap) v(x208.log)');s.cmd('tran 10u .001 0 10u');t=s.vec('time');v=s.vec('v(in)');print(json.dumps(dict(op=op,t=float(t[-1]),points=len(t),inp_rng=[float(v.min()),float(v.max())],cap_end=float(s.vec('v(cap)')[-1]))))"""
 try:
  o=subprocess.run(['python','-c',code],capture_output=True,text=True,timeout=12)
  d=json.loads(o.stdout.splitlines()[-1]);d.update(i=i,sub_p=sub,cj_factor=cj,ise_factor=ise,trim=r)
 except Exception as e:d=dict(i=i,error=str(e),sub_p=sub,cj_factor=cj,ise_factor=ise,trim=r)
 print(json.dumps(d),flush=True)
grid=[(s,c,i,r) for s,c,i in [(0.1,1,1),(20,1,1),(100,1,1),(2,.1,1),(2,10,1),(2,1,.1),(2,1,10),(20,10,.1),(2,1,1)] for r in [8133.748466,38300]]
with ThreadPoolExecutor(max_workers=4) as e:list(e.map(run,[(j,*x) for j,x in enumerate(grid)]))
