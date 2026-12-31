from pathlib import Path
from ngspice_runner import Spice
import numpy as np,os
r=Path(__file__).resolve().parent;os.chdir(r);s=Spice();p=r/'front_end.cir'
for analysis,vectors in [('op',['v(a3)','v(vcin)','v(vc out)'.replace(' ',''),'v(iv)','v(rmsout)']),('ac dec 40 20 20000',['frequency','v(a3)','v(iv)','v(driver_in)'])]:
 try:
  q=s.run(p,analysis,vectors)
  if analysis=='op':print(analysis,{k:float(v[0]) for k,v in q.items()},flush=True)
  else:
   f=q['frequency'].real;i=np.argmin(abs(f-1000));print('AC',{k:{'gain_1k_dB':20*np.log10(abs(v[i])),'20k_rel_dB':20*np.log10(abs(v[-1]/v[i])),'phase20k_rel_deg':np.angle(v[-1]/v[i],deg=True)} for k,v in q.items() if k!='frequency'},flush=True)
 except Exception as e:print('FAIL',str(e),flush=True);raise
