"""Generate the production single THAT2181A model tables with ngspice/numpy.
Supply the manufacturer model locally; it is not distributed in this repo.
Example: python tests/generate_xlogic_2181a.py /path/to/2181.lib
"""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile
import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('vendor_model',type=Path)
parser.add_argument('--ngspice',default='ngspice')
parser.add_argument('--output-dir',type=Path,default=Path(__file__).resolve().parents[1]/'src')
args=parser.parse_args()
model=args.vendor_model.resolve()
if not model.is_file():parser.error("Vendor model file is missing")
scale=20/167.84
trims=(.7351794331389282,.20556023589663347)

def deck(side,p=15,n=-15,vo=None):
    if vo is None:vo=0 if side else -.00022736
    return f"""VCA 2181b {'side' if side else 'main'}
VP P 0 {p}
VN N 0 {n}
VE EC 0 0
IIN 0 IN DC 0 AC 1
VO OUT 0 {vo}
.include "{model}"
RBIAS VEE N 5.1k
VTR TR 0 {trims[side]}
RSYM TR SYM 680k
XA IN 0 EC SYM VEE 0 P OUT THAT2181A
"""

def run(body,commands,folder):
    cir=folder/'test.cir';out=folder/'test.dat'
    if out.exists():out.unlink()
    cir.write_text(body+'.control\nset noaskquit\nset numdgt=14\nset wr_vecnames\nset wr_singlescale\n'+commands.replace('$DATA',str(out))+'\nquit\n.endc\n.end\n')
    r=subprocess.run([args.ngspice,'-b',str(cir)],capture_output=True,text=True)
    if r.returncode or 'Error:' in r.stderr or not out.exists():raise RuntimeError(r.stdout[-1500:]+r.stderr[-1500:])
    return np.loadtxt(out,skiprows=1)

def unit(side,folder):
    def grid(body,nn,cc,dx,de,fields):
        d=run(body,f'dc IIN -.0012 .0012 {dx:.15g} VE {-.75*scale:.15g} {3*scale:.15g} {de*scale:.15g}\nwrdata $DATA '+fields,folder)
        return d.reshape(cc,nn,-1)[:,:,1:]
    m=grid(deck(side),321,151,.0024/320,.025,'v(in) i(vo) i(ve) i(vp) i(vn)')
    g=lambda body:grid(body,17,16,.00015,.25,'v(in) i(vo)')
    p=(g(deck(side,p=15.1))-g(deck(side,p=14.9)))/.2
    n=(g(deck(side,n=-14.9))-g(deck(side,n=-15.1)))/.2
    vo=0 if side else -.00022736
    v=(g(deck(side,vo=vo+.01))-g(deck(side,vo=vo-.01)))/.02
    noise=[];ac=[]
    for ec in np.arange(-.75,3.001,.25):
        body=deck(side).replace('VE EC 0 0',f'VE EC 0 {ec*scale:.15g}')
        f=folder/'noise.cir'
        f.write_text(body+'HOUT NOUT 0 VO 15000\n.control\nnoise v(nout) IIN dec 30 20 20000\nprint onoise_total\nquit\n.endc\n.end\n')
        r=subprocess.run([args.ngspice,'-b',str(f)],capture_output=True,text=True)
        match=re.search(r'onoise_total\s*=\s*(\S+)',r.stdout)
        if not match:raise RuntimeError(r.stdout[-600:]+r.stderr[-600:])
        noise.append(float(match[1])/15000/np.sqrt(19980))
        # Same AC deck precision as the experiment.
        body=deck(side).replace('VE EC 0 0',f'VE EC 0 {ec*scale}')
        a=run(body,'ac lin 3 100 20000\nwrdata $DATA i(vo)',folder)
        h=a[:,1]+1j*a[:,2];w=2*np.pi*a[:,0]
        ac.append([-np.angle(-h[0])/w[0],(abs(h[-1])/abs(h[0])-1)/(w[-1]**2-w[0]**2)])
    return dict(grid=m[:,:,:2],load=m[::10,::20,3:]*[-1,1],rail=np.concatenate([p,n,v],axis=-1),noise=np.array(noise),ac=np.array(ac))

def arr(a):
    if a.ndim==1:return '{'+','.join(f'{x:.12e}' for x in a)+'}'
    return '{\n'+',\n'.join(arr(y) for y in a)+'\n}'

with tempfile.TemporaryDirectory(prefix='e26_2181a_') as tmp:
    data=[unit(side,Path(tmp)) for side in (False,True)]
p=args.output_dir;p.mkdir(parents=True,exist_ok=True);d=p/'vca2181a_tables';d.mkdir(exist_ok=True)
with (p/'vca2181a.hpp').open('w') as f:
    f.write('#pragma once\n// Derived from the vendor THAT2181A macromodel. See documentation/V15.md.\nnamespace e26e27 {\ninline const double xlogicGrid[2][151][321][2]={\n')
    for i,side in enumerate('as'):
        f.write('{\n')
        for r in range(0,151,8):
            name=f'{side}_{r:03d}.inc'
            (d/name).write_text(',\n'.join(arr(row) for row in data[i]['grid'][r:r+8])+',\n')
            f.write(f'#include "vca2181a_tables/{name}"\n')
        f.write('},\n')
    f.write('};\n')
    for key,name in [('rail','Rail'),('load','Load'),('noise','Noise'),('ac','AC')]:
        a=np.array([n[key] for n in data]);f.write(f'inline const double xlogic{name}'+''.join(f'[{s}]' for s in a.shape)+'='+arr(a)+';\n')
    f.write('}\n')
