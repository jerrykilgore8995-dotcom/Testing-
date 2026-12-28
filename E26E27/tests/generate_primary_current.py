"""Extract DC rail draw for all four frozen 1–3% AREA mismatch specimens.
Provide the same local vendor-equivalent model library used in v0.8."""
from pathlib import Path
import re,argparse,subprocess
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--vendor-models',type=Path,required=True);p.add_argument('--ngspice',default='ngspice');a=p.parse_args()
root=Path(__file__).resolve().parents[1];d=a.out.resolve();d.mkdir(parents=True,exist_ok=True)
s=(root/'netlists/reference/e26.cir').read_text();units=['audio_left','audio_right','sidechain_left','sidechain_right'];data=[]
for j,u in enumerate(units):
 side=j>=2;trim=re.search(r'^XA'+('2' if side else '1')+r'.*?DBX202C (.*)$',s,re.M).group(1)
 sym='XA IN OUT EC 0 P N 0 DBX202C' if side else 'RSYM SYM 0 1.5meg\nXA IN OUT EC SYM P N 0 DBX202C'
 f=d/f'{u}_load.cir';dat=d/f'{u}_load.dat'
 f.write_text(f'''202C rail current
.include "{root}/netlists/mismatch_1to3pct/{u}.cir"
.include "{a.vendor_models.resolve()}"
VP P 0 15
VN N 0 -15
VE EC 0 0
IIN 0 IN DC 0
VO OUT 0 {0 if side else -.00022736}
{sym} {trim}
.control
set wr_vecnames
set wr_singlescale
dc IIN -.0012 .0012 .00015 VE -.75 3 .25
wrdata {dat} i(vp) i(vn)
quit
.endc
.end
''')
 r=subprocess.run([a.ngspice,'-b',str(f)],text=True,capture_output=True,check=True)
 (d/f'{u}_load.log').write_text(r.stdout+r.stderr)
 data.append(np.loadtxt(dat,skiprows=1).reshape(16,17,3)[:,:,1:]*[-1,1])
with (root/'src/vca_primary_current.hpp').open('w') as w:
 w.write('#pragma once\n// Model-derived positive/negative supply draw. Units amperes.\n// unit order audio L/R then sidechain L/R; ec -0.75..3V, Iin -1.2..1.2mA.\nnamespace e26e27 {\ninline constexpr float primaryCurrent[4][16][17][2]={\n')
 for z in data:
  w.write('{\n')
  for row in z:w.write('{'+','.join('{'+','.join(f'{a:.8e}f' for a in cell)+'}' for cell in row)+'},\n')
  w.write('},\n')
 w.write('};\n}\n')
