"""Check the native-export connectivity against the 125–216 factory netlist.
Capacitor charge models and intrinsic junction caps are not conflated.
"""
import re,json,math
import numpy as np
from pathlib import Path
from build_closed_loop import P,SP
h=(P/'realtime'/'netlist_generated.hpp').read_text()
names=re.search(r'static const char\* names\[N\]=\{([^}]+)\}',h)[1]
names=re.findall(r'"([^"]+)"',names)
dev=[]
for kind,ns,ps in re.findall(r'\{Kind::(\w+),\{([^}]+)\},\{([^}]+)\}\}',h):
    ns=[int(x) for x in ns.split(',')]
    ps=[float(x) for x in ps.split(',')]
    dev.append((kind,[names[i] for i in ns],ps))
gate='XGR.GATE'
cv='CV'
gate_devices=[dict(kind=k,nodes=n,parameters=p) for k,n,p in dev if gate in n]
cv_devices=[dict(kind=k,nodes=n,parameters=p) for k,n,p in dev if cv in n]
def has(k,a,b,v):
    return any(kk==k and set(nn[:2])=={a,b} and math.isclose(pp[0],v,rel_tol=1e-6) for kk,nn,pp in dev)
assert has('R','XGR.C1B',gate,2.2e6),'R6 missing'
assert has('R',gate,cv,2.2e6),'R7 missing'
assert has('C',gate,cv,6.8e-12),'external C6 missing'
assert has('C','XGR.C1I','XGR.C1B',.15e-6),'C1 must be drain coupling via ESR and R6'
assert has('C','XGR.C22I','0',.22e-6),'C22 storage must be CV-to-ground via ESR'
assert has('R',cv,'XMETER.GM',3.9e6),'R65 meter load missing'
assert not any(k in ('D','E','G','V','ACV') for k,n,p in dev if gate in n),'unexpected isolation device directly at gate'
assert not any(k in ('C','CQ') and p[0]>1e-10 for k,n,p in dev if gate in n),'unexpected large cap at gate'
j=next(p for k,n,p in dev if k=='J' and gate in n)
assert abs(j[5]-3.58e-12)<1e-15 and abs(j[6]-3.58e-12)<1e-15 and abs(j[7]-3.99)<1e-9
def poles(r):
    c22=.22e-6;c1=.15e-6;rg=4.4e6
    m=np.array([[-(1/r+1/rg)/c22,1/(rg*c22)],[1/(rg*c1),-1/(rg*c1)]])
    return sorted(float(-1/x) for x in np.linalg.eigvals(m))
fast=1/(1/5e6+1/270e3)
res=dict(gate_devices=gate_devices,cv_devices=cv_devices,fast_release_equivalent_ohm=fast,nominal_cv_rc_fast_ms=fast*.22e-6*1000,nominal_cv_rc_slow_ms=5e6*.22e-6*1000,linearized_compensation_poles_fast_s=poles(fast),linearized_compensation_poles_slow_s=poles(5e6),isolated_gate_rc_us=2.2e6*5.84e-12*1e6,checked='R6,R7,C6,C1,C22,R65, intrinsic junction C; no diode/ideal driver directly at gate; C1 is a separate coupling node.')
(P/'results'/'factory125_topology_audit.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps(res,indent=2))
