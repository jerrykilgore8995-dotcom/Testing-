"""Continuation fixture: temporary shunts to validated operating-point voltages.
Shunts exactly zero conductance before audio measurement; not in model."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,re,json,sys,os
db=float(sys.argv[1]) if len(sys.argv)>1 else 4.
th=float(sys.argv[2]) if len(sys.argv)>2 else .999
rp=float(sys.argv[3]) if len(sys.argv)>3 else .001
f=float(sys.argv[4]) if len(sys.argv)>4 else 1000.
lc=float(sys.argv[5]) if len(sys.argv)>5 else .5
rc=float(sys.argv[6]) if len(sys.argv)>6 else .7
duration=float(os.getenv("DBX160_DUR",str(.18 if f<=100 else .08)))
s=Spice();base=Path('full_160_die_pass4_seeded.cir').read_text().replace('dbx208_die_pass4.cir','dbx208_die_pass5.cir').replace('THPOS=.5 RATIOPOS=.75',f'THPOS={th} RATIOPOS={rp}').replace('LEVELCAL=.5',f'LEVELCAL={lc}').replace('RATIOCAL=.7',f'RATIOCAL={rc}')
amp=.775*10**(db/20)*np.sqrt(2)/2
# Derive clamp targets from a physical prior operating point at same knob positions.
old=base.replace('dbx208_die_pass5.cir','dbx208_die_candidate.cir')
oldp=Path(f'pass4_prior_{db:g}_{th:g}_{rp:g}_scratch.cir');oldp.write_text(old)
s.source(oldp);s.cmd('op')
if not (7.4<s.vec('v(vpv)')[0]<7.6 and s.vec('v(oa6vp)')[0]>10 and s.vec('v(oa6vn)')[0]<-10):
 oldp.write_text(Path('full_160_die_fit_seeded.cir').read_text())
 s.source(oldp);s.cmd('op')
 print('Used known good prior default seed, not same knobs',flush=True)

seednodes=['vpv','oa6vp','oa6vn','iv','oa6drv','hotint','coldint','a3','rmsc','ctrl']
seed={n:float(s.vec('v('+n+')')[0]) for n in seednodes}
print('prior OP',seed,flush=True)
assert 7.4<seed['vpv']<7.6 and seed['oa6vp']>10 and seed['oa6vn']<-10

# Audio begins only after startup shunts are removed, with brief smooth input ramp.
base=base.replace('VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)\nVINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)',f'''VAUDIO AUDIO 0 SIN(0 {amp} {f})
VEN ENV 0 PWL(0 0 .02 0 .021 1 {duration} 1)
BP INP0 0 V={{-v(AUDIO)*v(ENV)}}
BM INM0 0 V={{v(AUDIO)*v(ENV)}}''')
# Actual after 20ms: all seed paths electrically open. Only transient startup is assisted.
params='VHELP HELP 0 PWL(0 10 .002 10 .004 1 .006 .01 .010 .0001 .015 0 '+str(duration)+' 0)\n'
for n,v in seed.items():params+=f'BH_{n} {n} 0 I={{v(HELP)*(v({n})-({v}))}}\n'
p=Path(f'full_160_pass5_homotopy_{db:g}_{th:g}_{rp:g}_{f:g}_{lc:g}_{rc:g}_scratch.cir');p.write_text(base.replace('.options method=gear reltol=1e-5 abstol=1e-13',f'.options method=gear reltol={os.getenv("DBX160_RELTOL","1e-4")} abstol={os.getenv("DBX160_ABSTOL","1e-12")} vntol={os.getenv("DBX160_VNTOL","1e-6")} itl4=100').replace('.end\n',params+'.end\n'))
s.source(p);s.cmd('op')
print('assisted OP',[(n,float(s.vec('v('+n+')')[0])) for n in seed],flush=True)
assert 7.4<s.vec('v(vpv)')[0]<7.6 and s.vec('v(oa6vp)')[0]>10 and s.vec('v(oa6vn)')[0]<-10
s.cmd(f'tran {min(1/f/100,20e-6)} {duration} {duration-max(12/f,.03)} {min(1/f/100,20e-6)}')
try:t=s.vec('time');assert t[-1]>duration*.999
except Exception:print(s.log[-20:],flush=True);raise
sel=t>duration-max(10/f,.02)
assert np.max(np.abs(s.vec('v(help)')[sel]))==0
for n,lo,hi in [('vpv',7.4,7.6),('oa6vp',10,20),('oa6vn',-20,-10)]:
 v=s.vec('v('+n+')')[sel];print(n,float(v.min()),float(v.max()),flush=True);assert min(v)>lo and max(v)<hi
y=(s.vec('v(outplus)')-s.vec('v(outminus)'))[sel];tt=t[sel];x=2*np.pi*f*tt;w=np.sqrt(np.gradient(tt))
A=np.column_stack([np.ones(len(x))]+[v for k in range(1,21) for v in [np.cos(k*x),np.sin(k*x)]]);a=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0];h=np.hypot(a[1::2],a[2::2])
def weighted(n,index):
    x=t[index];v=s.vec('v('+n+')')[index]
    return float(np.trapezoid(v,x)/(x[-1]-x[0]))
sel_early=sel&(t<duration-max(10/f,.02)/2)
sel_late=sel&(t>=duration-max(10/f,.02)/2)
print(json.dumps(dict(input_dBu=db,threshold=th,ratio_pos=rp,hz=f,level_cal=lc,ratio_cal=rc,stop=float(t[-1]),output_dBu=float(20*np.log10(h[0]/np.sqrt(2)/.775)),THD_pct=float(100*np.linalg.norm(h[1:])/h[0]),K2_K20_pct=(100*h[1:]/h[0]).tolist(),rmsout_mean=float(np.mean(s.vec('v(rmsout)')[sel])),level_mean=float(np.mean(s.vec('v(level)')[sel])),level_mean_weighted=weighted('level',sel),rmsout_mean_weighted=weighted('rmsout',sel),rmsout_drift_mV=1000*(weighted('rmsout',sel_late)-weighted('rmsout',sel_early)))),flush=True)
