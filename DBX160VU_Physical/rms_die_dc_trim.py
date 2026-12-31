from ngspice_runner import Spice
from pathlib import Path
import numpy as np,sys,json
s=Spice();p=Path('rms_die_dc_scratch.cir')
base="""208 detector DC trim diagnostic
.include dbx208_die_candidate.cir
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VINPUT SRC 0 DC 0
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {RTRIM}
R37 0 SYM 1.5meg
D19 OUT 0 D4148
C15 CAP 0 22u
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options method=gear reltol=1e-5 abstol=1e-13
.param RTRIM=15000
.end
"""
# Work in a single DC sweep so the negative/positive branch follows the same solution.
for r in [8000,15000,22000,30000,39000,47000,56000,68000,75000]:
 p.write_text(base.replace('RTRIM=15000',f'RTRIM={r}'));s.source(p);s.cmd('dc vinput -.001 .001 .0001')
 try:
  x=s.vec('v-sweep');v=s.vec('v(out)');i=s.vec('v(in)');cap=s.vec('v(cap)');
  print(json.dumps(dict(R=r,end=float(x[-1]),output_minus=float(v[0]),output_plus=float(v[-1]),input_offset=float(i[len(i)//2]),cap_diff=float(cap[-1]-cap[0]),out_diff=float(v[-1]-v[0]))),flush=True)
 except Exception as e:print(r,e,s.log[-4:],flush=True)
