"""Energy/current-conserving coupled rail continuation. During k=1 the four
voltage/current controlled-source pairs impose exactly the same terminal
voltage and opposite terminal currents as a wire. Before k=1 they assist
initial state only; no measurements accepted until all assists are zero."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,re,json,sys,os
db=float(sys.argv[1]) if len(sys.argv)>1 else 4.
f=float(sys.argv[2]) if len(sys.argv)>2 else 1000.
mode=sys.argv[3] if len(sys.argv)>3 else 'die'
dur=float(os.getenv("DBX160_DUR",".48"))
step=float(sys.argv[4]) if len(sys.argv)>4 else 20.
start=.14; end=.25
th=float(os.getenv('DBX160_TH','.5'));rp=float(os.getenv('DBX160_RATIO','.001'));mu=float(os.getenv('DBX160_MAKEUP','.5'));trim=float(os.getenv('DBX160_TRIM','38300'));sym=float(os.getenv('DBX160_RMSYM','.5'))
s=Spice()
base=Path('full_160_die_pass4_seeded.cir').read_text().replace('THPOS=.5 RATIOPOS=.75',f'THPOS={th} RATIOPOS={rp}').replace('MAKEUPPOS=.5',f'MAKEUPPOS={mu}').replace('TRIM=8133.748466',f'TRIM={trim}').replace('RMSYM=.5',f'RMSYM={sym}').replace('LEVELCAL=.5','LEVELCAL=.2001').replace('RATIOCAL=.7','RATIOCAL=.2123')
# Valid pass 2 initialization; the detector itself is the pass5 transistor candidate.
s.source('full_160_die_fit_seeded.cir');s.cmd('op')
nodes=['mutehold','mutetimer','muteg','vpv','oa6vp','oa6vn','iv','oa6drv','hotint','coldint','a3','rmsc','ctrl']
seed={n:float(s.vec('v('+n+')')[0]) for n in nodes}
assert 7.4<seed['vpv']<7.6 and seed['oa6vp']>10 and seed['oa6vn']<-10
base=base.replace('dbx208_die_pass4.cir','dbx208_pass8_stray_candidate.cir')
if os.getenv('DBX160_MU_RAMP'):
 base=base.replace(f'MAKEUPPOS={mu}','MAKEUPPOS=.999')
 base=base.replace('R80A VN MAKEUP {max(1,20000*MAKEUPPOS)}\nR80B MAKEUP VP {max(1,20000*(1-MAKEUPPOS))}',f'VMUP MU 0 PWL(0 .999 .095 .999 .12 {mu} {dur} {mu})\nB80A VN MAKEUP I={{v(VN,MAKEUP)/max(1,20000*v(MU))}}\nB80B MAKEUP VP I={{v(MAKEUP,VP)/max(1,20000*(1-v(MU)))}}')
if mode in ['die','dieseed']:base=base.replace('output_160.inc','output_160_pass6.inc')
elif mode=='macro':base=base.replace('output_160.inc','output_160_pass5.inc')
raw=Path('supply_160_pass7.inc').read_text()
for n in ['VP24','VN24','VP','VN']:raw=re.sub(r'(?<![a-zA-Z0-9_])'+n+r'(?![a-zA-Z0-9_])','S_'+n,raw)
k='VCOUP K 0 PWL(0 0 .035 0 .085 1 '+str(dur)+' 1)\n'
for n,v,i in [('VP',15,.0500567),('VN',-15,-.0291625),('VP24',24,.0067119),('VN24',-24,-.0046554)]:
 k+=f'BR_{n} {n} 0 V={{(1-v(K))*({v})+v(K)*v(S_{n})}}\n'
 k+=f'BL_{n} S_{n} 0 I={{(1-v(K))*({i})-v(K)*i(BR_{n})}}\n'
base=base.replace('.include board_rails_fixture.inc',raw+'\n'+k)
amp=.775*10**(db/20)*np.sqrt(2)/2
base=base.replace('VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)\nVINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)',f'''VAUDIO AUDIO 0 SIN(0 {amp} {f})
VEN ENV 0 PWL(0 0 .020 0 .022 1 {start-1e-6} 1 {start} {10**(step/20)} {end-1e-6} {10**(step/20)} {end} 1 {dur} 1)
BP INP0 0 V={{-v(AUDIO)*v(ENV)}}
BM INM0 0 V={{v(AUDIO)*v(ENV)}}''')
params='VHELP HELP 0 PWL(0 10 .002 10 .004 1 .006 .01 .010 .0001 .015 0 '+str(dur)+' 0)\n'
if mode=='dieseed':
 # Supply starts separately at its measured loaded OP; seed rails only while k=0.
 s.source('supply_loaded_pass6.cir');s.cmd('op')
 for n in ['vp','vn','vp24','vn24','pbase','nbase','err723','out723','sense723','fb723','ref723f','oa1drv','x723.bias','x723.b9','x723.cb2','x723.tail','ref723','x723.b5','x723.c21','x723.c22','x723.z5','x723.z6']:
  v=float(s.vec(f'v({n})')[0]);target='s_'+n if n in ['vp','vn','vp24','vn24'] else n
  params+=f'BH_ps_{n.replace(chr(46),chr(95))} {target} 0 I={{v(HELP)*0.1*(v({target})-({v}))}}\n'
for n,v in seed.items():params+=f'BH_{n} {n} 0 I={{v(HELP)*(v({n})-({v}))}}\n'
p=Path(f'full_160_pass9_timing_{step:g}_{db:g}_{th:g}_{rp:g}_scratch.cir')
p.write_text(base.replace('.options method=gear reltol=1e-5 abstol=1e-13','.options method=gear reltol=3e-4 abstol=1e-11 vntol=1e-5 itl4=100').replace('.end\n',params+'.end\n'))
s.source(p);s.cmd('op');print('assisted OP',[(n,float(s.vec('v('+n+')')[0])) for n in nodes+['s_vp','s_vn','muteg','mutetimer']],flush=True)

s.cmd('save v(outplus) v(outminus) v(k) v(help) v(vp) v(vn) v(oa6vp) v(oa6vn) v(muteg) v(ctrl) v(rmsout)')
s.cmd(f'tran {min(25e-6,1/f/40)} {dur} .12 {min(25e-6,1/f/40)}')
t=s.vec('time');assert t[-1]>dur*.999
sel=t>.12
assert max(abs(s.vec('v(k)')[sel]-1))<1e-9 and max(abs(s.vec('v(help)')[sel]))<1e-12
ranges={n:[float(min(s.vec('v('+n+')')[sel])),float(max(s.vec('v('+n+')')[sel]))] for n in ['vp','vn','oa6vp','oa6vn','muteg']}
assert ranges['vp'][0]>14.8 and ranges['vn'][1]<-14.8 and ranges['oa6vp'][0]>10 and ranges['oa6vn'][1]<-10 and ranges['muteg'][1]<-5
ts=.12+np.arange(int(round((dur-.12)*f))*50)/(f*50);tc=ts.reshape(-1,50).mean(1)
y=np.interp(ts,t,s.vec('v(outplus)')-s.vec('v(outminus)')).reshape(-1,50)
x=2*np.pi*f*ts.reshape(-1,50)
fund=2*np.hypot(np.mean(y*np.cos(x),axis=1),np.mean(y*np.sin(x),axis=1))
u=np.where((tc>start)&(tc<end),2*amp*10**(step/20),2*amp)
gain=20*np.log10(np.maximum(fund,1e-15)/u)
low=float(np.mean(gain[(tc>start-.025)&(tc<start)])); high=float(np.mean(gain[(tc>end-.035)&(tc<end)]))
target=low+.63*(high-low);idx=np.flatnonzero((tc>start)&(tc<end)&(gain<=target));j=int(idx[0]) if len(idx) else 0
at=float(np.interp(target,gain[j-1:j+1][::-1],tc[j-1:j+1][::-1])-start)*1000 if j else None
sel=(tc>end)&(gain>high+.2*(low-high))&(gain<high+.7*(low-high))
release=float(np.polyfit(tc[sel],gain[sel],1)[0]) if np.sum(sel)>4 else None
print(json.dumps(dict(step_dB=step,base_input_dBu=db,hz=f,low_gain_dB=low,high_gain_dB=high,GR_change=low-high,attack_63pct_ms=at,release_dB_s=release,rails=ranges,stop=float(t[-1]))),flush=True)
np.savez(f'pass9_timing_{step:g}.npz',t=tc,gain=gain,fund=fund)
