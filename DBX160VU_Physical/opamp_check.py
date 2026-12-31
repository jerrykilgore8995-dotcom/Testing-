from pathlib import Path
import numpy as np,sys
from ngspice_runner import Spice
r=Path(__file__).resolve().parent;s=Spice()
for k,lib in [('TI',r/'dbx208.cir'),('compensation candidate',r/'dbx208_comp_candidate.cir')]:
 p=r/'oa_tmp.cir';p.write_text(f'''LM301 unity follower standalone
.include {lib}
VP VP 0 15
VN VN 0 -15
VIN P 0 DC 0 AC 1 PULSE(0 5 10u 1n 1n 100u 200u)
XOA P Y Y VP VN C1 C8 LM301
CEXT C1 C8 30p
RLOAD Y 0 10k
.end
''')
 try:
  q=s.run(p,'ac dec 100 10 20Meg',['frequency','v(y)']);f=q['frequency'].real;z=q['v(y)'];a=abs(z); i=np.argmin(abs(20*np.log10(a)+3)); print(k,'BW',f[i], 'phase_1MHz',np.angle(z[np.argmin(abs(f-1e6))],deg=True),'peak_db',20*np.log10(a.max()),flush=True)
  q=s.run(p,'tran .02u 40u 0 .02u',['time','v(y)']);t=q['time'];v=q['v(y)'];sel=(v>1)&(v<4)&(t>1e-5)&(t<30e-6); print(k,'slew (V/us)',np.polyfit(t[sel],v[sel],1)[0]/1e6,flush=True)
 except Exception as e:print(k,'ERR',str(e)[:300],flush=True)
