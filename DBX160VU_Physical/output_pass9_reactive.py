"""Independent OA6/physical PSU fixture, constant remaining board loads.
AC response/output impedance and 1-kHz sine with reactive loads; no full board claims."""
from pathlib import Path
from ngspice_runner import Spice
import sys,json,numpy as np
s=Spice();load=float(sys.argv[1]);cap=float(sys.argv[2]);mode=sys.argv[3]
base=Path('output_supply_pass6.cir').read_text().replace('supply_160_pass6.inc','supply_160_pass7.inc').replace('LOAD=600',f'LOAD={load:g}').replace('.include output_160_pass6.inc',f'.include output_160_pass6.inc\nCL OUTPLUS OUTMINUS {max(cap,1e-18):g}')
p=Path(f'output_pass9_{load:g}_{cap:g}_{mode}_scratch.cir')
if mode=='ac':
 for stim in ['driver','zout']:
  d=base.replace('VDRIVER DRIVER_IN 0 DC 0 SIN(0 .8 1000)','VDRIVER DRIVER_IN 0 DC 0 AC '+('1' if stim=='driver' else '0'))
  if stim=='zout': d=d.replace('.end','IINJ OUTMINUS OUTPLUS AC 1\n.end')
  # use almost open circuit for source impedance, remove fixture load for this measurement
  if stim=='zout':d=d.replace(f'LOAD={load:g}','LOAD=1e9')
  p.write_text(d);s.source(p);s.cmd('op');op={n:float(s.vec('v('+n+')')[0]) for n in ['vp','vn','oa6vp','oa6vn','muteg']}
  assert op['oa6vp']>10 and op['oa6vn']<-10 and op['muteg']<-5,op
  s.cmd('ac dec 80 10 1e7');f=s.vec('frequency').real;v=s.vec('v(outplus)')-s.vec('v(outminus)')
  i=np.argmin(abs(f-1e3));j=np.argmin(abs(f-2e4));k=np.argmin(abs(f-1e5))
  print(json.dumps(dict(load=load,cap_F=cap,mode=stim,gain_1k_dB=20*np.log10(abs(v[i])),magnitude_1k=float(abs(v[i])),magnitude_20k=float(abs(v[j])),magnitude_100k=float(abs(v[k])),peak_gain_relative_dB=float(20*np.log10(max(abs(v))/abs(v[i]))),phase_20k_deg=float(np.angle(v[j],deg=True)),maximum_frequency_Hz=float(f[np.argmax(abs(v))]),op=op)),flush=True)
else:
 d=base.replace('SIN(0 .8 1000)','SIN(0 2 1000)')
 if mode=='recovery':
  d=d.replace('VDRIVER DRIVER_IN 0 DC 0 SIN(0 2 1000)','VDRV TONE 0 SIN(0 1 1000)\nVENV E 0 PWL(0 2 .04 2 .040001 13 .06 13 .060001 2 .12 2)\nBD DRIVER_IN 0 V={v(TONE)*v(E)}')
 p.write_text(d);s.source(p);s.cmd('tran 5u .12 .02 5u');t=s.vec('time');assert t[-1]>.1199
 y=s.vec('v(outplus)')-s.vec('v(outminus)')
 def harmonic(start,end):
  q=(t>=start)&(t<end);x=2*np.pi*1000*t[q];w=np.sqrt(np.gradient(t[q]));A=np.column_stack([np.ones(len(x))]+[v for k in range(1,21) for v in [np.cos(k*x),np.sin(k*x)]])
  b=np.linalg.lstsq(A*w[:,None],y[q]*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2]);return dict(rms_V=float(h[0]/np.sqrt(2)),THD_pct=float(100*np.linalg.norm(h[1:])/h[0]),DC=float(b[0]))
 print(json.dumps(dict(load=load,cap_F=cap,mode=mode,stop=float(t[-1]),before=harmonic(.025,.035),during=harmonic(.045,.055),after=harmonic(.105,.115),early_recovery=[harmonic(.061+i*.002,.063+i*.002) for i in range(5)] if mode=='recovery' else None)),flush=True)
