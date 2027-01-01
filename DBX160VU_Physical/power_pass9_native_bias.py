from pathlib import Path
from ngspice_runner import Spice
import numpy as np,re,json
s=Spice()
sup=Path('supply_160_pass7.inc').read_text()
sup=re.sub(r'VSEC1 S1 0 .*','VSEC1 S1 0 DC 0 SIN(0 {SECPEAK} 60)',sup)
sup=re.sub(r'VSEC2 S2 0 .*','VSEC2 S2 0 DC 0 SIN(0 {-SECPEAK} 60)',sup)
Path('supply_pass9_native_cold.inc').write_text(sup)
base=Path('full_160_die_pass8_candidate.cir').read_text().replace('supply_160_pass7.inc','supply_pass9_native_cold.inc')
base=re.sub(r'^\.nodeset.*\n','',base,flags=re.M|re.I)
base=base.replace('THPOS=.5 RATIOPOS=.75','THPOS=.999 RATIOPOS=.001').replace('TRIM=38300','TRIM=38280')
base=base.replace('VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)','VINP INP0 0 0').replace('VINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)','VINM INM0 0 0')
p=Path('native_pass9_bias_scratch.cir');p.write_text(base);s.source(p)
s.cmd('tran 100u 1.6 1.599 100u uic');t=s.vec('time');assert t[-1]>1.5999
assert s.vec('v(muteg)')[-1]<-5 and s.vec('v(vp)')[-1]>14.95
s.cmd('set filetype=ascii');s.cmd('write pass9_cold_bias.raw all')
print(json.dumps(dict(stop=float(t[-1]),points=len(t),vp=float(s.vec('v(vp)')[-1]),vn=float(s.vec('v(vn)')[-1]),muteg=float(s.vec('v(muteg)')[-1]))),flush=True)
