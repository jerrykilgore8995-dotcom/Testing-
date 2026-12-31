"""Multi-condition LM723 reference process fit, original resistor values fixed.
This is an engineering parameter estimate, not a silicon extraction."""
from pathlib import Path
from ngspice_runner import Spice
from scipy.optimize import least_squares
import numpy as np,json,re
s=Spice();p=Path('lm723_pass7_fit_fixed_scratch.cir');lib=Path('lm723_pass7_fit_fixed_scratch.lib')
src=Path('lm723_pass6_fitted.lib').read_text()
keys=['A19','A21','Q3FR','JSTART','A23','A24','BN','BP','VN','VP','ZB2']
x0=np.array([2.9823276786,1,.5,.0003,9.078,9.99999,250,35,250,35,5.7])
lo=np.array([.7,.2,.15,40e-6,.5,.5,70,10,40,15,5.699999])
hi=np.array([12,8,.85,.0008,30,30,450,100,500,120,5.700001])
def model(x):
 a,b,fr,j,a23,a24,bn,bp,vn,vp,z=x
 m=src
 for k,y in [('A19',a),('A21',b),('Q3FR',fr),('JSTART',j),('ZB2',z)]:m=re.sub(r'\b'+k+r'=\S+',f'{k}={y}',m,count=1)
 m=re.sub(r'(Q23 .*area=)\S+',rf'\g<1>{a23}',m);m=re.sub(r'(Q24 .*area=)\S+',rf'\g<1>{a24}',m)
 m=re.sub(r'(.model N723 .*?BF=)\S+',rf'\g<1>{bn}',m);m=re.sub(r'(.model N723 .*?VAF=)\S+',rf'\g<1>{vn}',m)
 m=re.sub(r'(.model P723 .*?BF=)\S+',rf'\g<1>{bp}',m);m=re.sub(r'(.model P723 .*?VAF=)\S+',rf'\g<1>{vp}',m)
 return m
def bench(v=12,load=.001,temp=25,cap='1e-15',standby=False):
 p.write_text(f'''LM723 Figure 4 qualification
.include {lib}
VCC VP 0 DC {v} AC 1
XREG VP VP 0 REF P N COMP OUT OUT OUT LM723_P6
R1 REF P {'.001' if standby else '2.15k'}
R2 P 0 {'1e12' if standby else '4.99k'}
R3 OUT N {'1e-3' if standby else '1.502591k'}
C1 COMP N 100p
CREF P 0 {cap}
ILOAD OUT 0 {load}
.temp {temp}
.options reltol=1e-5 abstol=1e-13
.end
''');s.source(p);s.cmd('op')
 return [float(s.vec('v(ref)')[0]),float(s.vec('v(out)')[0]),-float(s.vec('i(vcc)')[0])]
def test(x):
 lib.write_text(model(x))
 r0=bench();r15=bench(15);r40=bench(40);rl=bench(load=.05);st=bench(30,0,standby=True);c0=bench(24,.001,0);c70=bench(24,.001,70)
 ns=[];ps=[]
 for cap in ['1e-15','5u']:
  bench(cap=cap);s.cmd('ac dec 20 50 10000');f=s.vec('frequency').real;v=s.vec('v(out)');ps.append(float(-20*np.log10(abs(v[np.argmin(abs(f-120))]))));s.cmd('noise v(out) vcc dec 20 100 10000');ns.append(float(s.vec('onoise_total')[0]))
 return np.array([r0[0],r0[1],r15[1]-r0[1],r40[1]-r0[1],rl[1]-r0[1],st[2],c0[0]-c70[0],*ns,*ps])
best=[1e9,None,None];target=np.array([7.15,5,0,0,0,.0017,0,86e-6,2.5e-6,74,86]);scale=np.array([.02,.015,.001,.005,.007,.0005,.012,20e-6,1e-6,5,5])
def objective(z):
 x=x0*np.exp(z)
 try:
  m=test(x);e=(m-target)/scale;score=float(np.linalg.norm(e))
  if score<best[0]:
   best[:]=[score,x,m];print(json.dumps(dict(score=score,params=dict(zip(keys,x)),measured=m.tolist())),flush=True)
 except: e=np.full(11,50.)
 return np.r_[e,.1*z]
if __name__=='__main__':
 least_squares(objective,np.zeros(len(x0)),bounds=(np.log(lo/x0),np.log(hi/x0)),diff_step=.01,max_nfev=30,x_scale='jac')
 if best[1] is not None:Path('lm723_pass7_fixed_candidate.lib').write_text(model(best[1]));print('FINAL',json.dumps(dict(score=best[0],params=dict(zip(keys,best[1])),measured=best[2].tolist())),flush=True)
