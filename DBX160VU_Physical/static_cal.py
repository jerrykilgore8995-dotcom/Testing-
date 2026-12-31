from ngspice_runner import Spice
from pathlib import Path
from scipy.optimize import brentq
import numpy as np,os,re,json
os.chdir(Path(__file__).parent);s=Spice();base=Path('full_160.cir').read_text()
# DC RMS equivalence fixture isolates the settled control law from carrier/ripple convergence.
# DC source matches the internal RMS voltage of a sine at the declared differential connector voltage.
# This is not a transient compressor measurement or a substitute for it.
base=base.replace('XC11 A3 RMSAC CAP_PHYS C=.33u ESR={CAP_ESR_FILM}','VDETRMS RMSAC 0 DC {RMSDC}')
base=base.replace('.param THPOS=', '.param RMSDC=.5507 THPOS=')
# Full circuit OP can land in brownout if not seeded; use actual fixture operating-point voltages.
base=base.replace('.end\n','.nodeset v(vpv)=7.5 v(oa6vp)=15.7 v(oa6vn)=-15.7 v(hotint)=0 v(muteg)=-23.99\n.end\n')
p=Path('static_scratch.cir')
def eval_(db=0,th=.5,rp=.75,lc=.5,rc=.7,make=.5):
 d=1.228*10**(db/20)*10e3/22300 # 100-ohm source leg
 a=base
 for k,v in [('RMSDC',d),('THPOS',th),('RATIOPOS',rp),('LEVELCAL',lc),('RATIOCAL',rc),('MAKEUPPOS',make)]:a=re.sub(r'\b'+k+r'=[\d.eE+-]+',k+'='+str(v),a)
 p.write_text(a)
 q=s.run(p,'op',['v(level)','v(thsum)','v(thfb)','v(compamp)','v(rectout)','v(drive)','v(ctrl)','v(rmsout)','v(vpv)','v(oa6vp)','v(oa6vn)'])
 out={k:float(v[0]) for k,v in q.items()}
 if not(6.8<out['v(vpv)']<8.2 and out['v(oa6vp)']>10 and out['v(oa6vn)']<-10):raise ValueError('invalid op '+str(out))
 q=s.run(p,'ac lin 1 1000 1000',['v(outplus)','v(outminus)'])
 out['gain']=float(20*np.log10(abs(q['v(outplus)'][0]-q['v(outminus)'][0])));return out
for x in [0.001,.5,.999]:
 try:print('LEVEL',x,eval_(lc=x),flush=True)
 except Exception as e:print('FAIL',x,str(e),flush=True)
try:lc=brentq(lambda x:eval_(lc=x)['v(level)']+.011,.001,.999); print('LEVELCAL',lc,flush=True)
except Exception as e: print('LC FAIL',str(e),flush=True);lc=.5
for th in [.001,.25,.5,.75,.999]:
 for db in [-40,-30,-20,-10,0,10]:
  try:print('CURVE',json.dumps(dict(lc=lc,th=th,db=db,**eval_(db,th,.9,lc))),flush=True)
  except Exception as e:print('FAIL',db,th,str(e)[:200],flush=True)
