from pathlib import Path
from ngspice_runner import Spice
import numpy as np,re,json,sys
s=Spice();p=Path('lm723_pass7_noise_scratch.cir')
base="""LM723 Figure 4
.include lm723_pass6_fitted.lib
VCC VP 0 DC 12 AC 1
XREG VP VP 0 REF P N COMP OUT OUT OUT LM723_P6
R1 REF P 2.15k
R2 P 0 4.99k
R3 OUT N 1.502591k
C1 COMP N 100p
CREF P 0 5u
ILOAD OUT 0 .001
.temp 25
.options method=gear reltol=1e-5 abstol=1e-13
.end
"""
base=re.sub(r'^VCC .*','VCC VP 0 DC 12 AC 1',base,flags=re.M)
base=base.replace('R1 REF P 4.3k','R1 REF P 2.15k').replace('R2 P 0 10k','R2 P 0 4.99k').replace('R3 OUT N .001','R3 OUT N 1.502591k')
base=re.sub(r'^ILOAD .*','ILOAD OUT 0 .001',base,flags=re.M)
if len(sys.argv)>1: base=base.replace('lm723_pass6_fitted.lib',sys.argv[1])
for cap in ['1e-15','5u']:
 p.write_text(re.sub(r'^CREF .*','CREF P 0 '+cap,base,flags=re.M));s.source(p);s.cmd('op'); print('DC',cap,float(s.vec('v(out)')[0]),float(s.vec('v(ref)')[0]),-float(s.vec('i(vcc)')[0]))
 s.cmd('ac dec 120 50 10000');f=s.vec('frequency').real;v=s.vec('v(out)'); print('PSRR',cap,[(float(f[i]),float(-20*np.log10(abs(v[i])))) for i in [0,np.argmin(abs(f-120)),np.argmin(abs(f-1000)),len(f)-1]],'worst',float(-20*np.log10(max(abs(v)))))
 s.cmd('noise v(out) vcc dec 100 100 10000 1');s.cmd('display')
 keys=[]
 for line in s.log:
  m=re.search(r'(onoise_total[^\s]*)\s*:',line)
  if m: keys.append(m[1])
 data={k:float(s.vec(k)[0]) for k in keys}
 print(cap, json.dumps(sorted(data.items(),key=lambda k:-k[1])[:35]),flush=True)
 if not data: print('\n'.join(s.log[-70:]))
 s.cmd('setplot noise1');f=s.vec('frequency');o=s.vec('onoise_spectrum');print('spectrum',[(float(f[i]),float(o[i])) for i in [0,50,100,150,200]],flush=True)
