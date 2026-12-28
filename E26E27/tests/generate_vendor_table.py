"""Regenerate calibrated manufacturer-equivalent dbx 202C terminal grids.
Vendor model files obtained separately using prepare_models.py.
Factory trim values unknown; fitted selected resistors are in reference/e26.cir."""
from pathlib import Path
import argparse,subprocess,tempfile,re
import numpy as np
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--ngspice',default='ngspice');p.add_argument('--vendor-models',type=Path,required=True);a=p.parse_args()
e26=(root/'netlists/reference/e26.cir').read_text()
for side in (False,True):
    sel=re.search(r'^XA'+('2' if side else '1')+r' .*?DBX202C (.*)$',e26,re.M).group(1)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);data=td/'data.txt';deck=td/'grid.cir'
        sym='XA IN OUT EC 0 P N 0 DBX202C' if side else 'RSYM SYM 0 1.5meg\nXA IN OUT EC SYM P N 0 DBX202C'
        deck.write_text(f'''202C vendor-calibrated terminal grid
.include "{root/'netlists/dbx202c.cir'}"
.include "{a.vendor_models.resolve()}"
VP P 0 15
VN N 0 -15
VE EC 0 0
IIN 0 IN 0
VO OUT 0 {0 if side else -.00022736}
{sym} {sel}
.control
set wr_vecnames
set wr_singlescale
dc IIN -.0012 .0012 .00001875 VE -.75 3 .05
wrdata {data} v(in) i(vo) v(ec)
quit
.endc
.end
''')
        subprocess.run([a.ngspice,'-b',str(deck)],check=True)
        d=np.loadtxt(data,skiprows=1).reshape(76,129,4)
        assert np.all(np.isfinite(d))
        path=root/'src'/('vca_side_table.hpp' if side else 'vca_table.hpp')
        with path.open('w') as f:
            f.write('// ngspice 44.2 vendor-model equivalents, calibrated selected resistors.\n#pragma once\nnamespace e26e27 {\n')
            if not side:f.write('inline constexpr int ni=129,nc=76;\ninline constexpr double imax=.0012,cmin=-.75,cmax=3.;\n')
            f.write('inline constexpr float '+('vcaSideTable' if side else 'vcaTable')+'[nc][ni][2]={\n')
            for row in d:f.write(' {'+', '.join('{%.9ef,%.9ef}'%(r[1],r[2]) for r in row)+'},\n')
            f.write('};\n}\n')
