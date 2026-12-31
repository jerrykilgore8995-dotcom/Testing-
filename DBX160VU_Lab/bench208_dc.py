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
# Fixed 100Hz with relaxed precision to diagnose LM301 compensation/convergence quickly
def tran(db):
 base=d208(a=1.228*2**.5*10**(db/20),f=100).replace('reltol=1e-5 abstol=1e-13 vntol=1e-8','reltol=2e-4 abstol=1e-12 vntol=1e-7')
 q=go(base,'tran 40u .12 .1 40u','v(out) v(cap) v(x1.log)')
 return dict(db=db,end=float(q[-1,0]),out=float(np.mean(q[:,1])),ripple=float(np.ptp(q[:,1])),log_min=float(np.min(q[:,3])),log_max=float(np.max(q[:,3])))
for db in [-20,0]:guarded('RMS_SHORT',lambda:tran(db))
