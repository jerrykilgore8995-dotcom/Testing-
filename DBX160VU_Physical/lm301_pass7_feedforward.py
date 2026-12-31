from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('lm301_pass7_ff_scratch.cir')
for model in ['lm301_die_pass5','lm301_die_candidate','lm301_national_pass7_candidate','lm301_national_pass7_candidate_split']:
 for cap in [0,15,30]:
  p.write_text(f'''LM301 inverting unity feedforward bench
.include {model}.lib
VP VP 0 15
VN VN 0 -15
VIN IN 0 DC 0 AC 1 PULSE(0 .5 10u 10n 10n 30u 100u)
R1 IN N 10k
R2 Y N 10k
R3 Y 0 10k
XOA 0 N Y VP VN C1 C8 LM301_DIE
CF C1 C8 {max(cap,1e-6)}p
CFF N C1 150p
.options method=gear reltol=1e-4
.end
''')
  s.source(p);s.cmd('op')
  try:
   y0=float(s.vec('v(y)')[0]);s.cmd('ac dec 80 10 100meg');f=s.vec('frequency').real;v=s.vec('v(y)');g=20*np.log10(abs(v));s.cmd('tran 50n 90u 0 50n');t=s.vec('time');y=s.vec('v(y)');print(json.dumps(dict(model=model,cap=cap,op=y0,gain=float(g[0]),peak_db=float(max(g)),peak_f=float(f[np.argmax(g)]),stop=float(t[-1]),ymin=float(min(y)),ymax=float(max(y)),y_final=float(y[-1]))),flush=True)
  except Exception as e: print(str(e)[:100])
