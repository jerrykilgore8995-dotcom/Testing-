"""Exact small-signal gate network diagnostic, not an audio compressor model.
C1/R6/R7 are unchanged. CV is the measured 50ms exponential, held high
for one second. C6 couples d(CV)/dt to the gate. Ciss includes both reverse
junctions with drain/source AC ground for the slow mean-voltage analysis.
The reverse leakage conductance is a deliberately generous linearized
upper-bound, 1nA/1V; a reverse saturation current is mostly constant, with
much less differential conductance in practice.
"""
import itertools,json
import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq
from pathlib import Path
R6=R7=2.2e6;C1=.15e-6;C6=6.8e-12;TAU=.050;HOLD=1.
def response(ciss,g):
 Cg=ciss+C6
 A=np.array([[-1/(R6*C1),1/(R6*C1)],[1/(R6*Cg),-(1/R6+1/R7+g)/Cg]])
 B=np.array([0.,1/(R7*Cg)])
 final=-np.linalg.solve(A,B)
 # CV rising edge causes a capacitive kick through C6; exact step.
 initial=np.array([0.,C6/Cg])
 high=final+expm(A*HOLD)@(initial-final)
 M=np.zeros((3,3));M[:2,:2]=A;M[:2,2]=B;M[1,2]-=C6/(Cg*TAU);M[2,2]=-1/TAU
 x=np.r_[high,1.]
 def v(t):return (expm(M*t)@x)[1]/high[1]
 t=brentq(lambda t:v(t)-np.exp(-1),.001,3.)
 return dict(ciss_pf=ciss*1e12,gate_conductance_nS=g*1e9,gate_t63_ms=t*1e3,cv_t63_ms=TAU*1e3,t_ratio=t/TAU)
if __name__=='__main__':
 rows=[response(c*1e-12,g) for c,g in itertools.product([0,4,4.5,5,5.5,6,7],[0,1e-13,1e-12,1e-11,1e-10,1e-9])]
 stress=[response(5e-12,g) for g in [1e-8,1e-7,1e-6,1e-5,1e-4]]
 out=Path(__file__).resolve().parents[1]/'results'/'hairball_gate_sweep';out.mkdir(exist_ok=True)
 (out/'gate_pole_screen.json').write_text(json.dumps(dict(rows=rows,unphysical_stress=stress),indent=2))
 print('admissible/ideal t63 range',min(x['gate_t63_ms'] for x in rows),max(x['gate_t63_ms'] for x in rows))
 print('stress',stress)
