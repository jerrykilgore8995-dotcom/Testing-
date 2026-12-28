"""Build independent TL081 / 10:1 feedback node fixtures, no vendor redistribution.
Generate the passive BIAS7-vs-T7O table and write transient terminal traces
for 10:1 actual feedback KCL, plus multitone/burst holdouts.
"""
import argparse, subprocess
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--models',required=True,type=Path);p.add_argument('--ngspice',required=True);p.add_argument('--out',required=True,type=Path);p.add_argument('--table',type=Path);a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);model=a.models.resolve()
base=(Path(__file__).resolve().parents[1]/'netlists/reference/e26.cir').read_text()
rect=base.split('* T6 precision rectifier and T7 summing amp; diode orientations verified.')[1].split('.ends E26PATH')[0].replace('GND','0').replace('D4 BIAS7 T7O DSW','VD4 BIAS7 D4A 0\nD4 D4A T7O DSW').replace('D6 LINK T7O DSW','VD6 LINK D6A 0\nD6 D6A T7O DSW')
common=f'''Ratio10 feedback analysis
.include "{model}/TL081.301"
V18 P18 0 17.88
VN18 N18 0 -17.88
V12 P12 0 12
VN12 N12 0 -12
.model DSW D(is=2.52n n=1.752 rs=.568 cjo=4p tt=4n)
.param RATIO=2
.options reltol=1e-6 abstol=1e-12 vntol=1e-7 method=gear
'''
def run(name,body,cmd,vectors):
 f=out/f'{name}.cir';dat=out/f'{name}.dat'
 f.write_text(common+body+f'\n.control\n{cmd}\nset wr_singlescale\nset wr_vecnames\nwrdata {dat} {vectors}\nquit\n.endc\n.end\n')
 proc=subprocess.run([a.ngspice,'-b',str(f)],capture_output=True,text=True);(out/f'{name}.log').write_text(proc.stdout+proc.stderr)
 if not dat.exists():raise RuntimeError(f'Nonconverged {name}')
 return np.loadtxt(dat,skiprows=1)
# Preserve the actual passive BIAS7 subnetwork (R38, D4 and R39..R45, D7).
passive='R38 TN7 BIAS7'+rect.split('R38 TN7 BIAS7')[1].split('D5 T7O TN7')[0]+'R39 BIAS7'+rect.split('R39 BIAS7')[1]
b=run('bias7',passive+'\nVOUT T7O 0 0\nVN TN7 0 0\n','dc VOUT -17 1 .01','v(bias7) i(vd4)')
if a.table:
 with a.table.open('w') as f:
  f.write('// SPICE passive R38..R45/D4/D7 actual network, VN7=0, output -17..+1V at 10mV.\n')
  for i in range(0,len(b),8):f.write(','.join(f'{x:.8e}f' for x in b[i:i+8,1])+',\n')
for hz in (100,1000,5000,10000,20000):
 run(f'node_{hz}',rect+f'\nVIN RECTIN 0 SIN(0 .25 {hz})\nRATT LINK TCV 82000\nVTCV TCV 0 -.535',f'tran {1/hz/300:.12g} {8/hz:.12g} {4/hz:.12g} {1/hz/300:.12g}','v(rectin) v(tn6) v(tn7) v(t6o) v(half) v(t7o) v(bias7) i(vd6) i(vd4) v(link) i(vin)')
for name,expr in [('multitone','0.20*sin(2*pi*1000*time)+0.11*sin(2*pi*7000*time+.6)+0.055*sin(2*pi*17000*time+1.1)'),('hf_burst','0.31*sin(2*pi*16000*time)*(time>.001)*(time<.009)+0.08*sin(2*pi*1000*time)')]:
 run(name,rect+f'\nBIN RECTIN 0 V={expr}\nRATT LINK TCV 82000\nVTCV TCV 0 -.535','tran .1u .012 .004 .1u','v(rectin) v(t6o) v(half) v(t7o) v(bias7) i(vd6) i(vd4) v(link)')
