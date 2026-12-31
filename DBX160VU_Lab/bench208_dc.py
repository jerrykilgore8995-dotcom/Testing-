from pathlib import Path
import numpy as np, re, json
from scipy.optimize import brentq
src=Path('DBX160VU_Lab/bench_app_200_208.py').read_text()
exec(src.split('def d200(')[0]+'def d208('+src.split('def d208(')[1].split('def rmsrun(')[0])
def guarded(tag,fun):
 try:pr(tag,fun())
 except Exception as e:pr(tag+'_ERR',str(e))
def dc(v,tr):
 q=go(d208(trim=tr,signal=f'VIN SRC 0 DC {v}'),'op','v(out) v(cap) v(x1.log) v(x1.log2) v(in)')
 return q[0,1:].tolist()
for tr in [8000,15000,30000,50000,75000]:
 guarded('DC_TRIM',lambda:dict(R=tr,plus=dc(.001228,tr),minus=dc(-.001228,tr),zero=dc(0,tr)))
for v in [.001228,.01228,.1228,1.228,3.883]:
 guarded('DC_LAW',lambda:dict(v=v,plus=dc(v,30000),minus=dc(-v,30000)))
