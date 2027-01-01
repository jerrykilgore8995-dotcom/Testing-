"""Full schematic linearized with fixed rails, no claim of dynamic supply equivalence."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,sys,re
s=Spice();mode=int(sys.argv[1]);variant=sys.argv[2]
base=Path('full_160_die_pass8_candidate.cir' if variant=='pass8' else 'full_160_die_fit_seeded.cir').read_text()
base=base.replace('.include supply_160_pass7.inc','.include board_rails_fixture.inc\n.include BC361_pass5.lib').replace('THPOS=.5 RATIOPOS=.75','THPOS=.999 RATIOPOS=.001').replace('MMODE=0',f'MMODE={mode}').replace('TRIM=38300','TRIM=38280')
p=Path(f'full_pass9_ac_{mode}_{variant}_scratch.cir')
for stim in ['audio','zout']:
 d=base
 if stim=='zout':
  d=d.replace('AC -.5','AC 0').replace('AC .5','AC 0').replace('LOAD=600','LOAD=1e9').replace('.end','IINJ OUTMINUS OUTPLUS AC 1\n.end')
 p.write_text(d);s.source(p);s.cmd('op');op={n:float(s.vec('v('+n+')')[0]) for n in ['vp','vn','vpv','oa6vp','oa6vn','muteg','iv','rmsout','meterp','meterdrv','mcoil','level']}
 assert 7.4<op['vpv']<7.6 and op['oa6vp']>10 and op['oa6vn']<-10 and op['muteg']<-5,op
 s.cmd('ac dec 100 20 20000');f=s.vec('frequency').real;v=s.vec('v(outplus)')-s.vec('v(outminus)')
 ii=[int(np.argmin(abs(f-x))) for x in [20,30,100,1000,5000,10000,20000]]
 if stim=='audio':
  ip=s.vec('i(vinp)');im=s.vec('i(vinm)');vin=s.vec('v(p35)')-s.vec('v(p34)');z=abs(vin/((ip-im)/2))
  vals=[dict(hz=float(f[i]),gain_dB=float(20*np.log10(abs(v[i]))),phase_deg=float(np.angle(v[i],deg=True)),zin_ohm=float(z[i])) for i in ii]
  # noise output differential through expression using a noiseless E-source
  p.write_text(d.replace('.end','EOBS OBS 0 OUTPLUS OUTMINUS 1\n.end'));s.source(p);s.cmd('noise v(obs) vinp dec 100 20 20000');n=float(s.vec('onoise_total')[0]);nr=20*np.log10(n/.775);eq=nr-vals[3]['gain_dB']
  print(json.dumps(dict(variant=variant,meter_mode=mode,stim=stim,op=op,points=vals,noise_uV=n*1e6,noise_dBu=nr,EIN_dBu=eq)),flush=True)
 else:
  print(json.dumps(dict(variant=variant,meter_mode=mode,stim=stim,op=op,points=[dict(hz=float(f[i]),zout_ohm=float(abs(v[i]))) for i in ii])),flush=True)
