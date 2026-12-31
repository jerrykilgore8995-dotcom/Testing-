from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();base=Path('lm723_pass6_test.cir').read_text();p=Path('lm723_pass6_scratch.cir')
for v in [12,18,24,30,40]:
 for temp in [0,27,70] if v==24 else [27]:
  deck=base.replace('VCC VP 0 24',f'VCC VP 0 {v}').replace('VC VC 0 24',f'VC VC 0 {v}').replace('.end\n',f'.temp {temp}\n.end\n').replace('R1 REF P 10k','R1 REF P .001').replace('R2 P 0 10k','R2 P 0 1e12').replace('R4 OUT 0 10k','R4 OUT 0 1e12')
  p.write_text(deck);s.source(p);s.cmd('op')
  print(json.dumps(dict(supply_V=v,temp_C=temp,ref_V=float(s.vec('v(ref)')[0]),out_V=float(s.vec('v(out)')[0]),standby_A=-float(s.vec('i(vcc)')[0]+s.vec('i(vc)')[0]))),flush=True)
