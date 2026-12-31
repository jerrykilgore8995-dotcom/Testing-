"""Continuation fixture: temporary shunts to validated operating-point voltages.
Shunts exactly zero conductance before audio measurement; not in model."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,re,json,sys
db=float(sys.argv[1]) if len(sys.argv)>1 else -16.
step=float(sys.argv[4]) if len(sys.argv)>4 else 20.
th=float(sys.argv[2]) if len(sys.argv)>2 else .5
rp=float(sys.argv[3]) if len(sys.argv)>3 else .999
s=Spice();base=Path('full_160_die_pass4_seeded.cir').read_text().replace('THPOS=.5 RATIOPOS=.75',f'THPOS={th} RATIOPOS={rp}')
amp=.775*10**(db/20)*np.sqrt(2)/2
# Derive clamp targets from a physical prior operating point at same knob positions.
old=base.replace('dbx208_die_pass4.cir','dbx208_die_candidate.cir')
oldp=Path(f'pass4_prior_{db:g}_{th:g}_{rp:g}_scratch.cir');oldp.write_text(old)
s.source(oldp);s.cmd('op')
seednodes=['vpv','oa6vp','oa6vn','iv','oa6drv','hotint','coldint','a3','rmsc','ctrl']
seed={n:float(s.vec('v('+n+')')[0]) for n in seednodes}
print('prior OP',seed,flush=True)
assert 7.4<seed['vpv']<7.6 and seed['oa6vp']>10 and seed['oa6vn']<-10

# Audio begins only after startup shunts are removed, with brief smooth input ramp.
base=base.replace('VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)\nVINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)',f'''VAUDIO AUDIO 0 SIN(0 {amp} 1000)
VEN ENV 0 PWL(0 0 .02 0 .021 1 .119999 1 .12 {10**(step/20)} .219999 {10**(step/20)} .22 1 .48 1)
BP INP0 0 V={{-v(AUDIO)*v(ENV)}}
BM INM0 0 V={{v(AUDIO)*v(ENV)}}''')
# Actual after 20ms: all seed paths electrically open. Only transient startup is assisted.
params='VHELP HELP 0 PWL(0 10 .002 10 .004 1 .006 .01 .010 .0001 .015 0 .48 0)\n'
for n,v in seed.items():params+=f'BH_{n} {n} 0 I={{v(HELP)*(v({n})-({v}))}}\n'
p=Path(f'full_160_pass4_timing_{db:g}_{step:g}_scratch.cir');p.write_text(base.replace('.options method=gear reltol=1e-5 abstol=1e-13','.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6 itl4=100').replace('.end\n',params+'.end\n'))
s.source(p);s.cmd('op')
print('assisted OP',[(n,float(s.vec('v('+n+')')[0])) for n in seed],flush=True)
assert 7.4<s.vec('v(vpv)')[0]<7.6 and s.vec('v(oa6vp)')[0]>10 and s.vec('v(oa6vn)')[0]<-10
s.cmd('tran 20u .48 .08 20u')
try:t=s.vec('time');assert t[-1]>.4799
except Exception:print(s.log[-20:],flush=True);raise
sel=t>.08
assert np.max(np.abs(s.vec('v(help)')[sel]))==0
for n,lo,hi in [('vpv',7.4,7.6),('oa6vp',10,20),('oa6vn',-20,-10)]:
 v=s.vec('v('+n+')')[sel];print(n,float(v.min()),float(v.max()),flush=True);assert min(v)>lo and max(v)<hi

# Measure gain reduction from synchronous carrier amplitude cycle by cycle.
ts=np.arange(.08,.48,20e-6);tc=ts.reshape(-1,50).mean(1)
y=np.interp(ts,t,s.vec('v(outplus)')-s.vec('v(outminus)')).reshape(-1,50)
x=2*np.pi*1000*ts.reshape(-1,50)
fund=2*np.hypot(np.mean(y*np.cos(x),axis=1),np.mean(y*np.sin(x),axis=1))
u=np.where((tc>.12)&(tc<.22),2*amp*10**(step/20),2*amp)
gain=20*np.log10(np.maximum(fund,1e-15)/u)
low=float(np.mean(gain[(tc>.1)&(tc<.12)]));high=float(np.mean(gain[(tc>.20)&(tc<.22)]));target=low+.63*(high-low)
idx=np.flatnonzero((tc>.12)&(tc<.22)&(gain<=target))
j=int(idx[0]) if len(idx) else 0
at=float(np.interp(target,gain[j-1:j+1][::-1],tc[j-1:j+1][::-1])-.12)*1000 if j else None
sel=(tc>.22)&(gain>high+.2*(low-high))&(gain<high+.7*(low-high))
release=float(np.polyfit(tc[sel],gain[sel],1)[0]) if np.sum(sel)>4 else None
print(json.dumps(dict(input_dBu=db,step_dB=step,threshold=th,ratio_pos=rp,pre_gain_db=low,settled_gain_db=high,gain_reduction_change_db=low-high,attack_ms=at,release_dB_s=release,stop=float(t[-1]))),flush=True)
