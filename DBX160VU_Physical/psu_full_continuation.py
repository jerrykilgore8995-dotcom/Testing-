from pathlib import Path
from ngspice_runner import Spice
import numpy as np
s=Spice();p=Path('full_160_die_psu_cont.cir')
base=Path('full_160_die_fit_seeded.cir').read_text()
# Artificial conductances ONLY during operating point homotopy; zero at endpoint.
# No artificial source supplies the board at endpoint. 
base=base.replace('.include board_rails_fixture.inc','''.include supply_160.inc
VSEED SEED 0 1
VSP SP 0 15
VSN SN 0 -15
VSRP SRP 0 24
VSRN SRN 0 -24
BSP VP SP I={v(SEED)*(v(VP)-v(SP))}
BSN VN SN I={v(SEED)*(v(VN)-v(SN))}
BSRP VP24 SRP I={v(SEED)*(v(VP24)-v(SRP))}
BSRN VN24 SRN I={v(SEED)*(v(VN24)-v(SRN))}
''')
p.write_text(base)
s.source(p);s.cmd('dc vseed 1 0 -.002')
for name in ['v-sweep','v(vp)','v(vn)','v(vp24)','v(vn24)','v(vpv)','v(oa6vp)','v(oa6vn)']:
 try:
  v=s.vec(name);print(name,len(v),'first',v[0],'last',v[-1],flush=True)
 except Exception as e:print(e)
print(s.log[-10:],flush=True)
