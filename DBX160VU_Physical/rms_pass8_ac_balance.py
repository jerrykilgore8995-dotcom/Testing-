"""100 Hz low-level crossover with exact external parts and uncertain
interconnect capacitance. No candidate is production qualified."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,subprocess,json,re
src=Path('dbx208_die_pass5.cir').read_text()
base=Path('rms_pass7_fixture.cir').read_text().replace('.options method=gear maxord=1 reltol=1e-3 abstol=1e-10 vntol=1e-5 gmin=1e-9 trtol=10 itl4=150','.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6')
def run(x):
 i,fb,r=x;n=f'rms8bal_{i}';lib=n+'_sub.cir';p=Path(n+'_scratch.cir')
 d=src.replace('.ends DBX208',f'CPFB IN LOG {max(fb,1e-6)}p\n.ends DBX208')
 Path(lib).write_text(d);p.write_text(base.replace('dbx208_die_pass5.cir',lib).replace('38300.0',str(r)))
 code=f"""from ngspice_runner import Spice
import numpy as np,json
s=Spice();s.source('{p}');s.cmd('op');s.cmd('save v(in) v(cap) v(out) v(x208.log) v(x208.comp1)');s.cmd('tran 10u .12 .08 10u');t=s.vec('time');assert t[-1]>.11999
z=np.arange(.09,.1199999,10e-6);v=np.interp(z,t,s.vec('v(cap)'));q=np.interp(z,t,s.vec('v(x208.comp1)'));y=np.interp(z,t,s.vec('v(in)'))
def split(a):
 a=a.reshape(3,1000);b=.5*(a[:,:500]+a[:,500:]);c=.5*(a[:,:500]-a[:,500:]);b-=b.mean(axis=1)[:,None];return float(np.sqrt(np.mean(b*b))),float(np.sqrt(np.mean(c*c)))
# charge-current from derivative; no synthetic carrier injection.
cur=22e-6*np.gradient(v,10e-6);even,odd=split(cur);ce,co=split(q)
print(json.dumps(dict(points=len(t),virtual_ground_peak=float(max(abs(y))),cap_end=float(v[-1]),cap_mean=float(np.mean(v)),cap_slope=float(np.polyfit(z,v,1)[0]),cap_current_even_uA=even*1e6,cap_current_odd_uA=odd*1e6,cap_odd_even=odd/max(even,1e-18),comp_even_V=ce,comp_odd_V=co,comp_even_odd=ce/max(co,1e-18))))"""
 try:
  o=subprocess.run(['python','-c',code],capture_output=True,text=True,timeout=28);d=json.loads(o.stdout.splitlines()[-1])
 except Exception as e:d=dict(error=str(e)[:120])
 print(json.dumps(dict(i=i,fb_pF=fb,r_ohm=r,**d)),flush=True)
g=[(0,8133.748466),(0,12000)]+[(fb,r) for fb in [6,8,12] for r in [34000,36000,38000,38300,40000,42000]]
with ThreadPoolExecutor(max_workers=5) as e:list(e.map(run,[(i,*x) for i,x in enumerate(g)]))
