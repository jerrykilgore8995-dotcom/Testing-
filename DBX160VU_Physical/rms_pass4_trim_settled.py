"""Physical R36 selected-resistor search using a continuous resistance change only in test fixture."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,sys,json
r=float(sys.argv[1]);module=sys.argv[2] if len(sys.argv)>2 else 'dbx208_substrate_pass4.cir'
s=Spice();p=Path(f'rms_pass4_trim_ramp_{r:g}_scratch.cir');a=.55*.001*np.sqrt(2)
p.write_text(f'''208 R36 selection with 100Hz -60dB relative to 1.228Vrms at input connector
.include {module}
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VIN SRC 0 DC {a} SIN(0 {a} 100 0 0 90)
R38 SRC IN 23.2k
R35 VP OUT 909k
VSEL SEL 0 PWL(0 8100 .04 8100 .09 {r} .35 {r})
B36 VP TRIM I={{v(VP,TRIM)/v(SEL)}}
R37 0 SYM 1.5meg
D19 OUT 0 D4148
C15 CAP 0 22u
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options method=gear reltol=5e-4 abstol=1e-11 vntol=1e-5 trtol=7 itl4=100
.end
''')
s.source(p);s.cmd('op')
print('OP',*[float(s.vec('v('+n+')')[0]) for n in ['in','cap','out','trim']],flush=True)
s.cmd('tran 50u .35 0 50u')
t=s.vec('time');assert t[-1]>.349,(t[-1],s.log[-10:])
ts=np.arange(.31,.35,50e-6);v=np.interp(ts,t,s.vec('v(cap)'))
# Remove slow nonperiodic ramp only to measure half-cycle symmetry, and publish drift.
slope,intercept=np.polyfit(ts,v,1);v=v-(slope*ts+intercept)
H=[float(abs(np.mean(v*np.exp(-2j*np.pi*k*100*ts)))*2) for k in range(1,5)]
print(json.dumps(dict(trim=r,cap_harmonics=H,odd_even=(H[0]+H[2])/(H[1]+H[3]+1e-15),out_mean=float(np.mean(s.vec('v(out)')[t>.31])),cap_drift_mV_per_s=float(slope*1000),input_peak=float(np.max(abs(s.vec('v(in)')[t>.31]))),stop=float(t[-1]))),flush=True)
