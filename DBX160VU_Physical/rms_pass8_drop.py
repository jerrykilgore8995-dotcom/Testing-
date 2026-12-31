"""Factory-style 60dB drop from the full reference level to the actual carrier.
Provisional parasitic candidate, all documented components unchanged."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,sys,json
fb=float(sys.argv[1]);r=float(sys.argv[2]);a=.55*np.sqrt(2);s=Spice()
p=Path(f'rms8drop_{fb:g}_{r:g}_scratch.cir')
p.write_text(f'''208 after 60dB drop 
.include dbx208_pass8_stray_candidate.cir
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VCAR CAR 0 DC 1 SIN(0 1 100 0 0 90)
VENV ENV 0 PWL(0 {a} .099999 {a} .1 {a*.001} 1.20 {a*.001})
BSRC SRC 0 V={{v(CAR)*v(ENV)}}
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {r}
R37 0 SYM 1.5meg
D19 OUT 0 D4148
C15 CAP 0 22u
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208 CLOG_STRAY={fb}p
.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6
.end
''')
s.source(p);s.cmd('op');print('OP',[(n,float(s.vec('v('+n+')')[0])) for n in ['in','out','cap']],flush=True)
s.cmd('save v(in) v(out) v(cap) v(x208.comp1) v(x208.log)');s.cmd('tran 25u 1.2 0 25u');t=s.vec('time');assert t[-1]>1.1999
z=np.arange(1.15,1.1999999,25e-6);v=np.interp(z,t,s.vec('v(cap)'));q=np.interp(z,t,s.vec('v(x208.comp1)'));y=np.interp(z,t,s.vec('v(in)'))
def split(a):
 a=a.reshape(5,400);b=.5*(a[:,:200]+a[:,200:]);c=.5*(a[:,:200]-a[:,200:]);b-=b.mean(axis=1)[:,None];return float(np.sqrt(np.mean(b*b))),float(np.sqrt(np.mean(c*c)))
cur=22e-6*np.gradient(v,25e-6);even,odd=split(cur);ce,co=split(q)
o=s.vec('v(out)');low=float(np.mean(o[(t>.07)&(t<.1)]));high=float(np.mean(o[t>1.15]))
print(json.dumps(dict(fb=fb,trim=r,points=len(t),virtual_ground_peak=float(max(abs(y))),cap_odd_even=odd/max(even,1e-18),comp_even_odd=ce/max(co,1e-18),pre_drop_out_V=low,post_drop_out_V=high,detector_law_mV_dB=(high-low)*1000/60,cap_slope=float(np.polyfit(z,v,1)[0]),stop=float(t[-1]))),flush=True)
