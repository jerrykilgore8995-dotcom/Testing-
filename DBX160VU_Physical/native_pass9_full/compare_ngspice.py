"""Short matched-start comparator. Initial voltage snapshot approximates
semiconductor charge history; not a cold-start equivalence claim."""
from pathlib import Path
import sys; sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ngspice_runner import Spice
import re,numpy as np,json
h,v=Path('pass9_native_bias_last.raw').read_text().split('Values:',1)
names=re.findall(r'(?m)^\s*\d+\s+(\S+)\s+\w+\s*$',h.split('Variables:')[-1])
values=list(map(float,v.split()[1:]));assert len(values)==len(names)
initial={n:x for n,x in zip(names,values) if n.startswith('v(') and '#' not in n}
deck=Path('native_pass9_full_mains.cir').read_text().replace('supply_160_pass7.inc','supply_pass9_compare.inc')
sup=Path('supply_160_pass7.inc').read_text();sup=re.sub(r'VSEC1 S1 0 .*','VSEC1 S1 0 DC 0 SIN(0 {SECPEAK} 60)',sup);sup=re.sub(r'VSEC2 S2 0 .*','VSEC2 S2 0 DC 0 SIN(0 {-SECPEAK} 60)',sup)
Path('supply_pass9_compare.inc').write_text(sup)
deck=re.sub(r'^\.nodeset.*\n','',deck,flags=re.M)
rate=44100;pk=.01*13.790836925122916/2
deck=deck.replace('SIN(0 -.614 1000)',f'SIN(0 {-pk} 1000)').replace('SIN(0 .614 1000)',f'SIN(0 {pk} 1000)')
# avoid fixed source nodes; they are constrained by the same source waveforms.
for n in ['v(s1)','v(s2)','v(inp0)','v(inm0)']:initial.pop(n,None)
deck=deck.replace('.end\n','.ic '+' '.join(f'{n}={x:.16g}' for n,x in initial.items())+'\n.end\n')
p=Path('native_pass9_compare_scratch.cir');p.write_text(deck);s=Spice();s.source(p);s.cmd('save v(outplus) v(outminus) v(vp) v(vn) v(muteg)');s.cmd(f'tran 2u {512/rate} 0 2u uic');t=s.vec('time');assert t[-1]>(511/rate)
tt=np.arange(512)/rate;y=np.interp(tt,t,s.vec('v(outplus)')-s.vec('v(outminus)'))/13.790836925122916
np.savetxt('native_pass9_spice_wave.csv',np.column_stack([tt,y]),delimiter=',',header='time_s,out_norm',comments='')
print(json.dumps(dict(samples=512,rms=float(np.sqrt(np.mean(y*y))),vp=float(s.vec('v(vp)')[-1]),vn=float(s.vec('v(vn)')[-1]),mute=float(s.vec('v(muteg)')[-1]))),flush=True)
