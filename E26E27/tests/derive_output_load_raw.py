import re, subprocess
from pathlib import Path
import numpy as np
import argparse
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--models',type=Path,required=True);p.add_argument('--ngspice',default='ngspice');args=p.parse_args()
root=args.out.resolve();root.mkdir(parents=True,exist_ok=True)
project=Path(__file__).resolve().parents[1]
src=(project/'netlists/reference/e26.cir').read_text()
exe=args.ngspice
for side in (False,True):
  trim=re.search(r'^XA'+('2' if side else '1')+r'.*?DBX202C (.*)$',src,re.M).group(1)
  sym='XA IN OUT EC 0 P N 0 DBX202C' if side else 'RSYM SYM 0 1.5meg\nXA IN OUT EC SYM P N 0 DBX202C'
  def run(p=15,n=-15,ec=0,ac=False,vo=0):
    a=root/'dynamic_dat.txt'
    ctrl=f'ac dec 50 10 1meg\nwrdata {a} v(in) i(vo)' if ac else f'dc IIN -.0012 .0012 .00015 VE -.75 3 .25\nwrdata {a} v(in) i(vo) v(ec)'
    deck=f"""202C dynamic
.include "{project/'netlists/dbx202c.cir'}"
.include "{args.models.resolve()}"
VP P 0 {p}
VN N 0 {n}
VE EC 0 {ec}
IIN 0 IN DC 0 AC 1
VO OUT 0 {(0 if side else -.00022736)+vo}
{sym} {trim}
.control
set wr_vecnames
set wr_singlescale
{ctrl}
quit
.endc
.end
"""
    (root/'dynamic.cir').write_text(deck)
    subprocess.run([exe,'-b',str(root/'dynamic.cir')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return np.loadtxt(a,skiprows=1)
  d=run().reshape(16,17,4)
  s=(run(vo=.01)-run(vo=-.01)).reshape(16,17,4)/.02
  print('side',side,'range',s[:,:,1:3].min((0,1)),s[:,:,1:3].max((0,1)))
  np.save(root/('vo_side.npy' if side else 'vo_main.npy'),s[:,:,1:3])
