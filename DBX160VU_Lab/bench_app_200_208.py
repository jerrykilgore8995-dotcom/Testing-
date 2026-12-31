from pathlib import Path
import numpy as np, json, math, re
from scipy.optimize import minimize_scalar, brentq
exec(Path('E26E27/tests/audit_matched_202c.py').read_text().split('with concurrent.futures.ThreadPoolExecutor(max_workers=2)')[0])
out=root/'audit200';out.mkdir(exist_ok=True)
lab=root/'DBX160VU_Lab'
mods='\n'.join([model(bjt,'BC109C','D200N'),model(bjt,'BC179B','D200P'),model(bjt,'BC550B','D208Q'),'.MODEL J200 NJF(VTO=-.5102 BETA=840u LAMBDA=1.167m RD=1 RS=1 CGS=2.083p CGD=2p PB=.5 IS=114.5f)','.MODEL D200D D(Is=0.1p Rs=16 CJO=2p Tt=12n Bv=100 Ibv=0.1p)'])
(out/'corrected_models.cir').write_text(mods)
cnt=0
def go(base,cmd,vec=None):
 global cnt
 cnt+=1
 return run('corrected'+str(cnt),base,cmd,vec)
def pr(k,v):print(k,json.dumps(v),flush=True)
def d200(cv=0,p=.5,r1=16429.56,a=0,f=1000,ac='in',r2=2200,r13=2200):
 return f'''160VU 200 VCA application stage
.include "{lab/'dbx200.cir'}"
.include "{out/'corrected_models.cir'}"
.options reltol=1e-7 abstol=1e-14 vntol=1e-9 method=gear
.temp 27
VP VP 0 7.5
VN VN 0 -15
VTP TP 0 15
VDRV DRV 0 DC {cv} AC {int(ac=='cv')}
R48 DRV CTRL 200
R30 CTRL 0 200
RPT TP W {max(.001,50000*(1-p))}
RPB W VN {max(.001,50000*p)}
R28 W PO 300k
R25 PO 0 22
VIN SRC 0 AC {int(ac=='in')} SIN(0 {a} {f})
C12 SRC RS .47u
R26 RS IN 100k
* Current-to-voltage conversion with original 100k/22p feedback.
* Finite-bandwidth TL082 approximation: 3MHz GBW, 200k open-loop gain.
EERR ERR 0 0 OUT 200k
RDOM ERR AMP 1k
CDOM AMP 0 10.61u
EOUT O 0 AMP 0 1
RFB O OUT 100k
CFB O OUT 22p
X1 IN OUT CTRL PO 0 CTRL VP VN 0 DBX200 RS1={r1} RS2={r2} RS13={r13}
'''
def op(p=.5,r1=16429.56):
 return go(d200(p=p,r1=r1),'op','v(in) v(o) v(ctrl) i(vp) i(vn)')[0,1:]
r1=brentq(lambda r:op(r1=r)[0],1000,500000)
pr('APP_R1',r1)
def harm(targ,p,a,f=1000,r2=2200,r13=2200):
 cv=targ*.00596136
 q=go(d200(cv,p,r1,a,f,r2=r2,r13=r13),f'tran {1/f/400} {30/f} {20/f} {1/f/400}','v(o)')
 t=q[:,0];w=np.sqrt(np.gradient(t));x=2*np.pi*f*t
 X=np.column_stack([np.ones(len(t))]+[z for k in range(1,21) for z in (np.cos(k*x),np.sin(k*x))]);b=np.linalg.lstsq(X*w[:,None],q[:,1]*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2]);rr=h[1:]/h[0]
 return dict(target=targ,p=float(p),dBu=float(20*np.log10(a/np.sqrt(2)/.775)),freq=f,gain_dB=float(20*np.log10(h[0]/a)),THD_pct=float(100*np.linalg.norm(rr)),K2_pct=float(100*rr[0]),K3_pct=float(100*rr[1]),K2_K20_dBc=(20*np.log10(np.maximum(rr,1e-30))).tolist())
# At +4 dBu output, 100 Hz, fixed unity (isolated VCA, not compressor).
# Trim wiper by K2 amplitude. Factory complete compressor trim also includes detector.
aa=.775*10**(4/20)*2**.5
before=harm(0,.5,aa,100);pr('APP_BEFORE',before)
fit=minimize_scalar(lambda p:harm(0,p,aa,100)['K2_pct'],bounds=(.001,.999),method='bounded',options={'xatol':1e-6})
p=fit.x;pr('APP_TRIM',harm(0,p,aa,100));pr('APP_OP',op(p,r1).tolist())
for g in [-20,0,20]:
 for db in [-18,-4,4,12,18]:
  if db+g>20:continue
  pr('APP_THD',harm(g,p,.775*10**(db/20)*2**.5))
for g in [-80,-40,-20,0,20]:
 a=go(d200(g*.00596136,p,r1),'ac dec 40 20 20000','v(o) v(ctrl)');z=a[:,1]+1j*a[:,2];z0=interp(a[:,0],z,1000)
 pr('APP_FR',dict(target=g,gain_dB=20*np.log10(abs(z0)),FR20_20k_dB=float(np.max(abs(20*np.log10(abs(z/z0))))),phase20k=float(np.angle(z[-1]/z0,deg=True))))
def d208(a=0,f=1000,trim=30000,cap=22e-6,signal=None,sym=0):
 return f'''208 RMS detector with 160VU application
.include "{lab/'dbx208.cir'}"
.include "{out/'corrected_models.cir'}"
.options reltol=1e-5 abstol=1e-13 vntol=1e-8 method=gear
.temp 27
VP VP 0 15
VN VN 0 -15
{signal or f'VIN SRC 0 SIN(0 {a} {f})'}
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {trim}
VSYM ST 0 {sym}
R37 ST SYM 1.5meg
C15 CAP 0 {cap}
X1 IN OUT CAP TRIM SYM VP VN 0 DBX208
'''
def rmsrun(a,trim=30000,f=1000,dur=.25,sym=0):
 q=go(d208(a,f,trim,sym=sym),f'tran 10u {dur} {dur-.02} 10u','v(out) v(cap) v(x1.log) v(in)')
 if q[-1,0]<dur-.00001:raise RuntimeError('incomplete transient')
 t=q[:,0];sel=t>dur-.01
 return dict(out=float(np.mean(q[sel,1])),ripple_mV=float(np.ptp(q[sel,1])*1000),cap=float(np.mean(q[sel,2])),log_min=float(np.min(q[sel,3])),log_max=float(np.max(q[sel,3])),in_dc=float(np.mean(q[sel,4])))
# Sweep trim at -60dB from 1.228Vrms; polarity convexity observed in output and LOG waveform.
for tr in [8000,15000,30000,50000,75000]:
 try:pr('RMS_TRIM_SCAN',dict(R=tr,**rmsrun(1.228*2**.5*.001,trim=tr)))
 except Exception as e:pr('RMS_ERR',str(e))
for db in [-60,-40,-20,-10,0,10,16]:
 try:pr('RMS_LAW',dict(db=db,**rmsrun(1.228*2**.5*10**(db/20))))
 except Exception as e:pr('RMS_ERR',str(e))
for db in [1,10,20,30]:
 try:
  step=f'BINPUT SRC 0 V={{1.228*sqrt(2)*sin(2*pi*1000*time)*(time<0.2 ? 0.1 : (time<0.4 ? 0.1*{10**(db/20)} : 0))}}'
  q=go(d208(signal=step),'tran 10u .55 0 10u','v(out)')
  t=q[:,0];y=q[:,1]
  b=np.mean(y[(t>.18)&(t<.2)]);e=np.mean(y[(t>.38)&(t<.4)])
  ix=np.where((t>.2)&(t<.4)&(y<b+.63*(e-b)))[0]
  sel=(t>.42)&(t<.48);rr=np.polyfit(t[sel],y[sel],1)[0]/.006
  pr('RMS_STEP',dict(db=db,start=float(b),end=float(e),attack_ms=float((t[ix[0]]-.2)*1000) if len(ix) else None,release_dB_s=float(rr)))
 except Exception as e:pr('RMS_ERR',str(e))
# Candidate R13 factory-selected compensation values, no per-level fitting.
for r13 in [22,47,100,220,470,1000,2200,4700,10000]:
 try:
  fit=minimize_scalar(lambda z:harm(0,z,aa,100,r13=r13)['K2_pct'],bounds=(.001,.999),method='bounded',options={'xatol':1e-5})
  pr('R13_SELECT',dict(R13=r13,**harm(0,fit.x,aa,1000,r13=r13)))
 except Exception as e:pr('R13_ERR',str(e))
print('APP_RMS_DONE',flush=True)
