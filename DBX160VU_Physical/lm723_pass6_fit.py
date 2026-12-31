"""Fit only unknown integrated transistor geometry and process coefficients, retaining schematic values."""
from pathlib import Path
from ngspice_runner import Spice
from scipy.optimize import least_squares
import re,numpy as np,json
s=Spice();base=Path('lm723_pass6_test.cir').read_text().replace('R1 REF P 10k','R1 REF P .001').replace('R2 P 0 10k','R2 P 0 1e12').replace('R4 OUT 0 10k','R4 OUT 0 1e12')
lib=Path('lm723_pass6_fit_scratch.lib');src=Path('lm723_pass6.lib').read_text();p=Path('lm723_pass6_fit_scratch.cir')
base=base.replace('lm723_pass6.lib',str(lib))
def make(x):
 a19,a23,a24,xtbn,xtbp,tc,bf,vaf=x
 mod=re.sub(r'A19=[^ ]+',f'A19={a19}',src,count=1)
 mod=mod.replace('Q23 MID B23 E23 N723','Q23 MID B23 E23 N723 area='+str(a23)).replace('Q24 MID B24 E24 N723','Q24 MID B24 E24 N723 area='+str(a24))
 mod=re.sub(r'^(R\w+\s+\S+\s+\S+\s+\S+)$',r'\1 TC1='+str(tc),mod,flags=re.M)
 mod=mod.replace('BF=120 VAF=80',f'BF={bf} XTB={xtbn} VAF={vaf}').replace('BF=35 VAF=35',f'BF=35 XTB={xtbp} VAF=35')
 return mod
def measure(x):
 lib.write_text(make(x))
 vals=[]
 for v,t in [(24,0),(24,27),(24,70),(12,27),(40,27),(30,27)]:
  p.write_text(base.replace('VCC VP 0 24',f'VCC VP 0 {v}').replace('VC VC 0 24',f'VC VC 0 {v}').replace('.end\n',f'.temp {t}\n.end\n'));s.source(p);s.cmd('op')
  vals.append([float(s.vec('v(ref)')[0]),-float(s.vec('i(vcc)')[0]+s.vec('i(vc)')[0])])
 return np.array(vals)
def fun(x):
 try:
  m=measure(x);v=m[:,0]; y=np.array([(v[1]-7.15)/.02,(v[0]-v[1])/.015,(v[2]-v[1])/.015,(v[4]-v[3])/.006,(m[5,1]-.0023)/.0003])
  return np.r_[y, .015*(x-np.array([3,1,1,1,1,.001,120,80]))/np.array([3,1,1,2,2,.001,120,80])]
 except: return np.ones(13)*100
x=least_squares(fun,[3,1,1,1,1,.001,120,80],bounds=([1.5,.1,.1,-1,-1,0,60,40],[5,10,10,3,3,.003,250,250]),diff_step=.002,max_nfev=45,x_scale='jac')
m=measure(x.x)
print(json.dumps(dict(params=x.x.tolist(),results=m.tolist(),cost=x.cost)),flush=True)
Path('lm723_pass6_fitted.lib').write_text(make(x.x))
