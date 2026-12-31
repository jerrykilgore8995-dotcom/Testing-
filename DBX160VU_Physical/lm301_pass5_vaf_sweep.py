"""Independent Early-voltage sensitivity. Candidate changes are never applied to board automatically."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('lm301_pass5_scratch.cir'); lib=Path('lm301_pass5_scratch.lib')
base=Path('lm301_die_pass4.lib').read_text()
for nv in [80,160,320]:
 for pv in [25,50,100]:
  lib.write_text(base.replace('VAF=80',f'VAF={nv}').replace('VAF=25',f'VAF={pv}'))
  try:
   p.write_text(f"""LM301 DC check
.include {lib}
VP VP 0 15
VN VN 0 -15
VIN P 0 0
XOA P N Y VP VN C1 C8 LM301_DIE
CF C1 C8 30p
RFB Y N .001
RLOAD Y 0 2000
.options reltol=1e-6 abstol=1e-13
.end
""")
   s.source(p);s.cmd('dc vin -15 15 .1');x=s.vec('v-sweep');y=s.vec('v(y)');n=s.vec('v(n)');assert x[-1]>14.99
   i=np.argmin(abs(x-10));j=np.argmin(abs(x+10));a=(y[i]-y[j])/((x[i]-n[i])-(x[j]-n[j]));valid=bool(np.max(abs(y))<15.5 and np.min(np.diff(y))>-.2)
   ms={}
   for gain in [1,100]:
    p.write_text(f"""LM301 AC and slew
.include {lib}
VP VP 0 15
VN VN 0 -15
VIN P 0 DC 0 AC 1 PULSE(0 {5/gain} 10u 1n 1n 50u 150u)
XOA P N Y VP VN C1 C8 LM301_DIE
CF C1 C8 30p
RFB Y N {max(.001,10000*(gain-1))}
RG N 0 10k
RLOAD Y 0 10k
.options method=gear reltol=2e-5
.end
""")
    s.source(p);s.cmd('op');cur=-float(s.vec('i(vp)')[0]);bias=abs(float(s.vec('i(vin)')[0]))
    s.cmd('ac dec 80 10 20meg');f=s.vec('frequency').real;v=20*np.log10(abs(s.vec('v(y)')));k=np.flatnonzero(v<=v[0]-3)[0];bw=float(np.exp(np.interp(v[0]-3,v[k-1:k+1][::-1],np.log(f[k-1:k+1])[::-1])))
    if gain==1:
     s.cmd('tran 50n 100u 0 50n');t=s.vec('time');yy=s.vec('v(y)');assert t[-1]>.000099 and np.max(yy)>4.9
     sr=[]
     for cond,sign in [((t>10e-6)&(t<60e-6),1),(t>60e-6,-1)]:
      ii=(yy>1)&(yy<4)&cond;assert sum(ii)>4;sr.append(sign*float(np.polyfit(t[ii],yy[ii],1)[0]/1e6))
     ms.update(supply_A=cur,bias_A=bias,bw_Hz=bw,slew_plus=sr[0],slew_minus=sr[1])
    else:ms['gbw_Hz']=bw*gain
   print(json.dumps(dict(NVAF=nv,PVAF=pv,valid=valid,Avol=float(a),swing_plus=float(y[-1]),swing_minus=float(y[0]),**ms)),flush=True)
  except Exception as e:print(json.dumps(dict(NVAF=nv,PVAF=pv,error=str(e)[:160])),flush=True)
