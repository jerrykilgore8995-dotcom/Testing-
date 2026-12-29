"""Generate the loaded 2N5457 DC transfer for a bounded runtime candidate.
Includes drain/gate terminal effects of the physical divider and gate
stopper at the three actual R2 feedback ratios. Does not model charge.
Run with ngspice CLI and numpy. The table is regenerated, not hand-fit."""
import sys,struct
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'E26-Crush-Prototype-r1'))
from probe import run
from concurrent.futures import ThreadPoolExecutor
X0=-10.; DX=.015625; NX=1281
C0=-1.275; DC=.005; NC=103
def cell(fb):
    net=f"""VIN drv 0 0
RSER drv d 1k
VCTRL ctl 0 {C0}
EGF gb 0 VALUE={{V(ctl)+{fb}*V(d)}}
RG gb g 10k
JF d g 0 J5457
"""
    a=run(net,f'dc VIN {X0} {X0+DX*(NX-1)} {DX} VCTRL {C0} {C0+DC*(NC-1)} {DC}\nwrdata $OUT v(ctl) v(d)')
    assert a.shape==(NX*NC,3),a.shape
    assert np.allclose(a[:,0].reshape(NC,NX), X0+np.arange(NX)*DX)
    assert np.allclose(a[:,1].reshape(NC,NX), (C0+np.arange(NC)*DC)[:,None])
    y=a[:,2].reshape(NC,NX)
    assert np.all(np.isfinite(y))
    return y.astype('<f4')
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        vals=list(pool.map(cell,(.46,.48,.49)))
    p=P/'crush_dc.bin'
    with open(p,'wb') as f:
        f.write(struct.pack('<II4d',NX,NC,X0,DX,C0,DC))
        for v in vals:f.write(v.tobytes())
    print('Generated',p.name,p.stat().st_size)
