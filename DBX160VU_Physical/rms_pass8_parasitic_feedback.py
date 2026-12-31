"""Sensitivity of capacitances physically present across log-converter interconnect and LM301 pins.
Values are estimates, not a claim of measured vintage parasitics."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,json,itertools
src=Path('dbx208_die_pass5.cir').read_text()
base=Path('rms_pass7_fixture.cir').read_text().replace('.options method=gear maxord=1 reltol=1e-3 abstol=1e-10 vntol=1e-5 gmin=1e-9 trtol=10 itl4=150','.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6')
def run(x):
 i,fb,cp,inp=x; n=f'rms8p_{i}';lib=n+'_sub.cir';p=Path(n+'_scratch.cir')
 d=src.replace('.ends DBX208',f'CPFB IN LOG {max(fb,1e-6)}p\nCPCOMP COMP1 COMP8 {max(cp,1e-6)}p\nCPIN IN GND {max(inp,1e-6)}p\n.ends DBX208')
 Path(lib).write_text(d);p.write_text(base.replace('dbx208_die_pass5.cir',lib))
 code=f"""from ngspice_runner import Spice
import numpy as np,json
s=Spice();s.source('{p}');s.cmd('op');s.cmd('save v(in) v(cap) v(x208.log) v(x208.log2) v(x208.comp1)');s.cmd('tran 10u .012 0 10u')
t=s.vec('time');v=s.vec('v(in)');q=t>.002;print(json.dumps(dict(t=float(t[-1]),points=len(t),input_peak=float(max(abs(v[q]))),cap_end=float(s.vec('v(cap)')[-1]),cap_change=float(s.vec('v(cap)')[-1]-s.vec('v(cap)')[0]),log_range=float(np.ptp(s.vec('v(x208.log)')[q])))))"""
 try:
  o=subprocess.run(['python','-c',code],capture_output=True,text=True,timeout=25);d=json.loads(o.stdout.splitlines()[-1])
 except Exception as e:d=dict(error=str(e)[:100])
 print(json.dumps(dict(i=i,fb_pF=fb,comp_pF=cp,in_pF=inp,**d)),flush=True)
g=[(f,0,0) for f in [.5,1,2,3,5,8,12]]+[(0,c,0) for c in [1,3,5,10,15]]+[(2,3,3),(3,5,5),(5,5,5),(0,0,5),(0,0,20)]
with ThreadPoolExecutor(max_workers=5) as e:list(e.map(run,[(i,*x) for i,x in enumerate(g)]))
