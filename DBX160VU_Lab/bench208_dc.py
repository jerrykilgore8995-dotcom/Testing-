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

# Calibrate using factory range, equal positive/negative low-level DC output as a
# proxy for COMP symmetry. Then check AC law and envelope.
trim=brentq(lambda R:dc(.001228,R)[0]-dc(-.001228,R)[0],8000,15000,xtol=.01)
pr('RMS_SELECTED_TRIM',dict(R=trim,plus=dc(.001228,trim),minus=dc(-.001228,trim)))
def base(a=0,f=1000,signal=None):
 return d208(a=a,f=f,trim=trim,signal=signal).replace('reltol=1e-5 abstol=1e-13 vntol=1e-8','reltol=2e-4 abstol=1e-12 vntol=1e-7')
def aclevel(db,f=100):
 q=go(base(1.228*2**.5*10**(db/20),f),f'tran {1/f/250} .25 .21 {1/f/250}','v(out) v(cap)')
 assert q[-1,0]>.2499
 t=np.arange(.22,.25,1/f/250);y=np.interp(t,q[:,0],q[:,1])
 return dict(db=db,f=f,out=float(y.mean()),ripple_mV=float(np.ptp(y)*1000))
for db in [-60,-40,-20,0,10]:
 guarded('RMS_CAL_LAW',lambda:aclevel(db))
for f in [100,1000,5000]:
 guarded('RMS_FREQ',lambda:aclevel(0,f))
def step(db):
 wave=f'BINPUT SRC 0 V={{1.228*sqrt(2)*sin(2*pi*1000*time)*(time<0.2 ? 0.1 : (time<0.4 ? 0.1*{10**(db/20)} : 0))}}'
 q=go(base(signal=wave),'tran 10u .53 0 10u','v(out)')
 assert q[-1,0]>.5299
 t=np.arange(.001,.529,1e-5);v=np.interp(t,q[:,0],q[:,1]);y=np.convolve(v,np.ones(100)/100,mode='same')
 lo=y[(t>.18)&(t<.19)].mean();hi=y[(t>.38)&(t<.39)].mean()
 ix=np.flatnonzero((t>.2)&(t<.4)&(y<=lo+.63*(hi-lo)))
 m=(t>.415)&(t<.45);slope=np.polyfit(t[m],y[m],1)[0]
 return dict(db=db,delta_mV=float((hi-lo)*1000),attack_ms=float((t[ix[0]]-.2)*1000) if ix.size else None,release_dB_s=float(slope/.006))
for db in [1,10,20,30]:guarded('RMS_CAL_STEP',lambda:step(db))
