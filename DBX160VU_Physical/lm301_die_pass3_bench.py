from ngspice_runner import Spice
from pathlib import Path
import numpy as np,sys,math
s=Spice();p=Path('lm301_die_pass3_scratch.cir')
params=' '.join(sys.argv[1:])
p.write_text(f'''LM301A die follower
.include lm301_die_pass3.lib
VP VP 0 15
VN VN 0 -15
VIN P 0 DC 0 AC 1 PULSE(0 5 10u 1n 1n 100u 200u)
XOA P N Y VP VN C1 C8 LM301_DIE {params}
CF C1 C8 30p
RFB Y N 1m
RLOAD Y 0 10k
.options method=gear reltol=1e-5
.end
''')
s.source(p);s.cmd('op')
for n in ['v(y)','v(c1)','v(c8)','v(xoa.bias)','v(xoa.bal)','v(xoa.tail)','v(xoa.e5)','v(xoa.b19)','v(xoa.b21)','v(xoa.b22)','v(xoa.top)','v(xoa.b13)','i(vin)','i(vp)','i(vn)']:
 try:print(n,s.vec(n)[0],flush=True)
 except:pass
s.cmd('ac dec 80 10 20meg')
f=s.vec('frequency').real;z=s.vec('v(y)');print('gain',20*np.log10(abs(z[0])),'BW',f[np.argmin(abs(20*np.log10(abs(z))+3))],'peak',20*np.log10(abs(z).max()),flush=True)
s.cmd('tran 50n 50u 0 50n')
t=s.vec('time');z=s.vec('v(y)');sel=(z>1)&(z<4)&(t>10e-6)
print('stop',t[-1],'out',z[-1],'slew',np.polyfit(t[sel],z[sel],1)[0]/1e6 if sum(sel)>4 else None,flush=True)
print(s.log[-5:])
