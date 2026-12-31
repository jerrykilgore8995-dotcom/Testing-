from pathlib import Path
import numpy as np,json,re
from scipy.optimize import brentq
src=Path('DBX160VU_Lab/bench_app_200_208.py').read_text()
exec(src.split('def d200(')[0]+'def d208('+src.split('def d208(')[1].split('def rmsrun(')[0])
# Independent LM301 engineering macro derived from datasheet specs:
# nominal 200k gain, 1MHz GBW and 0.5V/us at 30pF, 250nA input bias, 75ohm output resistance.
# Compensation terminals explicit; internal transfer is approximate, not a manufacturer transistor model.
orig=(lab/'dbx208.cir').read_text()
alt=out/'lm301_datasheet_scaled_stage.cir'
lm=''' .subckt LM301 P N Y VP VN C1 C8
IBP P VN 250n
IBN N VN 250n
RIN P N 2meg
CIN P N 3p
BGM 0 C1 I={max(-.75u,min(.75u,9.425u*(v(P)-v(N))))}
RDOM C1 0 1.061G
CDOM C1 0 2p
RREF C8 0 1
BDRIVE Y0 0 V={max(v(VN)+2,min(v(VP)-2,20*v(C1)))}
RO Y0 Y 75
.ends LM301'''
alt.write_text(re.sub(r'(?is)\.subckt LM301 P N Y VP VN C1 C8.*?\.ends LM301',lm.strip(),orig))
def base(a=0,f=100,trim=8483.876,signal=None):
 return d208(a=a,f=f,trim=trim,signal=signal).replace(str(lab/'dbx208.cir'),str(alt)).replace('reltol=1e-5 abstol=1e-13 vntol=1e-8','reltol=2e-4 abstol=1e-12 vntol=1e-7')
def dc(v,r):
 return go(base(trim=r,signal=f'VIN SRC 0 DC {v}'),'op','v(out)')[0,1]
try:
 trim=brentq(lambda r:dc(.001228,r)-dc(-.001228,r),8000,75000)
except Exception:trim=8483.876
pr('ALT_TRIM',trim)
for db in [-60,-50,-40,-20,0,10]:
 try:
  q=go(base(1.228*2**.5*10**(db/20),100,trim),'tran 40u .9 .8 40u','v(out) v(in)')
  t=np.arange(.85,.9,4e-5);v=np.interp(t,q[:,0],q[:,1]);pr('ALT_RMS',dict(db=db,end=float(q[-1,0]),out=float(v.mean()),ripple_mV=float(np.ptp(v)*1000),in_peak_mV=float(np.max(abs(q[:,2]))*1000)))
 except Exception as e:pr('ALT_ERR',str(e))
