"""Quasi-static current symmetry around crossover, with cap voltage frozen by fixture.
This is not the factory AC ripple test. Reports all points and rejects nonphysical OPs."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('rms_pass6_crossover_fine_scratch.cir')
a=.55*.001*np.sqrt(2)
for r in [38000,39000,39500,40000,40500,41000,41500,42000,43000]:
 p.write_text(f"""DBX208 crossover quasi-static
.include dbx208_die_pass5.cir
.include models.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VIN SRC 0 {a}
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {r}
R37 0 SYM 1.5meg
D19 OUT 0 D4148
VAVG CAP 0 -.22952388020657777
X208 IN OUT CAP TRIM SYM VP VN 0 DBX208
.options reltol=1e-4 abstol=1e-12 vntol=1e-6 itl2=200
.end
""")
 try:
  s.source(p);s.cmd(f'dc vin {a} {-a} {-a/20}')
  x=s.vec('v-sweep');i=s.vec('i(vavg)');v=s.vec('v(in)');l=s.vec('v(x208.log)');l2=s.vec('v(x208.log2)')
  assert len(x)==41 and x[-1]<-a*.99 and max(abs(v))<.01 and max(abs(l))<3 and max(abs(l2))<5
  odd=float(np.linalg.norm(i-i[::-1])/2);even=float(np.linalg.norm((i+i[::-1])/2-i[len(i)//2]))
  print(json.dumps(dict(trim=r,odd_even=odd/max(even,1e-20),peak_diff_A=float(i[0]-i[-1]),Iplus=float(i[0]),Iminus=float(i[-1]),Izero=float(i[len(i)//2]), vin_max=float(max(abs(v))), points=[dict(V=float(xx),I=float(ii)) for xx,ii in zip(x,i)])),flush=True)
 except Exception as e:print(json.dumps(dict(trim=r,error=str(e)[:120])),flush=True)
