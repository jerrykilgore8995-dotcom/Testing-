"""Actual transistor-level output stage with regulator; current elsewhere fixed."""
from pathlib import Path
from ngspice_runner import Spice
import json,numpy as np
s=Spice();base=Path('output_supply_pass6.cir').read_text().replace('supply_160_pass6.inc','supply_160_pass7.inc');p=Path('output_pass7_new_headroom_scratch.cir')
for load in [600,10000]:
 for amp in ([8.15] if load==600 else [9.9]):
  p.write_text(base.replace('LOAD=600',f'LOAD={load}').replace('SIN(0 .8 1000)',f'SIN(0 {amp} 1000)'))
  try:
   s.source(p);s.cmd('tran 10u .12 .10 10u');t=s.vec('time');assert t[-1]>.1199
   y=s.vec('v(outplus)')-s.vec('v(outminus)');x=t*2*np.pi*1000;w=np.sqrt(np.gradient(t))
   A=np.column_stack([np.ones(len(t))]+[v for k in range(1,11) for v in [np.cos(k*x),np.sin(k*x)]])
   a=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0];h=np.hypot(a[1::2],a[2::2]);r=h[0]/np.sqrt(2)
   print(json.dumps(dict(load=load,driver_peak=amp,out_rms_V=float(r),out_dBu=float(20*np.log10(r/.775)),thd_pct=float(100*np.linalg.norm(h[1:])/h[0]),stop=float(t[-1]),oa6_min_p=float(min(s.vec('v(oa6vp)'))),oa6_max_n=float(max(s.vec('v(oa6vn)'))),mute_max=float(max(s.vec('v(muteg)'))))),flush=True)
  except Exception as e:print(json.dumps(dict(load=load,driver_peak=amp,error=str(e)[:100])),flush=True)
