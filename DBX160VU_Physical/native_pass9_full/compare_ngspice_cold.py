"""Short matched-start comparator. Initial voltage snapshot approximates
semiconductor charge history; not a cold-start equivalence claim."""
from pathlib import Path
import sys; sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ngspice_runner import Spice
import re,numpy as np,json
deck=Path('native_pass9_full_mains.cir').read_text().replace('supply_160_pass7.inc','supply_pass9_compare.inc')
sup=Path('supply_160_pass7.inc').read_text();sup=re.sub(r'VSEC1 S1 0 .*','VSEC1 S1 0 DC 0 SIN(0 {SECPEAK} 60)',sup);sup=re.sub(r'VSEC2 S2 0 .*','VSEC2 S2 0 DC 0 SIN(0 {-SECPEAK} 60)',sup)
Path('supply_pass9_compare.inc').write_text(sup)
deck=re.sub(r'^\.nodeset.*\n','',deck,flags=re.M)
rate=44100;pk=.01*13.790836925122916/2
deck=deck.replace('SIN(0 -.614 1000)',f'SIN(0 {-pk} 1000 1.6)').replace('SIN(0 .614 1000)',f'SIN(0 {pk} 1000 1.6)')
p=Path('native_pass9_compare_scratch.cir');p.write_text(deck);s=Spice();s.source(p);s.cmd('save v(outplus) v(outminus) v(vp) v(vn) v(muteg)');s.cmd(f'tran 100u {1.6+512/rate} 1.6 100u uic');t=s.vec('time');assert t[-1]>(1.6+511/rate)
tt=np.arange(512)/rate;y=np.interp(tt+1.6,t,s.vec('v(outplus)')-s.vec('v(outminus)'))/13.790836925122916
np.savetxt('native_pass9_spice_wave.csv',np.column_stack([tt,y]),delimiter=',',header='time_s,out_norm',comments='')
print(json.dumps(dict(samples=512,rms=float(np.sqrt(np.mean(y*y))),vp=float(s.vec('v(vp)')[-1]),vn=float(s.vec('v(vn)')[-1]),mute=float(s.vec('v(muteg)')[-1]))),flush=True)
