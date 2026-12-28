"""Derive four independent, fixed 202C virtual specimens with pair AREA mismatch.
No output harmonic injection. Keep selected resistors at nominal v05 values.
The random seed is fixed before measurement; spread is relative to pair mean.
AREA scales saturation current, capacitances and internal resistances per SPICE.
"""
from pathlib import Path
import argparse, subprocess, re, csv, random, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--ngspice',default='ngspice')
p.add_argument('--vendor-models',type=Path,required=True)
p.add_argument('--seed',type=int,default=20261228)
p.add_argument('--fixed-percent',type=float,default=None)
p.add_argument('--one-to-three',action='store_true')
a=p.parse_args()
e26=(root/'netlists/reference/e26.cir').read_text()
nom=(root/'netlists/dbx202c.cir').read_text()
rng=random.Random(a.seed)
units=['audio_left','audio_right','sidechain_left','sidechain_right']
manifest=[]
suffix='_1to3pct' if a.one_to_three else '_1pct' if a.fixed_percent==1 else ''
if a.fixed_percent not in (None,1):raise ValueError('Use omitted spread or --fixed-percent 1')
netdir=root/'netlists'/('mismatch'+suffix);netdir.mkdir(exist_ok=True)
for k,unit in enumerate(units):
    net=nom
    for pair in range(1,7):
        random_spread=rng.uniform(.01,.03) if a.one_to_three else rng.uniform(.02,.05)
        sign=rng.choice((-1,1))
        delta=(random_spread if a.fixed_percent is None else a.fixed_percent/100)*sign
        x,y=1+delta/2,1-delta/2
        for letter,area in [('A',x),('B',y)]:
            net=re.sub(rf'^(QA{pair}{letter} .*)$',rf'\g<1> {area:.10f}',net,flags=re.M)
        manifest.append([a.seed,unit,f'QA{pair}',100*delta,x,y])
    (netdir/f'{unit}.cir').write_text(net)
with (root/'documentation'/f'vca_mismatch{suffix}_manifest.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['seed','unit','pair','signed_percent_of_pair_mean','area_A','area_B']);w.writerows(manifest)
def solve(k):
    unit=units[k];side=k>=2
    sel=re.search(r'^XA'+('2' if side else '1')+r' .*?DBX202C (.*)$',e26,re.M).group(1)
    sym='XA IN OUT EC 0 P N 0 DBX202C' if side else 'RSYM SYM 0 1.5meg\nXA IN OUT EC SYM P N 0 DBX202C'
    def run(vo,fine):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);data=td/'data.txt';deck=td/'grid.cir'
            sweep='dc IIN -.0012 .0012 .00001875 VE -.75 3 .05' if fine else 'dc IIN -.0012 .0012 .00015 VE -.75 3 .25'
            deck.write_text(f'''202C random specimen {unit}
.include "{netdir/f'{unit}.cir'}"
.include "{a.vendor_models.resolve()}"
VP P 0 15
VN N 0 -15
VE EC 0 0
IIN 0 IN 0
VO OUT 0 {(0 if side else -.00022736)+vo}
{sym} {sel}
.control
set wr_vecnames
set wr_singlescale
{sweep}
wrdata {data} v(in) i(vo) v(ec)
quit
.endc
.end
''')
            r=subprocess.run([a.ngspice,'-b',str(deck)],text=True,capture_output=True,check=True)
            if not data.exists(): raise RuntimeError(r.stdout+r.stderr)
            d=np.loadtxt(data,skiprows=1).reshape((76,129,4) if fine else (16,17,4))
            assert np.all(np.isfinite(d))
            assert np.allclose(d[:,:,0],np.linspace(-.0012,.0012,d.shape[1]),atol=1e-8)
            assert np.allclose(d[:,:,3],np.linspace(-.75,3,d.shape[0])[:,None],atol=1e-7)
            return d[:,:,1:3]
    fine=run(0,True)
    vo=(run(.01,False)-run(-.01,False))/.02
    print(unit, 'Iout range', fine[:,:,1].min(),fine[:,:,1].max(), 'zero-current at EC0', fine[15,64,1],flush=True)
    return fine,vo
with ThreadPoolExecutor(max_workers=4) as pool: values=list(pool.map(solve,range(4)))
with (root/f'src/vca_mismatch{suffix}_table.hpp').open('w') as f:
    f.write('// Fixed independent 202C specimens: transistor AREA mismatch; ngspice.\n#pragma once\nnamespace e26e27 {\n')
    for i,(name,ny,nx) in enumerate([('vcaMismatch1to3PctTable' if a.one_to_three else 'vcaMismatch1PctTable' if suffix else 'vcaMismatchTable',76,129),('voMismatch1to3Pct' if a.one_to_three else 'voMismatch1Pct' if suffix else 'voMismatch',16,17)]):
        f.write(f'inline constexpr float {name}[4][{ny}][{nx}][2]={{\n')
        for k,v in enumerate(values):
            payload='{\n'+''.join(' {'+', '.join('{%.9ef,%.9ef}'%tuple(r) for r in row)+'},\n' for row in v[i])+'},\n'
            if i==0:
                (root/'src'/f'vca_mismatch{suffix}_{k}.inc').write_text(payload)
                f.write(f'#include "vca_mismatch{suffix}_{k}.inc"\n')
            else:
                f.write(payload)
        f.write('};\n')
    f.write('}\n')
