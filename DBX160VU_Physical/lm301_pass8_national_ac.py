from pathlib import Path
from ngspice_runner import Spice
import json,numpy as np,math
rows=[json.loads(x) for x in open('lm301_pass8_national_highr.jsonl') if x.startswith('{')]
rows.sort(key=lambda r:((math.log(r['i']/.0018))**2+(math.log(r['bias']/70e-9))**2+(r['y']/.002)**2))
s=Spice();p=Path('lm301_pass8_national_ac_scratch.cir')
for k,r in enumerate(rows[:100]):
 p.write_text(f'''LM301 National schematic AC qualification
.include lm301_national_pass7_candidate.lib
VP VP 0 15
VN VN 0 -15
VIN P 0 DC 0 AC 1 PULSE(0 5 10u 1n 1n 50u 150u)
XOA P N Y VP VN C1 C8 LM301_DIE {r['pars']}
RFB Y N .001
RLOAD Y 0 10k
CF C1 C8 30p
.options method=gear reltol=1e-4
.end
''')
 try:
  s.source(p);s.cmd('ac dec 60 10 20meg');f=s.vec('frequency').real;v=s.vec('v(y)');g=20*np.log10(abs(v))
  ii=np.flatnonzero(g<g[0]-3)
  if len(ii)==0:continue
  bw=float(f[ii[0]]);pk=float(max(g)-g[0])
  if 1e5<bw<5e6 and pk<3:
   s.cmd('tran 100n 100u 0 100n');t=s.vec('time');y=s.vec('v(y)')
   if t[-1]<.000099:continue
   q=(t>10e-6)&(t<60e-6)&(y>1)&(y<4);q2=(t>60e-6)&(y>1)&(y<4)
   if sum(q)<5 or sum(q2)<5:continue
   up=float(np.polyfit(t[q],y[q],1)[0]/1e6);dn=float(-np.polyfit(t[q2],y[q2],1)[0]/1e6)
   d=dict(k=k,bw=bw,peak=pk,slew_pos=up,slew_neg=dn,**r);print(json.dumps(d),flush=True)
 except Exception:continue
