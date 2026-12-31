from pathlib import Path
from ngspice_runner import Spice
import numpy as np,sys,os,re,json
os.chdir(Path(__file__).parent)
db,f,th,rp,dur=map(float,sys.argv[1:6])
s=Spice();deck=Path(os.getenv('DBX160_DECK','full_160_die_fit_seeded.cir')).read_text()
amp=.775*10**(db/20)*np.sqrt(2)/2
deck=deck.replace('SIN(0 -.614 1000)',f'SIN(0 {-amp} {f})').replace('SIN(0 .614 1000)',f'SIN(0 {amp} {f})')
lc=float(sys.argv[6]) if len(sys.argv)>6 else .5
mp=float(sys.argv[7]) if len(sys.argv)>7 else .5
for k,v in [('THPOS',th),('RATIOPOS',rp),('LEVELCAL',lc),('MAKEUPPOS',mp)]:
 deck=re.sub(r'\b'+k+r'=[\d.eE+-]+',k+'='+str(v),deck)
# all measured runs must start in valid physical bias
p=Path(f'die_bench_{db:g}_{f:g}_{th:g}_{rp:g}_{lc:g}_{mp:g}.cir');p.write_text(deck)
s.source(p);s.cmd('op')
op={n:float(s.vec('v('+n+')')[0]) for n in ['vp','vn','vpv','oa6vp','oa6vn']}
assert 7.4<op['vpv']<7.6 and op['oa6vp']>10 and op['oa6vn']<-10,op
print('OP',op,flush=True)
s.cmd(f'tran {1/f/100} {dur} {max(0,dur-12/f)} {1/f/100}')
t=s.vec('time')
assert t[-1]>=dur*.999,(t[-1],s.log[-5:])
ts=np.arange(dur-10/f,dur,1/f/300);tq=ts[t[0]<=ts]; assert len(tq)>2500
y=np.interp(tq,t,s.vec('v(outplus)')-s.vec('v(outminus)'))
# use weighted LS of native adaptive timestamps for final harmonics, not linear interpolation
i=t>dur-10/f;tt=t[i];x=2*np.pi*f*tt;w=np.sqrt(np.gradient(tt))
A=np.column_stack([np.ones(len(tt))]+[v for h in range(1,21) for v in [np.cos(h*x),np.sin(h*x)]])
y0=(s.vec('v(outplus)')-s.vec('v(outminus)'))[i]
b=np.linalg.lstsq(A*w[:,None],y0*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2])
print(json.dumps(dict(db=db,hz=f,threshold=th,ratio_pot=rp,level_cal=lc,makeup_pos=mp,stop=float(t[-1]),gain_dB=float(20*np.log10(h[0]/(2*amp))),output_dBu=float(20*np.log10(h[0]/np.sqrt(2)/.775)),THD_pct=float(100*np.linalg.norm(h[1:])/h[0]),K2_K20_pct=(100*h[1:]/h[0]).tolist(),ctrl_mean=float(np.mean(s.vec('v(ctrl)')[i])),rmsout_mean=float(np.mean(s.vec('v(rmsout)')[i])),level_mean=float(np.mean(s.vec('v(level)')[i])))),flush=True)
