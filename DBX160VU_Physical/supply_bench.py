from ngspice_runner import Spice
from pathlib import Path
import numpy as np,os
os.chdir(Path(__file__).parent);s=Spice();p=Path('supply_test.cir')
s.source(p);s.cmd('op');print('OP',*[float(s.vec('v('+x+')')[0]) for x in ['vp24','vn24','vp','vn']],flush=True)
t=s.run(p,'tran 50u .2 .1 50u',['time','v(vp24)','v(vn24)','v(vp)','v(vn)'])
assert t['time'][-1]>.199
for k,v in t.items():
 if k!='time':print(k,'mean',np.mean(v),'pkpk',np.ptp(v),'min',min(v),'max',max(v),flush=True)
