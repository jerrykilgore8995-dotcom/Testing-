"""National topology: independent unity-feedback DC operating-point screen."""
from pathlib import Path
from ngspice_runner import Spice
import itertools,json
s=Spice();p=Path('lm301_pass8_nat_highr_scratch.cir')
out=[]
for bp,bn,jbias,a21,a17,rc in itertools.product([3,10,30],[120],[30e-6,100e-6],[1,20,80],[.03,.05,.1,.2,.5,1],[10000,20000,47000,100000,330000,1000000]):
 pars=f'BP={bp} BN={bn} BIN={bn} JBIAS={jbias} A21={a21} A17B={a17} RCOMP={rc}'
 p.write_text(f'''National topology test
.include lm301_national_pass7_candidate.lib
VP VP 0 15
VN VN 0 -15
VIN P 0 0
XOA P N Y VP VN C1 C8 LM301_DIE {pars}
RFB Y N .001
RLOAD Y 0 10k
CF C1 C8 30p
.options reltol=1e-4
.end
''')
 s.source(p);s.cmd('op')
 try:
  y=float(s.vec('v(y)')[0]);i=-float(s.vec('i(vp)')[0]);bias=abs(float(s.vec('i(vin)')[0]))
  if abs(y)<.1 and 0<i<.01:
   s.cmd('dc vin -2 2 1');yo=s.vec('v(y)')
   if len(yo)==5 and max(abs(yo-[-2,-1,0,1,2]))<.1:
    d=dict(pars=pars,y=y,i=i,bias=bias);out.append(d);print(json.dumps(d),flush=True)
 except Exception: pass
print('total',len(out),flush=True)
