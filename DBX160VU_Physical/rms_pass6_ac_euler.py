"""Factory-style low-level 100Hz trim with physical 22u capacitor.
Use two relaxation settings and report drift separately; no artificial cap fixation."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,sys
r=float(sys.argv[1]);mode=sys.argv[2] if len(sys.argv)>2 else 'gear'
s=Spice();a=.55*.001*np.sqrt(2);p=Path(f'rms6_ac_{r:g}_{mode}_scratch.cir')
p.write_text(f'''208 factory low-level balance diagnostic
.include dbx208_die_pass5.cir
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VIN SRC 0 DC {a} SIN(0 {a} 100 0 0 90)
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {r}
R37 0 SYM 1.5meg
D19 OUT 0 D4148
C15 CAP 0 22u
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options method=gear maxord=1 reltol=1e-3 abstol=1e-10 vntol=1e-5 gmin=1e-9 trtol=10 itl4=150
.end
''')
s.source(p);s.cmd('op');print('OP',[(n,float(s.vec('v('+n+')')[0])) for n in ['in','out','cap','x208.log']],flush=True)
s.cmd('tran 20u .04 0 20u');t=s.vec('time');assert t[-1]>.039
ts=np.arange(0,.04,50e-6);v=np.interp(ts,t,s.vec('v(cap)'));out=np.interp(ts,t,s.vec('v(out)'))
slope,offset=np.polyfit(ts,v,1);vv=v-(slope*ts+offset)
h=[float(abs(np.mean(vv*np.exp(-2j*np.pi*k*100*ts)))*2) for k in range(1,5)]
print(json.dumps(dict(trim=r,method=mode,stop=float(t[-1]),odd_even=(h[0]+h[2])/(h[1]+h[3]+1e-30),cap_harmonics_V=h,cap_drift_mV_s=slope*1000,out_mean=float(out.mean()),vin_peak=float(max(abs(s.vec('v(in)')))))),flush=True)
