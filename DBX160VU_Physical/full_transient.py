from pathlib import Path
from ngspice_runner import Spice
import numpy as np,sys,os,re,json
os.chdir(Path(__file__).parent)
db=float(sys.argv[1]); f=float(sys.argv[2]); th=float(sys.argv[3]); rp=float(sys.argv[4]); dur=float(sys.argv[5]); label=sys.argv[6] if len(sys.argv)>6 else 'x'
s=Spice();deck=Path('full_160.cir').read_text()
amp=.775*10**(db/20)*np.sqrt(2)/2
deck=deck.replace('SIN(0 -.614 1000)',f'SIN(0 {-amp} {f})').replace('SIN(0 .614 1000)',f'SIN(0 {amp} {f})').replace('THPOS=.5',f'THPOS={th}').replace('RATIOPOS=.75',f'RATIOPOS={rp}')
deck=deck.replace('reltol=1e-5 abstol=1e-13','reltol=1e-4 abstol=1e-12 vntol=1e-7')
p=Path('transient_'+label+'.cir');p.write_text(deck)
vs=['time','v(outplus)','v(outminus)','v(iv)','v(rmsout)','v(level)','v(drive)','v(ctrl)','v(rectout)','v(vpv)']
q=s.run(p,f'tran {1/f/120} {dur} {max(0,dur-6/f)} {1/f/120}',vs)
t=q['time'];assert t[-1]>=dur*.999,(t[-1],s.log[-10:])
sel=t>dur-5/f
tt=t[sel];w=np.sqrt(np.gradient(tt));x=2*np.pi*f*tt
A=np.column_stack([np.ones(len(tt))]+[v for h in range(1,21) for v in [np.cos(h*x),np.sin(h*x)]])
y=(q['v(outplus)']-q['v(outminus)'])[sel];b=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2])
print(json.dumps(dict(db=db,f=f,th=th,rp=rp,duration=float(t[-1]),out_dBu=float(20*np.log10(h[0]/np.sqrt(2)/.775)),gain_dB=float(20*np.log10(h[0]/(amp*2))),THD_pct=float(100*np.linalg.norm(h[1:])/h[0]),K2_pct=float(100*h[1]/h[0]),K3_pct=float(100*h[2]/h[0]),nodes={k:float(np.mean(q[k][sel])) for k in vs[3:]})),flush=True)
