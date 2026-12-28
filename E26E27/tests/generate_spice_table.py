"""Generate the runtime nonlinear reduction from the independent ngspice deck.
Requires ngspice; the device models and trim values are still provisional."""
from pathlib import Path
import argparse, subprocess, tempfile
import numpy as np
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--ngspice',default='ngspice');p.add_argument('--output',type=Path,default=root/'src/vca_table.hpp');p.add_argument('--side',action='store_true');a=p.parse_args()
with tempfile.TemporaryDirectory() as td:
    td=Path(td);f=td/'sweep.cir'; data=td/'data.txt'
    sym='XA IN OUT EC 0 P N 0 DBX202C' if a.side else 'RSYM SYM 0 1.5meg\nXA IN OUT EC SYM P N 0 DBX202C'
    f.write_text(f'''202C terminal DC grid
.include "{root/'netlists/dbx202c.cir'}"
.include "{root/'netlists/PROVISIONAL-device-models.cir'}"
VP P 0 15
VN N 0 -15
VE EC 0 0
IIN 0 IN 0
VO OUT 0 {0 if a.side else -.00022736}
{sym}
.control
set noaskquit
dc IIN -0.0012 0.0012 0.00001875 VE -0.75 3 0.05
set wr_vecnames
set wr_singlescale
wrdata {data} v(in) i(vo) v(ec)
quit
.endc
.end
''')
    subprocess.run([a.ngspice,'-b',str(f)],check=True)
    d=np.loadtxt(data,skiprows=1).reshape(76,129,4)
    assert np.all(np.isfinite(d))
    with a.output.open('w') as f:
        f.write('// ngspice 44.2 DC solution, original 202C topology, provisional devices/trim.\n#pragma once\nnamespace e26e27 {\n')
        if not a.side: f.write('inline constexpr int ni=129,nc=76;\ninline constexpr double imax=.0012,cmin=-.75,cmax=3.;\n')
        f.write('inline constexpr float '+('vcaSideTable' if a.side else 'vcaTable')+'[nc][ni][2]={\n')
        for row in d:
            f.write(' {'+', '.join('{%.9ef,%.9ef}'%(r[1],r[2]) for r in row)+'},\n')
        f.write('};\n}\n')
