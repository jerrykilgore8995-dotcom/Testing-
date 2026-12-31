from pathlib import Path
from ngspice_runner import Spice
import numpy as np,os,re
r=Path(__file__).resolve().parent;os.chdir(r);s=Spice();src=(r/'front_end.cir').read_text()
# Isolate audio branch for harmonic validation; replace detector with its input resistor and ideal virtual ground.
src=src.replace('R38 RMSAC RMSIN 23.2k','R38 RMSAC 0 23.2k');src=re.sub(r'^X208 .*$', '',src,flags=re.M)
for f in (100,1000,5000,10000):
 for db in (-18,4,18):
  a=.775*10**(db/20)*2**.5/2
  p=r/'audio_scratch.cir';p.write_text(src.replace('SIN(0 -.614 1000)',f'SIN(0 {-a} {f})').replace('SIN(0 .614 1000)',f'SIN(0 {a} {f})'))
  try:
   q=s.run(p,f'tran {1/f/300} {max(.03,30/f)} {max(.03,30/f)-10/f} {1/f/300}',['time','v(iv)']);t=q['time'];y=q['v(iv)'];assert t[-1]>.999*max(.03,30/f);w=np.sqrt(np.gradient(t));x=2*np.pi*f*t;X=np.column_stack([np.ones(len(t))]+[z for k in range(1,21) for z in (np.cos(k*x),np.sin(k*x))]);b=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2]);rr=h[1:]/h[0];print(f,db,'THD %',100*np.linalg.norm(rr),'K2 %',100*rr[0],'K3 %',100*rr[1],flush=True)
  except Exception as e:print('FAIL',f,db,str(e)[:180],flush=True)
