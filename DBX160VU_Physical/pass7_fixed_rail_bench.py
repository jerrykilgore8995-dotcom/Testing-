"""AC/noise linearization of the complete fixed-rail board.
Reject an invalid operating point; ideal rails explicitly not a PSU noise test.
"""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('pass7_fixed_rail_scratch.cir')
base=Path('full_160_die_fit_seeded.cir').read_text().replace('THPOS=.5 RATIOPOS=.75','THPOS=.999 RATIOPOS=.001')
p.write_text(base);s.source(p);s.cmd('op')
nodes=['vp','vn','vpv','oa6vp','oa6vn','muteg','ctrl','rmsin','rmsc','outplus','outminus']
op={n:float(s.vec('v('+n+')')[0]) for n in nodes};print(json.dumps(dict(op=op)),flush=True)
s.cmd('ac dec 120 10 100000');f=s.vec('frequency').real;y=s.vec('v(outplus)')-s.vec('v(outminus)');i=np.argmin(abs(f-1000));p0=np.angle(y[i],deg=True)
print(json.dumps(dict(frequency=[dict(hz=float(f[j]),gain_dB=float(20*np.log10(abs(y[j]))),relative_dB=float(20*np.log10(abs(y[j]/y[i]))),phase_deg=float(np.angle(y[j],deg=True)),relative_phase_deg=float(np.angle(y[j]/y[i],deg=True))) for j in [np.argmin(abs(f-hz)) for hz in [20,50,100,200,500,1000,2000,5000,10000,20000]]])),flush=True)
s.cmd('noise v(outplus,outminus) vinp dec 120 20 20000 1')
try: print(json.dumps(dict(noise_rms=float(s.vec('onoise_total')[0]),noise_dBu=float(20*np.log10(s.vec('onoise_total')[0]/.775)))),flush=True)
except Exception as e: print(str(e),flush=True)
