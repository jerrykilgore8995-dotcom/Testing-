"""True zero stored charge, mains switched at zero crossing, no solver nodeset."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,sys,re,json,os
variant=sys.argv[1];dur=float(sys.argv[2]);s=Spice()
sup=Path(os.getenv('DBX160_SUPPLY','supply_160_pass6.inc')).read_text()
sup=re.sub(r'VSEC1 S1 0 .*','VSEC1 S1 0 DC 0 SIN(0 {SECPEAK} 60)',sup)
sup=re.sub(r'VSEC2 S2 0 .*','VSEC2 S2 0 DC 0 SIN(0 {-SECPEAK} 60)',sup)
supply='supply_160_pass7_cold_'+variant+'.inc';Path(supply).write_text(sup)
base=Path('output_supply_pass6.cir' if variant=='output' else 'full_160_die_pass6_candidate.cir').read_text().replace('supply_160_pass6.inc',supply)
if os.getenv('DBX160_BROWNOUT'):
 base=base.replace('tl082.lib','tl082_pass7_brownout.lib').replace('period_board_models.lib','period_board_models_pass7_brownout.lib').replace('reltol=1e-5 abstol=1e-13','reltol=1e-3 abstol=1e-10 vntol=1e-5 maxord=1')
base=re.sub(r'^\.nodeset.*\n','',base,flags=re.M|re.I)
base=re.sub(r'^VDRIVER .*','VDRIVER DRIVER_IN 0 0',base,flags=re.M)
base=re.sub(r'^VINP .*','VINP INP0 0 0',base,flags=re.M)
base=re.sub(r'^VINM .*','VINM INM0 0 0',base,flags=re.M)
p=Path('power_pass7_'+variant+'_scratch.cir');p.write_text(base)
s.source(p)
names=['vp','vn','vp24','vn24','oa6vp','oa6vn','muteg','outplus','outminus','ref723','ref723f','oa1drv']
s.cmd('save '+' '.join('v('+n+')' for n in names))
s.cmd(f'tran 50u {dur} 0 50u uic')
t=s.vec('time');q=t>max(0,t[-1]-.02)
print(json.dumps(dict(variant=variant,stop=float(t[-1]),points=len(t),nodes={n:[float(min(s.vec('v('+n+')')[q])),float(max(s.vec('v('+n+')')[q])),float(s.vec('v('+n+')')[-1])] for n in names},messages=s.log[-6:])),flush=True)
np.savez(f'power_pass7_{variant}.npz',t=t,**{n:s.vec('v('+n+')') for n in names})
