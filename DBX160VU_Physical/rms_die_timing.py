from ngspice_runner import Spice
from pathlib import Path
import numpy as np,sys,json
db=float(sys.argv[1]);s=Spice();v0=.55*10**(-30/20)*2**.5;v1=v0*10**(db/20)
p=Path(f'rms_timing_{db:g}.cir')
p.write_text(f'''208 detector envelope response, external factory RC
.include dbx208_die_candidate.cir
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VSINE SINE 0 SIN(0 1 1000)
VENV ENV 0 PWL(0 {v0} .179999 {v0} .18 {v1} .279999 {v1} .28 {v0} .5 {v0})
BSRC SRC 0 V={{v(SINE)*v(ENV)}}
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM 8133.748466
R37 0 SYM 1.5meg
D19 OUT 0 D4148
C15 CAP 0 22u
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options method=gear reltol=1e-5 abstol=1e-13
.end
''')
s.source(p);s.cmd('tran 25u .5 0 25u');t=s.vec('time');assert t[-1]>.499,(t[-1],s.log[-4:])
# Use cycle means; each time is aligned to its cycle midpoint.
x=np.arange(0,.5,1e-4);v=np.interp(x,t,s.vec('v(out)'));tc=x.reshape(-1,10).mean(1);a=v.reshape(-1,10).mean(1)
low=float(np.mean(a[(tc>.15)&(tc<.18)]));high=float(np.mean(a[(tc>.25)&(tc<.28)]))
target=low+.63*(high-low);idx=np.flatnonzero((tc>.18)&(tc<.28)&(a<=target))
# linear dB release slope using central 20..70% of change, away from turnoff/settling.
sel=(tc>.28)&(a>high+.2*(low-high))&(a<high+.7*(low-high))
slope=float(np.polyfit(tc[sel],a[sel],1)[0]/.006) if np.sum(sel)>4 else float('nan')
print(json.dumps(dict(step_dB=db,low=low,high=high,delta_dB=(low-high)/.006,attack_ms=float((tc[idx[0]]-.18)*1000) if len(idx) else None,release_dB_per_s=slope,stop=float(t[-1]))),flush=True)
