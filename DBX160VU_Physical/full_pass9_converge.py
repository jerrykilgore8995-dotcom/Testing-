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
dur=float(os.getenv('DBX160_DUR','.18'))
th=float(os.getenv('DBX160_TH','.999'));rp=float(os.getenv('DBX160_RATIO','.001'));mu=float(os.getenv('DBX160_MAKEUP','.5'));trim=float(os.getenv('DBX160_TRIM','38300'));sym=float(os.getenv('DBX160_RMSYM','.5'));vcasym=float(os.getenv('DBX160_VCASYM','.5086'))
s=Spice()
base=Path('full_160_die_pass4_seeded.cir').read_text().replace('THPOS=.5 RATIOPOS=.75',f'THPOS={th} RATIOPOS={rp}').replace('MAKEUPPOS=.5',f'MAKEUPPOS={mu}').replace('TRIM=8133.748466',f'TRIM={trim}').replace('RMSYM=.5',f'RMSYM={sym}').replace('VCASYM=.5086',f'VCASYM={vcasym}').replace('LEVELCAL=.5','LEVELCAL=.2001').replace('RATIOCAL=.7','RATIOCAL=.2123')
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
VEN ENV 0 PWL(0 0 .020 0 .022 1 {dur} 1)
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
p=Path(f'full_160_pass9_converge_{mode}_{db:g}_{f:g}_{th:g}_{rp:g}_{mu:g}_{trim:g}_{sym:g}_{vcasym:g}_scratch.cir')
p.write_text(base.replace('.options method=gear reltol=1e-5 abstol=1e-13','.options method=gear reltol=3e-5 abstol=3e-13 vntol=3e-7 itl4=150').replace('.end\n',params+'.end\n'))
s.source(p);s.cmd('op');print('assisted OP',[(n,float(s.vec('v('+n+')')[0])) for n in nodes+['s_vp','s_vn','muteg','mutetimer']],flush=True)
s.cmd(f'tran {min(1/f/150,10e-6)} {dur} {max(0,dur-.05)} {min(1/f/150,10e-6)}')
t=s.vec('time');assert t[-1]>dur*.999
sel=t>dur-max(10/f,.02)
errk=float(max(abs(s.vec('v(k)')[sel]-1)));errhelp=float(max(abs(s.vec('v(help)')[sel])));print('continuation residuals',errk,errhelp,flush=True);assert errk<1e-9 and errhelp<1e-12
vs={n:[float(s.vec(f'v({n})')[sel].min()),float(s.vec(f'v({n})')[sel].max())] for n in ['vp','vn','vp24','vn24','oa6vp','oa6vn','muteg','mutetimer','vpv','hotint','outplus','outminus','ref723','s_vp','s_vn']}
print('rail windows',json.dumps(vs),flush=True)
assert min(vs['vp'])>14.8 and max(vs['vp'])<15.2 and max(vs['vn'])<-14.8 and min(vs['vn'])>-15.2
assert min(vs['oa6vp'])>10 and max(vs['oa6vn'])<-10 and max(vs['muteg'])<-5
y=(s.vec('v(outplus)')-s.vec('v(outminus)'))[sel];tt=t[sel];x=2*np.pi*f*tt;w=np.sqrt(np.gradient(tt))
A=np.column_stack([np.ones(len(x))]+[v for k in range(1,21) for v in [np.cos(k*x),np.sin(k*x)]]);a=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0];h=np.hypot(a[1::2],a[2::2])
print(json.dumps(dict(mode=mode,threshold=th,ratio_pos=rp,makeup_pos=mu,trim=trim,sym=sym,vcasym=vcasym,input_dBu=db,hz=f,stop=float(t[-1]),output_dBu=float(20*np.log10(h[0]/np.sqrt(2)/.775)),THD_pct=float(100*np.linalg.norm(h[1:])/h[0]),K2_K20_pct=(100*h[1:]/h[0]).tolist(),rails=vs)),flush=True)
