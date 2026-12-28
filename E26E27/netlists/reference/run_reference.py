"""Run the independently entered 82E26+82E27 stereo patch circuit.
Requires ngspice with PSpice compatibility enabled in .spiceinit
(set ngbehavior=ps) and manufacturer models obtained separately.
NE5534.301: TI SLOJ049; TL081.301: TI SLOJ069;
LM324_national.lib and LF351_national.lib: National Semiconductor historical library.
No vendor model redistribution in this repository.
"""
import argparse, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--ngspice',default='ngspice')
p.add_argument('--vendor-dir',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--peak',type=float,default=1.)
p.add_argument('--hz',type=float,default=1000.)
p.add_argument('--ratio',type=int,choices=[0,1,2,3],default=1)
p.add_argument('--threshold',type=float,default=0.)
p.add_argument('--atk',type=float,default=27000.)
p.add_argument('--rel',type=int,choices=range(5),default=4)
p.add_argument('--makeup',type=float,default=0.)
p.add_argument('--duration',type=float,default=.03)
p.add_argument('--ac',action='store_true')
a=p.parse_args()
a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=True)
vendor=a.vendor_dir.resolve();ref=Path(__file__).resolve().parent;net=ref.parent
ana='ac dec 50 10 1meg' if a.ac else f'tran 5u {a.duration} 0'
s=f'''Full stereo 82E26/82E27 reference
.include "{net/'dbx202c.cir'}"
.include "{vendor/'national_devices.cir'}"
.include "{ref/'e26.cir'}"
.include "{ref/'e27.cir'}"
.include "{vendor/'NE5534.301'}"
.include "{vendor/'TL081.301'}"
.include "{vendor/'LM324_national.lib'}"
.include "{vendor/'LF351_national.lib'}"
.subckt LM324_PROXY P N VP VN OUT
XU P N VP VN OUT LM324
.ends
V18 P18 0 18
VN18 N18 0 -18
V15 P15 0 15
VN15 N15 0 -15
V12 P12 0 12
VN12 N12 0 -12
V1 U1 0 SIN(0 {a.peak} {a.hz}) AC 1
V2 U2 0 SIN(0 {a.peak} {a.hz})
RS1 U1 PRE1 47
RS2 U2 PRE2 47
X1 PRE1 0 POST1 P18 N18 P15 N15 P12 N12 MAIN SIDE LINK 0 E26PATH RATIO={a.ratio}
X2 PRE2 0 POST2 P18 N18 P15 N15 P12 N12 MAIN SIDE LINK 0 E26PATH RATIO={a.ratio}
X3 LINK MAIN SIDE P18 N18 P12 N12 0 E27MASTER ATK={a.atk} REL={a.rel} TH={a.threshold} MAKE={a.makeup}
RL1 POST1 0 10000
RL2 POST2 0 10000
.options gmin=1e-11 reltol=.001 method=gear
.control
op
print v(post1) v(main) v(side) v(link) v(x3.time) v(x1.t2o) v(x1.t3o) v(x1.t4o) v(x1.t5o)
{ana}
set wr_singlescale
set wr_vecnames
wrdata {a.out/'response.txt'} v(u1) v(post1) v(main) v(side) v(link) v(x3.time) v(x1.t2o) v(x1.t3o) v(x1.t5o)
quit
.endc
.end
'''
deck=a.out/'run.cir';deck.write_text(s)
with (a.out/'ngspice.log').open('w') as f:
    subprocess.run([a.ngspice,'-b',str(deck)],check=True,stdout=f,stderr=subprocess.STDOUT)
if not (a.out/'response.txt').is_file() or (a.out/'response.txt').stat().st_size==0:
    raise RuntimeError('No output data; inspect ngspice.log')
