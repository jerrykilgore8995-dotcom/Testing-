"""Independent fixed-stimulus equilibrium check: dual vendor TL081 + original
1.5 extension resistor branches, D2..D7, linked 27k attack, LF351 input/meter,
1.2M release and 3.3M shunt. Input C18 probes come from the integrated engine;
their measured DC and 1kHz fundamental are held fixed while ngspice solves
the CV at which cycle-mean current through a test voltage source is zero.
Not a new full transistor-level closed-loop compressor measurement.
"""
import argparse,csv,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from scipy.optimize import brentq
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--models',required=True,type=Path);p.add_argument('--ngspice',required=True);p.add_argument('--out',required=True,type=Path);p.add_argument('--curves',nargs='+',required=True,type=Path);a=p.parse_args()
d=a.out.resolve();d.mkdir(parents=True,exist_ok=True);model=a.models.resolve()
base=(Path(__file__).resolve().parents[1]/'netlists/reference/e26.cir').read_text()
rect=base.split('* T6 precision rectifier and T7 summing amp; diode orientations verified.')[1].split('.ends E26PATH')[0].replace('GND','0')
common=f'''Independent ratio15 linked detector equilibrium
.include "{model}/TL081.301"
.include "{model}/LF351.lib"
V18 P18 0 17.88
VN18 N18 0 -17.88
V12 P12 0 12
VN12 N12 0 -12
.model DSW D(is=2.52n n=1.752 rs=.568 cjo=4p tt=4n)
.model DZ1V5 D(is=1n n=1.5 bv=1.5 ibv=1m)
.subckt RECT RECTIN LINK P18 N18 P12 N12 params:RATIO=3
{rect}
.ends RECT
XLEFT L LINK P18 N18 P12 N12 RECT
XRIGHT R LINK P18 N18 P12 N12 RECT
RA LINK TCV 27k
R13 TCV 0 3.3meg
RREL TCV 0 1.2meg
RLK TCV 0 10gig
XBUF TCV TN1 P18 N18 BUF LF351
R14 BUF TN1 470k
R15 BUF METER 2k
RM METER 0 1k
D13 METER 0 DZ1V5
.options reltol=1e-5 abstol=1e-12 vntol=1e-7 method=gear
'''
rows=[]
for f in a.curves:
 for r in csv.DictReader(f.open()):
  r={k:float(v) for k,v in r.items()}
  if r['input_dBFS'] in [-120,-54,-40,-30,-20,-10,0]:rows.append(r)
def one(r):
 th=r['threshold_dBFS'];level=r['input_dBFS'];stem=f'{th:g}_{level:g}';cv=r['mean_TIME_magnitude_V'];j=0
 src=''
 for ch in 'LR':
  src+=f'V{ch} {ch} 0 SIN({r["C18_"+ch+"_DC_V"]:.12g} {r["C18_"+ch+"_peak_V"]:.12g} 1000 0 0 {r["C18_"+ch+"_phase_deg"]+90:.12g})\n'
 def current(c):
  nonlocal j
  j+=1;f=d/f'{stem}_{j}.cir';dat=d/f'{stem}_{j}.dat'
  f.write_text(common+src+f'''VTCV TCV 0 {-c:.12g}
.control
tran 1u 6m 2m 1u
set wr_singlescale
set wr_vecnames
wrdata {dat} i(VTCV)
quit
.endc
.end
''')
  proc=subprocess.run([a.ngspice,'-b',str(f)],capture_output=True,text=True);(d/f'{stem}_{j}.log').write_text(proc.stdout+proc.stderr)
  if not dat.exists():raise RuntimeError(f'SPICE nonconverged {stem}:{c}')
  x=np.loadtxt(dat,skiprows=1);t=np.linspace(.003,.006,12001);i=np.interp(t,x[:,0],x[:,1]);return float(np.trapezoid(i,t)/.003)
 i=current(cv)
 # Choose broad bracket around runtime operating point, without
 # changing the actual physical resistor/capacitor values.
 w=max(.025,abs(cv)*.08);lo=cv-w;hi=cv+w
 for _ in range(3):
  if current(lo)*current(hi)<=0:break
  w*=2;lo=cv-w;hi=cv+w
 try:root=brentq(current,lo,hi,xtol=2e-6)
 except ValueError:root=float('nan')
 return [th,level,r['GR_dB'],cv,i*1e6,root,(root-cv)*800/(800+909+400)*20]
with ThreadPoolExecutor(max_workers=6) as ex:
 result=list(ex.map(one,rows))
with (d/'ratio15_spice_equilibrium.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['threshold_dBFS','input_dBFS','runtime_GR_dB','runtime_TIME_magnitude_V','net_SPICE_imbalance_uA','SPICE_frozen_stimulus_TIME_magnitude_V','equivalent_GR_difference_dB']);w.writerows(result)
print(*result,sep='\n')
