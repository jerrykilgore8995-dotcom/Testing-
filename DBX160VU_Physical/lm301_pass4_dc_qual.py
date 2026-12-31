"""Independent post-fit DC tests. The fit did not use gain or swing."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,sys
s=Spice();p=Path('lm301_pass4_dc_qual_scratch.cir')
for lib in ['lm301_die_candidate.lib','lm301_die_pass4.lib']:
 for rl in [10000,2000]:
  p.write_text(f'''LM301 DC loaded voltage follower
.include {lib}
VP VP 0 15
VN VN 0 -15
VIN P 0 0
XOA P N Y VP VN C1 C8 LM301_DIE
CF C1 C8 30p
RFB Y N .001
RLOAD Y 0 {rl}
.options reltol=1e-6 abstol=1e-13
.end
''')
  s.source(p);s.cmd('dc vin -15 15 .1')
  x=s.vec('v-sweep');y=s.vec('v(y)');n=s.vec('v(n)');assert x[-1]>14.99 and x[0]<-14.99
  valid=bool(np.max(abs(y))<15.5 and np.min(np.diff(y))>-.2)
  i=np.argmin(abs(x-10));j=np.argmin(abs(x+10))
  a=(y[i]-y[j])/((x[i]-n[i])-(x[j]-n[j]))
  print(json.dumps(dict(lib=lib,load_ohm=rl,swing_plus_V=float(y[-1]),swing_minus_V=float(y[0]),large_signal_gain=float(a),offset_V=float(y[np.argmin(abs(x))]),points=len(x),valid_sweep=valid,min_step_V=float(np.min(np.diff(y))))),flush=True)
