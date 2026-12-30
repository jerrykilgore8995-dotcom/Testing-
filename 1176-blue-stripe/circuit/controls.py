"""Measured vintage Allen-Bradley Rev B dual-deck resistance constraints.
Rotation u=0 quiet, u=1 loud; two independent fitted exponential tracks.
Not an exact measured continuous track or established serial 101–125 taper.
"""
import numpy as np
def track(x,end,mid):
    k=2*np.log(end/mid-1)
    return max(.01,end*np.expm1(k*x)/np.expm1(k))
def pad(u,bridge_end=315000,bridge_mid=6000,shunt_end=35000,shunt_mid=80):
    u=np.clip(u,0,1)
    return track(1-u,bridge_end,bridge_mid),track(u,shunt_end,shunt_mid)
def electrical_pad(u,load=740,source=600):
    a,b=pad(u);g=1/620
    Y=np.array([[1/source+1/a+g,-g,-1/a],[-g,2*g+1/b,-g],[-1/a,-g,1/a+g+1/load]])
    v=np.linalg.solve(Y,[1/source,0,0])
    return 20*np.log10(v[2]),v[0]/((1-v[0])/source)
if __name__=='__main__':
    import csv
    from pathlib import Path
    out=Path(__file__).resolve().parents[1]/'results'/'attenuator_taper.csv'
    with out.open('w') as f:
        w=csv.writer(f);w.writerow(['rotation_loud_fraction','bridge_ohm','shunt_ohm','gain_vs_open_source_dB','input_Z_ohm_740_load'])
        for u in np.linspace(0,1,101):w.writerow([u,*pad(u),*electrical_pad(u)])
