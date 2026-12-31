from pathlib import Path
import numpy as np,json
src=Path('DBX160VU_Lab/bench_app_200_208.py').read_text()
exec(src.split('def d200(')[0]+'def d208('+src.split('def d208(')[1].split('def rmsrun(')[0])
orig=(lab/'dbx208.cir').read_text()
for cp in [5,15]:
 alt=out/f'comp_{cp}.cir'
 alt.write_text(orig.replace('C1 COMP1 COMP8 15p',f'C1 COMP1 COMP8 {cp}p'))
 for tr in [8000,8483.876,10000,15000]:
  try:
   b=d208(a=1.228*2**.5*.001,f=100,trim=tr).replace(str(lab/'dbx208.cir'),str(alt)).replace('reltol=1e-5 abstol=1e-13 vntol=1e-8','reltol=2e-4 abstol=1e-12 vntol=1e-7')
   q=go(b,'tran 30u .08 .06 30u','v(out) v(in) v(x1.log)')
   t=np.arange(.06,.08,1e-5);z=np.interp(t,q[:,0],q[:,1])
   pr('LOW_LEVEL',dict(C1=cp,trim=tr,end=float(q[-1,0]),out=float(z.mean()),ripple_mV=float(np.ptp(z)*1000),in_peak_mV=float(np.max(abs(q[:,2]))*1000),log_peak=float(np.max(abs(q[:,3])))))
  except Exception as e:pr('LOW_ERR',str(e))
