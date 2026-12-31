"""Independent qualification at approximate datasheet 5V configuration.
Output noise excludes uncharacterized avalanche excess and flicker terms."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('lm723_pass6_independent_scratch.cir')
def bench(v=12,load=.001,temp=25,cap='1e-15',startup=False):
 return f'''LM723 full regulator
.include lm723_pass6_fitted.lib
VCC VP 0 DC {0 if startup else v} AC 1 {'PWL(0 0 .002 0 .01 '+str(v)+' .08 '+str(v)+')' if startup else ''}
XREG VP VP 0 REF P N COMP OUT OUT OUT LM723_P6
R1 REF P 4.3k
R2 P 0 10k
R3 OUT N .001
C1 COMP N 100p
CREF REF 0 {cap}
ILOAD OUT 0 {load}
.temp {temp}
.options method=gear reltol=1e-5 abstol=1e-13
.end
'''
for v,ld,t in [(12,.001,25),(15,.001,25),(40,.001,25),(12,.05,25),(24,.001,0),(24,.001,70)]:
 p.write_text(bench(v,ld,t));s.source(p);s.cmd('op')
 print(json.dumps(dict(test='dc',supply_V=v,load_A=ld,temp_C=t,ref_V=float(s.vec('v(ref)')[0]),out_V=float(s.vec('v(out)')[0]),supply_A=-float(s.vec('i(vcc)')[0]))),flush=True)
for cap in ['1e-15','5u']:
 p.write_text(bench(cap=cap));s.source(p);s.cmd('op');s.cmd('ac dec 100 50 10000')
 f=s.vec('frequency').real;v=s.vec('v(out)')
 print(json.dumps(dict(test='ripple_rejection',cap=cap,at_120_dB=float(-20*np.log10(abs(v[np.argmin(abs(f-120))]))),at_1k_dB=float(-20*np.log10(abs(v[np.argmin(abs(f-1000))]))),worst_dB=float(-20*np.log10(max(abs(v)))))),flush=True)
 s.cmd('noise v(out) vcc dec 100 100 10000')
 try: print(json.dumps(dict(test='noise',cap=cap,out_rms_V=float(s.vec('onoise_total')[0]))),flush=True)
 except Exception as e: print(str(e)[:150],flush=True)
p.write_text(bench(v=24,load=0,cap='5u',startup=True));s.source(p);s.cmd('tran 10u .08 0 10u')
t=s.vec('time');sel=t>.07
print(json.dumps(dict(test='cold_start',stop=float(t[-1]),ref_tail=[float(min(s.vec('v(ref)')[sel])),float(max(s.vec('v(ref)')[sel]))],out_tail=[float(min(s.vec('v(out)')[sel])),float(max(s.vec('v(out)')[sel]))])),flush=True)
