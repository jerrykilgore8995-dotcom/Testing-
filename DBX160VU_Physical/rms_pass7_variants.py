"""Compare original external compensation on alternative period internal LM301 variants."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,sys,re,json
s=Spice()
variant=sys.argv[1]; dur=float(sys.argv[2]) if len(sys.argv)>2 else .002
base=Path('rms_pass7_fixture.cir').read_text()
base=re.sub(r'^R36 VP TRIM .*$',f'R36 VP TRIM {float(sys.argv[3]) if len(sys.argv)>3 else 38300}',base,flags=re.M)
base=base.replace('.options method=gear maxord=1 reltol=1e-3 abstol=1e-10 vntol=1e-5 gmin=1e-9 trtol=10 itl4=150','.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6 gmin=1e-12 trtol=7 itl4=100')
if variant.startswith('lm301_national'):
 base=base.replace('.end','.nodeset v(in)=0 v(out)=.3 v(cap)=-.23 v(x208.log)=-.77 v(x208.log2)=1.54 v(x208.comp1)=-13.6 v(x208.comp2)=-13.6\n.end')
orig=Path('dbx208_die_pass5.cir').read_text()
Path(f'dbx208_v7_{variant}_scratch.cir').write_text(orig.replace('lm301_die_pass5.lib',variant+'.lib'))
p=Path(f'rms7_{variant}_scratch.cir');p.write_text(base.replace('dbx208_die_pass5.cir',f'dbx208_v7_{variant}_scratch.cir'))
s.source(p);s.cmd('op')
nodes=['in','out','cap','x208.log','x208.log2','x208.comp1','x208.comp8']
print('op',json.dumps({n:float(s.vec('v('+n+')')[0]) for n in nodes}),flush=True)
s.cmd('save '+' '.join('v('+n+')' for n in nodes));s.cmd(f'tran 10u {dur} 0 10u')
t=s.vec('time'); print(json.dumps(dict(variant=variant,t=float(t[-1]),points=len(t),step_min=float(min(np.diff(t))),nodes={n:[float(s.vec('v('+n+')').min()),float(s.vec('v('+n+')').max()),float(s.vec('v('+n+')')[-1])] for n in nodes})),flush=True)
