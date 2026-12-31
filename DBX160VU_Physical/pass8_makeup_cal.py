"""Static VCA gain versus physical makeup-pot position, using justified fixed rails.
AC small-signal only. Threshold and ratio at no-compression positions."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,re
s=Spice();p=Path('pass8_makeup_cal_scratch.cir')
base=Path('full_160_die_fit_seeded.cir').read_text().replace('THPOS=.5 RATIOPOS=.75','THPOS=.999 RATIOPOS=.001')
for x in [.001,.2,.5,.8,.9,.95,.999]:
 p.write_text(re.sub(r'MAKEUPPOS=[\d.eE+-]+',f'MAKEUPPOS={x}',base));s.source(p);s.cmd('op')
 try:
  v=float(s.vec('v(vpv)')[0]);a=float(s.vec('v(oa6vp)')[0]);m=float(s.vec('v(muteg)')[0]);ctrl=float(s.vec('v(ctrl)')[0]);assert 7.4<v<7.6 and a>10 and m<-5
  s.cmd('ac lin 1 1000 1000');y=s.vec('v(outplus)')[0]-s.vec('v(outminus)')[0];print(json.dumps(dict(pos=x,gain_dB=float(20*np.log10(abs(y))),control_V=ctrl)),flush=True)
 except Exception as e:print(json.dumps(dict(pos=x,error=str(e)[:200])),flush=True)
