from ngspice_runner import Spice
from pathlib import Path
import numpy as np,sys,json
r=float(sys.argv[1]);db=float(sys.argv[2]) if len(sys.argv)>2 else -60
s=Spice();a=.55*10**(db/20)*2**.5
p=Path(f'rms_pass3_trim_{r:g}_{db:g}.cir')
p.write_text(f'''RMS detector 208 actual DC trim candidate
.include dbx208_die_pass3.cir
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VINPUT SRC 0 DC {a} SIN(0 {a} 100 0 0 90)
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {r}
R37 0 SYM 1.5meg
D19 OUT 0 D4148
C15 CAP 0 22u
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options method=gear reltol=3e-4 abstol=1e-11
.end
''')
s.source(p);s.cmd('tran 50u .15 .1 50u')
t=s.vec('time'); assert t[-1]>.149,(t[-1],s.log[-3:])
ts=np.arange(.12,.15,50e-6);v=np.interp(ts,t,s.vec('v(cap)'));out=np.interp(ts,t,s.vec('v(out)'));H=[]
for k in [1,2,3,4]:
 H.append(float(abs(np.mean(v*np.exp(-2j*np.pi*k*100*ts)))*2))
print(json.dumps(dict(R36=r,db=db,mean=float(out.mean()),ripple=float(np.ptp(out)),cap_harmonics=H,cap_odd_even=(H[0]+H[2])/(H[1]+H[3]+1e-15),input_pk=float(max(abs(s.vec('v(in)')))))),flush=True)
