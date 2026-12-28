"""Vendor-macro closed-loop output Z and loaded distortion reference.
External vendor model files supplied separately, not redistributed."""
import numpy as np, subprocess, argparse
from scipy.interpolate import CubicSpline
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--models',type=Path,required=True);p.add_argument('--ngspice',required=True);a=p.parse_args()
d=a.out.resolve();d.mkdir(exist_ok=True,parents=True)
stages=[('T2','NE5534',30100,33e-12,1/(1/15000+1/94000)),('T3','NE5534',15000,22e-12,1/(1/15000+1/30100)),('T4','NE5534',30100,33e-12,10010),('T5','TL081',33000,22e-12,10000)]
def run(name,deck):
 f=d/(name+'.cir');f.write_text(deck)
 r=subprocess.run([a.ngspice,'-b',str(f)],capture_output=True,text=True)
 (d/(name+'.log')).write_text(r.stdout+r.stderr)
 if not (d/(name+'.dat')).exists(): raise RuntimeError(name)
 return np.loadtxt(d/(name+'.dat'),skiprows=1)
with (d/'z.csv').open('w') as out, (d/'thd.csv').open('w') as ot:
 out.write('stage,load_ohm,Hz,Zreal_ohm,Zimag_ohm\n')
 ot.write('stage,load_ohm,Hz,command_peak_V,output_peak_V,THD_pct,K2_pct,K3_pct\n')
 for name,part,rf,cf,rl in stages:
  comp=' CP CM' if part=='NE5534' else ''
  cap='CCOMP CP CM 22p\n' if comp else ''
  base=f'''{name} loaded
.include "{a.models.resolve()}/{part}.301"
VPLUS P 0 17.88
VMINUS N 0 -17.88
RF IN OUT {rf}
CF IN OUT {cf}
RL OUT 0 {rl}
XU 0 IN P N OUT{comp} {part}
{cap}.options reltol=1e-7 abstol=1e-13 vntol=1e-9
'''
  ident=name+'_z'
  rez=run(ident,base+f'''ITEST 0 OUT AC 1
.control
ac lin 1001 20 20000
set wr_singlescale
set wr_vecnames
wrdata {d}/{ident}.dat v(out)
quit
.endc
.end
''')
  for f,x,y in rez:out.write(f'{name},{rl},{f},{x},{y}\n')
  for f in [100,1000,5000,10000]:
   for v in [1.736,8.707,13.798]:
    ident=f'{name}_{f}_{v}'
    s=run(ident,base+f'''IIN 0 IN SIN(0 {v/rf} {f})
.control
tran {1/f/2048} {12/f} {8/f} {1/f/2048}
set wr_singlescale
set wr_vecnames
wrdata {d}/{ident}.dat v(out)
quit
.endc
.end
''')
    t=(9+np.arange(2*2048)/2048)/f;y=CubicSpline(s[:,0],s[:,1])(t)
    h=np.array([2*abs(np.mean(y*np.exp(-2j*np.pi*f*k*t))) for k in range(1,11)])
    ot.write(f'{name},{rl},{f},{v},{h[0]},{100*np.linalg.norm(h[1:])/h[0]},{100*h[1]/h[0]},{100*h[2]/h[0]}\n')
