"""Intrinsic Q1 gate capacitance in the actual shunt-FET bias region.
Separate the external C6=6.8 pF from the junction charge.
Compare earlier candidate and published InterFET CTC-023 2N5457 capacitance parameters.
"""
import os,json,re,math
from build_closed_loop import SP,P
from ngspice_runner import Spice
os.chdir(SP);s=Spice();p=SP/'factory125_gatecap.cir'
base='.model FETTEST NJF(LEVEL=1 VTO=-2 BETA=.0005138674991 LAMBDA=.0151807278311 RD=1 RS=1 N=1 FC=.5 M=.5 B=1 '
cards={'previous':base+'CGS=4.6p CGD=4p PB=.5 IS=181f)','ctc023_capacitance':base+'CGS=3.58p CGD=3.58p PB=3.99 IS=95.6f)'}
rows=[]
for name,card in cards.items():
 for vd,vg in [(15,0),(0,-2.0047),(0,-1.8948),(0,-1.5),(0,-1)]:
  p.write_text(f'Gate AC capacitance\n{card}\nvd d 0 {vd}\nvg g 0 dc {vg} ac 1\nj1 d g 0 FETTEST\n.end\n')
  s.source(p);s.cmd('ac lin 1 1000000 1000000')
  # Current through gate voltage source is opposite device input current.
  ciss=-s.vec('i(vg)')[0].imag/(2*math.pi*1e6)*1e12
  crss=abs(s.vec('i(vd)')[0].imag)/(2*math.pi*1e6)*1e12
  rows.append(dict(profile=name,vds_v=vd,vgs_v=vg,ciss_pf=ciss,crss_pf=crss,cgs_effective_pf=ciss-crss,external_c6_pf=6.8))
  print(rows[-1])
(P/'results'/'factory125_gate_capacitance.json').write_text(json.dumps(rows,indent=2)+'\n')
