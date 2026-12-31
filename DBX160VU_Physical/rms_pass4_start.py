"""Nonlinear detector startup at an energized carrier peak, not an arbitrary RMS voltage."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,sys,json
db=float(sys.argv[1]);r=float(sys.argv[2]);module=sys.argv[3] if len(sys.argv)>3 else 'dbx208_substrate_pass4.cir';freq=float(sys.argv[4]) if len(sys.argv)>4 else 1000.;dur=float(sys.argv[5]) if len(sys.argv)>5 else .04
a=.55*10**(db/20)*np.sqrt(2)
s=Spice();p=Path('rms_pass4_start_scratch.cir')
p.write_text(f'''208 energized carrier test
.include {module}
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VIN SRC 0 DC {a} SIN(0 {a} {freq} 0 0 90)
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {r}
R37 0 SYM 1.5meg
D19 OUT 0 D4148
C15 CAP 0 22u
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options method=gear reltol=3e-4 abstol=1e-11 vntol=1e-5 trtol=7 itl4=100
.end
''')
s.source(p);s.cmd('op')
op={n:float(s.vec('v('+n+')')[0]) for n in ['in','out','cap','x208.log','x208.log2','x208.sub','trim']}
print('OP',json.dumps(op),flush=True)
assert abs(op['in'])<.01 and abs(op['x208.log'])<3 and abs(op['x208.log2'])<5,'invalid operating point'
s.cmd(f'tran {1/freq/100} {dur} 0 {1/freq/100}')
t=s.vec('time');assert t[-1]>=dur*.999,(t[-1],s.log[-10:])
ts=np.arange(dur-4/freq,dur,1/freq/200);v=np.interp(ts,t,s.vec('v(cap)'));out=np.interp(ts,t,s.vec('v(out)'))
H=[float(abs(np.mean(v*np.exp(-2j*np.pi*k*freq*ts)))*2) for k in range(1,5)]
print(json.dumps(dict(db=db,trim=r,hz=freq,stop=float(t[-1]),out_mean=float(out.mean()),cap_mean=float(v.mean()),ripple=float(np.ptp(out)),cap_harmonics=H,odd_even=(H[0]+H[2])/(H[1]+H[3]+1e-15),input_peak=float(np.max(abs(s.vec('v(in)')[t>dur-4/freq]))),sub=float(np.mean(s.vec('v(x208.sub)')[t>dur-4/freq])))),flush=True)
