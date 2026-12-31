from ngspice_runner import Spice
from pathlib import Path
import numpy as np,json,sys
s=Spice()
lib=sys.argv[1] if len(sys.argv)>1 else 'lm301_die_pass3.lib'
for gain in [1,10,100]:
 p=Path('lm301_extended_scratch.cir')
 p.write_text(f'''LM301 compensation bench
.include {lib}
VP VP 0 15
VN VN 0 -15
VIN P 0 DC 0 AC 1 PULSE(0 {5/gain} 10u 1n 1n 50u 150u)
XOA P N Y VP VN C1 C8 LM301_DIE
CF C1 C8 30p
RFB Y N {max(.001,10000*(gain-1))}
RG N 0 10k
RLOAD Y 0 10k
.options method=gear reltol=1e-5
.end
''')
 s.source(p);s.cmd('op');q={x:float(s.vec(x)[0]) for x in ['v(y)','i(vin)','i(vp)','i(vn)']}
 s.cmd('ac dec 120 10 20meg');f=s.vec('frequency').real;v=20*np.log10(abs(s.vec('v(y)')));i=np.flatnonzero(v<=v[0]-3)[0];bw=float(np.exp(np.interp(v[0]-3,v[i-1:i+1][::-1],np.log(f[i-1:i+1])[::-1])))
 q.update(gain=gain,dc_gain_db=float(v[0]),bw_hz=bw,gain_bw_hz=bw*gain)
 if gain==1:
  s.cmd('tran 50n 100u 0 50n');t=s.vec('time');y=s.vec('v(y)');assert t[-1]>.000099
  for label,cond in [('positive',(t>10e-6)&(t<60e-6)),('negative',t>60e-6)]:
   i=(y>1)&(y<4)&cond;q[label+'_slew_V_us']=float(np.polyfit(t[i],y[i],1)[0]/1e6)
 print(json.dumps(q),flush=True)
