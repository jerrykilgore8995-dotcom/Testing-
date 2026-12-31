from ngspice_runner import Spice
from pathlib import Path
import numpy as np,os,sys
os.chdir(Path(__file__).parent);s=Spice()
p=Path(sys.argv[1] if len(sys.argv)>1 else 'full_160.cir')
v=['v(vp)','v(vn)','v(vpv)','v(a3)','v(rmsout)','v(level)','v(thsum)','v(thfb)','v(compamp)','v(rectout)','v(ratiow)','v(drive)','v(ctrl)','v(iv)','v(oa6vp)','v(oa6vn)','v(bp)','v(bn)','v(hotint)','v(outplus)','v(outminus)','v(muteg)','v(meterfb)']
try:
 q=s.run(p,'op',v);dc={k:float(z[0]) for k,z in q.items()};print(dc,flush=True)
 assert all(np.isfinite(list(dc.values()))) and 14.95<=dc['v(vp)']<=15.05 and -15.2<=dc['v(vn)']<=-14.8 and 6.8<=dc['v(vpv)']<=8.2 and dc['v(oa6vp)']>10 and dc['v(oa6vn)']<-10, 'Invalid circuit bias; not a passing measurement'
 q=s.run(p,'ac dec 40 20 20000',['frequency','v(outplus)','v(outminus)','v(iv)']);f=q['frequency'].real;z=q['v(outplus)']-q['v(outminus)'];i=np.argmin(abs(f-1000));print('AC nearest 30Hz rel dB',20*np.log10(abs(z[np.argmin(abs(f-30))]/z[i])),'maximum deviation 30Hz–20k',max(abs(20*np.log10(abs(z[f>=30]/z[i])))),flush=True);print('AC 1k gain',20*np.log10(abs(z[i])),'20k rel dB',20*np.log10(abs(z[-1]/z[i])),'phase',np.angle(z[-1]/z[i],deg=True),flush=True)
except Exception as e:print(e);print('\n'.join(s.log[-30:]));raise
# Noise figure is for modeled devices only; no opamp excess noise or PSU noise qualification.
s.source(p);s.cmd('noise v(outplus,outminus) vinp dec 40 20 20000')
noise=float(s.vec('onoise_total')[0]);print('differential 20Hz–20kHz modeled noise Vrms',noise,'dBu',20*np.log10(noise/.775),flush=True)
