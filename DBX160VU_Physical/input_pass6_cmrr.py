from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('input_pass6_cmrr_scratch.cir')
base=Path('full_160_die_pass5_candidate.cir').read_text()
parts=base[base.index('RSP INP0'):base.index('XC11 A3')]
parts=parts.replace('RSP INP0 P34 100','RSP INP0 P34 .001').replace('RSM INM0 P35 100','RSM INM0 P35 .001')
for mode in ['diff','cm']:
 p.write_text('Input differential and common mode\n.include tl082.lib\nVP VP 0 15\nVN VN 0 -15\n'+('VINP INP0 0 AC .5\nVINM INM0 0 AC -.5\n' if mode=='diff' else 'VINP INP0 0 AC 1\nVINM INM0 0 AC 1\n')+parts+'.end\n')
 s.source(p);s.cmd('ac dec 100 10 100k');f=s.vec('frequency').real;h=s.vec('v(a3)')
 if mode=='diff':hd=h
 else:
  print(json.dumps(dict(test='cmrr',points=[dict(hz=float(f[j]),CMRR_dB=float(20*np.log10(abs(hd[j]/h[j])))) for j in [np.argmin(abs(f-hz)) for hz in [50,1000,10000,20000]]])),flush=True)
