from ngspice_runner import Spice
from pathlib import Path
import numpy as np,sys,json
s=Spice();step=float(sys.argv[1]);base=float(sys.argv[2]) if len(sys.argv)>2 else -18
a=.775*10**(base/20)*np.sqrt(2)/2;b=a*10**(step/20)
p=Path(f'full_160_step_{step:g}_scratch.cir')
d=Path('full_160_die_fit_seeded.cir').read_text()
d=d.replace('VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)\nVINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)',f'''VENV ENV 0 PWL(0 {a} .149999 {a} .150 {b} .249999 {b} .250 {a} .6 {a})
VSINE SINE 0 SIN(0 1 1000)
VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)
VINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)'''.replace('VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)','BPIN INP0 0 V={-v(ENV)*v(SINE)}').replace('VINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)','BMIN INM0 0 V={v(ENV)*v(SINE)}'))
p.write_text(d);s.source(p);s.cmd('op')
for n in ['vpv','oa6vp','oa6vn','ctrl']:print(n,s.vec('v('+n+')')[0],flush=True)
s.cmd('tran 20u .6 0 20u')
try:t=s.vec('time');assert t[-1]>.599
except:print(s.log[-20:],flush=True);raise
x=np.arange(0,.6,20e-6);tc=x.reshape(-1,50).mean(1)
r=np.interp(x,t,s.vec('v(rmsout)')).reshape(-1,50).mean(1)
low=float(np.mean(r[(tc>.13)&(tc<.15)]));high=float(np.mean(r[(tc>.23)&(tc<.25)]));ix=np.flatnonzero((tc>.15)&(tc<.25)&(r<=low+.63*(high-low)))
sel=(tc>.25)&(r>high+.2*(low-high))&(r<high+.7*(low-high))
print(json.dumps(dict(step=step,base=base,low=low,high=high,detector_db=(low-high)/.006,attack_ms=(tc[ix[0]]-.15)*1000 if len(ix) else None,release_db_s=float(np.polyfit(tc[sel],r[sel],1)[0]/.006) if sum(sel)>4 else None)),flush=True)
