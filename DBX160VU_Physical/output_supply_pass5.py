from ngspice_runner import Spice
import numpy as np,json
s=Spice();s.source('output_supply_pass5.cir');s.cmd('op')
nodes=['vp','vn','vp24','vn24','oa6vp','oa6vn','muteg','mutetimer','muteb','mutehold','muterect','hotint','outplus','outminus','oa6drv']
print('OP',[(n,float(s.vec('v('+n+')')[0])) for n in nodes],flush=True)
s.cmd('tran 10u 1.5 0 10u')
t=s.vec('time');assert t[-1]>1.499
for t0,t1 in [(0,.05),(.1,.15),(.3,.35),(.7,.75),(1.45,1.5)]:
 sel=(t>=t0)&(t<=t1)
 print(json.dumps(dict(window=[t0,t1],values={n:[float(s.vec(f'v({n})')[sel].min()),float(s.vec(f'v({n})')[sel].max())] for n in nodes})),flush=True)
