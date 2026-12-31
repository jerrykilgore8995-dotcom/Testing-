"""Fit unknown monolithic device estimates against independent LM301 bench.
No external capacitor, resistor or source modifications."""
from ngspice_runner import Spice
from pathlib import Path
from scipy.optimize import least_squares
import numpy as np,json,sys
s=Spice();p=Path('lm301_pass5_fit_scratch.cir')
names=['A17B','A13','A14','A21','BIN','BP','FRAC','JBIAS','A16','A11','PTF','PCJE','PCJC','NVAF','PVAF']
baseline=np.array([3.4356653725,.779895619946,1.12531737764,71.6541808081,238.691717417,3.13897918824,.491233143898,8.0099152927e-05,1.2215282613,.605421283729,1.57183300608e-08,2.60311566113e-12,6.40912177176e-13,80,85])
lo=np.array([.15,.1,.2,5,70,1.5,.25,20e-6,.15,.15,2e-9,.15e-12,.1e-12,35,20])
hi=np.array([15,5,5,100,450,15,.75,500e-6,15,15,70e-9,5e-12,3e-12,300,150])
target=np.array([1.8e-3,70e-9,1e6,.5,.5,1e6,160000])
def test(z):
 pars=' '.join(f'{n}={v:.12g}' for n,v in zip(names,z))
 measures=[]
 for gain in [1,100]:
  p.write_text(f'''LM301 compensation fit
.include lm301_die_pass5_template.lib
VP VP 0 15
VN VN 0 -15
VIN P 0 DC 0 AC 1 PULSE(0 {5/gain} 10u 1n 1n 50u 150u)
XOA P N Y VP VN C1 C8 LM301_DIE {pars}
CF C1 C8 30p
RFB Y N {max(.001,10000*(gain-1))}
RG N 0 10k
RLOAD Y 0 10k
.options method=gear reltol=2e-5
.end
''')
  s.source(p);s.cmd('op')
  y=float(s.vec('v(y)')[0]);assert abs(y)<gain*.02,y
  cur=-float(s.vec('i(vp)')[0]);bias=abs(float(s.vec('i(vin)')[0]))
  s.cmd('ac dec 80 10 20meg');f=s.vec('frequency').real;v=20*np.log10(abs(s.vec('v(y)')));i=np.flatnonzero(v<=v[0]-3)[0];bw=float(np.exp(np.interp(v[0]-3,v[i-1:i+1][::-1],np.log(f[i-1:i+1])[::-1])))
  if gain==1:
   s.cmd('tran 50n 100u 0 50n');t=s.vec('time');y=s.vec('v(y)');assert t[-1]>.000099 and np.max(y)>4.9
   sr=[]
   for cond,sign in [((t>10e-6)&(t<60e-6),1),(t>60e-6,-1)]:
    ii=(y>1)&(y<4)&cond;assert sum(ii)>4
    sr.append(sign*float(np.polyfit(t[ii],y[ii],1)[0]/1e6))
   measures=[cur,bias,bw,*sr]
  else: measures.append(bw*gain)
 p.write_text(f"""LM301 large signal gain
.include lm301_die_pass5_template.lib
VP VP 0 15
VN VN 0 -15
VIN P 0 0
XOA P N Y VP VN C1 C8 LM301_DIE {pars}
CF C1 C8 30p
RFB Y N .001
RLOAD Y 0 2k
.options reltol=1e-6 abstol=1e-13
.end
""")
 s.source(p);s.cmd('dc vin -10 10 .5');x=s.vec('v-sweep');y=s.vec('v(y)');n=s.vec('v(n)');assert x[-1]>9.99 and np.min(np.diff(y))>-.1
 a=(y[-1]-y[0])/((x[-1]-n[-1])-(x[0]-n[0]));assert a>0;measures.append(a)
 return np.array(measures)
best=[1e10,None,None]
count=0
def objective(x):
 global count
 z=baseline*np.exp(x)
 try:
  m=test(z);e=np.log(m/target);score=float(np.linalg.norm(e))
  if score<best[0]:
   best[:]=score,z,m
   print(json.dumps(dict(eval=count,score=score,params=dict(zip(names,z)),measured=m.tolist())),flush=True)
 except Exception as exc:
  e=np.full(7,4.)
  print('failed',count,str(exc)[:80],flush=True)
 count+=1
 return np.r_[e,.012*x]
if __name__=='__main__':
 if len(sys.argv)>1:
  print(test(np.array([float(x) for x in sys.argv[1:]])));sys.exit()
 def jac(x):
  h=.015
  base=objective(x)
  columns=[]
  for j in range(len(x)):
   xx=x.copy();xx[j]+=h
   columns.append((objective(xx)-base)/h)
  return np.column_stack(columns)
 least_squares(objective,np.zeros(len(baseline)),jac=jac,bounds=(np.log(lo/baseline),np.log(hi/baseline)),max_nfev=30,ftol=.0001,gtol=.0001)
 print('FINAL',json.dumps(dict(params=dict(zip(names,best[1])),measured=best[2].tolist(),score=best[0])),flush=True)
