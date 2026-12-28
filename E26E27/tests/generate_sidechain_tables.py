"""Export only independent SPICE terminal results, not manufacturer model source.
Fine region ±2.5V at 5mV increments; outer region ±16.5V at 25mV.
Rows contain negative T7O (driver magnitude convention), current into the
rectifier input, T6O and diode D4 forward current.
"""
import numpy as np
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--ref',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
for r in range(4):
 fine=np.loadtxt(a.ref/f'rect_dc_{r}.dat',skiprows=1)
 wide=np.loadtxt(a.ref/f'rect_outer_{r}.dat',skiprows=1)
 # include both boundaries, no gaps. Exact data grid stored as linear interp.
 v=np.r_[np.linspace(-16.5,-2.5,561)[:-1],np.linspace(-2.5,2.5,1001),np.linspace(2.5,16.5,561)[1:]]
 rows=[]
 for x in v:
  t=fine if abs(x)<=2.5 else wide
  if x<t[0,0]-1e-6 or x>t[-1,0]+.026:raise ValueError((r,x,t[0,0],t[-1,0]))
  rows.append([-np.interp(x,t[:,0],t[:,4]),-np.interp(x,t[:,0],t[:,8]),np.interp(x,t[:,0],t[:,1]),np.interp(x,t[:,0],t[:,7])])
 with (a.out/f'sidechain_dc_{r}.inc').open('w') as o:
  o.write('// Independent vendor SPICE DC terminal sweeps, not model netlists.\n')
  for y in rows:o.write('{'+','.join(f'{x:.7e}f' for x in y)+'},\n')
