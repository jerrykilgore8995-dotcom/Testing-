from pathlib import Path
from ngspice_runner import Spice
import os,numpy as np
r=Path(__file__).resolve().parent;os.chdir(r);s=Spice();p=r/'dc_scratch.cir'
for lib,trim in [('dbx208.cir',8483.875476),('dbx208_comp_candidate.cir',8133.748466)]:
 for v in [0.0001,.0003,.001228,.003,.01228,.1228,1.228]:
  rows=[]
  for x in [v,-v]:
   p.write_text(f'''208 DC polarity test
.include {lib}
.include models.lib
VP VP 0 15
VN VN 0 -15
VIN SRC 0 DC {x}
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {trim}
R37 0 SYM 1.5meg
C15 CAP 0 22u
X1 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options reltol=1e-6 abstol=1e-14
.end
''')
   try:q=s.run(p,'op',['v(out)','v(in)']);rows.append([float(q['v(out)'][0])*1000,float(q['v(in)'][0])*1000])
   except Exception as e:rows.append([None,None]);print('ERROR',str(e)[:120])
  print(lib,'input_mV',v*1000,'positive/negative output and summing-node mV',rows,flush=True)
