"""Standalone opamp overload/recovery and rail-transfer fixtures, using original named vendor macros.
The current source drives the actual feedback R||C and receiving load; an ideal source
sets the noninverting pin to zero (a reduced stage boundary). No proprietary models included."""
from pathlib import Path
import argparse, subprocess
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--opamps',type=Path,required=True);p.add_argument('--ngspice',default='ngspice');a=p.parse_args()
d=a.out.resolve();d.mkdir(exist_ok=True,parents=True)
parts=[('T2','NE5534',30100,33e-12,1/(1/15000+1/94000)),('T3','NE5534',15000,22e-12,1/(1/15000+1/30100)),('T4','NE5534',30100,33e-12,10010),('T5','TL081',33000,22e-12,10000)]
for name,part,rf,cf,rl in parts:
    comp=' CP CM' if part=='NE5534' else ''
    cap='CCOMP CP CM 22p\n' if comp else ''
    for sign in [1,-1]:
      # Overdrive command +/-20V, then return to +/-1V. Transition time 20ns.
      txt=f'''{name} overload and recovery
.include "{a.opamps.resolve()}/{part}.301"
VPLUS P 0 17.88
VMINUS N 0 -17.88
IIN IN 0 PWL(0 {sign/rf} 1m {sign/rf} 1.00002m {sign*20/rf} 2m {sign*20/rf} 2.00002m {sign/rf} 3m {sign/rf})
RF IN OUT {rf}
CF IN OUT {cf}
RL OUT 0 {rl}
XU 0 IN P N OUT{comp} {part}
{cap}.options reltol=1e-5 abstol=1e-12 method=gear
.control
tran 0.05u 3m 0 0.05u
set wr_singlescale
set wr_vecnames
wrdata {d}/{name}_{sign}.dat v(out) v(in) i(vplus) i(vminus)
quit
.endc
.end
'''
      f=d/f'{name}_{sign}.cir';f.write_text(txt)
      result=subprocess.run([a.ngspice,'-b',str(f)],capture_output=True,text=True);(d/f'{name}_{sign}.log').write_text(result.stdout+result.stderr)
    for rail in ['P','N']:
      txt=f'''{name} rail transfer
.include "{a.opamps.resolve()}/{part}.301"
VPLUS P 0 17.88 AC {1 if rail=='P' else 0}
VMINUS N 0 -17.88 AC {1 if rail=='N' else 0}
RF IN OUT {rf}
CF IN OUT {cf}
RL OUT 0 {rl}
XU 0 IN P N OUT{comp} {part}
{cap}.control
ac dec 40 10 100000
set wr_singlescale
set wr_vecnames
wrdata {d}/{name}_rail_{rail}.dat v(out)
quit
.endc
.end
'''
      f=d/f'{name}_rail_{rail}.cir';f.write_text(txt)
      result=subprocess.run([a.ngspice,'-b',str(f)],capture_output=True,text=True);(d/f'{name}_rail_{rail}.log').write_text(result.stdout+result.stderr)
