from pathlib import Path
import re, math, numpy as np, json
from scipy.optimize import minimize_scalar, brentq
# Reuse verified ngspice I/O harness and model library extraction from 202C audit
exec(Path('E26E27/tests/audit_matched_202c.py').read_text().split('with concurrent.futures.ThreadPoolExecutor(max_workers=2)')[0])
out=root/'audit200';out.mkdir(exist_ok=True)
path=root/'DBX160VU_Lab/dbx200.cir'
mods='\n'.join([model(bjt,'BC550C','D200N'),model(bjt,'BC560C','D200P'),'.MODEL J200 NJF(VTO=-691m BETA=787u LAMBDA=4.46m CGD=2.50p CGS=2.50p PB=11.3 IS=30.7f)','.MODEL D200D D(Is=0.1p Rs=16 CJO=2p Tt=12n Bv=100 Ibv=0.1p)'])
(out/'d200_models.cir').write_text(mods)
counter=0
mode='both'

def d(ec=0,p=.5,r1=40000,amp=0,freq=1000,port='input',rail=7.5,source=None):
    ins=source or f'IIN 0 IN DC 0 AC {int(port=="input")} SIN(0 {amp} {freq})'
    return f'''dbx 200 discrete VCA module characterization
.include "{path}"
.include "{out/'d200_models.cir'}"
.options reltol=1e-7 abstol=1e-14 vntol=1e-9 method=gear
.temp 27
VP VP 0 {rail}
VN VN 0 -15
VCTRL CV 0 DC {ec} AC {int(port=="control")}
VPC PC 0 DC {ec if mode in ['both','pc'] else 0} AC {int(port=='control' and mode in ['both','pc'])}
VNO NCV 0 DC {ec if mode in ['both','no'] else 0} AC {int(port=='control' and mode in ['both','no'])}
VOUT OUT 0 DC 0 AC {int(port=="output")}
VTP TP 0 15
VTN TN 0 -15
RPT TP W {max(0.001,50000*(1-p))}
RPB W TN {max(0.001,50000*p)}
RSYM W PO 300k
{ins}
X1 IN OUT PC PO 0 NCV VP VN 0 DBX200 RS1={r1}
HNOISE NOISE 0 VOUT 100000
'''
def go(base,command,vec=None):
    global counter
    counter+=1
    return run('m'+str(counter),base,command,vec)
def dc(ec=0,p=.5,r1=40000,rail=7.5):
    return go(d(ec,p,r1,rail=rail),'op','v(in) i(vout) i(vpc) i(vno) i(vp) i(vn) v(po)')[0,1:]
def acm(ec=0,p=.5,r1=40000,port='input',rail=7.5):
    a=go(d(ec,p,r1,port=port,rail=rail),'ac dec 30 20 20000','v(in) i(vout) i(vctrl)');return a[:,0],a[:,1::2]+1j*a[:,2::2]
def gain(ec,p,r1):
    f,z=acm(ec,p,r1);return 20*np.log10(abs(interp(f,z[:,1],1000)))
def harmonic(g,p,r1,total=20,scale=1):
    ec=g*slope
    amp=total*1e-6*scale/(1+10**(g/20))
    a=go(d(ec,p,r1,amp),'tran .5u .025 .015 .5u','i(vout)')
    assert a[-1,0]>.02499
    t=a[:,0];w=np.sqrt(np.gradient(t));xx=2*np.pi*1000*t
    X=np.column_stack([np.ones(len(t))]+[v for k in range(1,21) for v in (np.cos(k*xx),np.sin(k*xx))])
    b=np.linalg.lstsq(X*w[:,None],a[:,1]*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2]);ratio=h[1:]/h[0]
    return dict(g=g,p=float(p),total_uA=total,scale=scale,gain_dB=float(20*np.log10(h[0]/amp)),THD_pct=float(100*np.linalg.norm(ratio)),K2_dBc=float(20*np.log10(max(ratio[0],1e-30))),K3_dBc=float(20*np.log10(max(ratio[1],1e-30))),harmonics_dBc=(20*np.log10(np.maximum(ratio,1e-30))).tolist())
def pr(tag,q):print(tag,json.dumps(q),flush=True)
# Select R1 for near-zero input offset; keep factory-selected unknown other resistors explicit.
scan=[]
for v in np.geomspace(5000,200000,15):
    try: scan.append((float(v),float(dc(r1=v)[0])))
    except Exception: pass
pr('R1_SCAN',scan)
r1=min(scan,key=lambda x:abs(x[1]))[0]
for a,b in zip(scan,scan[1:]):
    if a[1]*b[1]<0:
        r1=brentq(lambda v:dc(r1=v)[0],a[0],b[0],xtol=.01);break
pr('R1_SELECTED',r1)
pr('OP_CENTER',dc(r1=r1).tolist())
pr('PRE_GAIN',[{'g':g,'meas':gain(g*.006,.5,r1)} for g in [-20,0,20]])
# Determine what separate control terminals do, without asserting a port law.
for mode in ['both','pc','no']:
    pr('CONTROL_TEST',dict(mode=mode,minus=gain(-.06,.5,r1),unity=gain(0,.5,r1),plus=gain(.06,.5,r1)))
# Both control terminals tied as provisional test fixture. Calibrate voltage to actual gain.
mode='both'
slope=.12/(gain(.06,.5,r1)-gain(-.06,.5,r1))
pr('MEASURED_SLOPE_V_DB',slope)
# Refine using a signed second-harmonic projection, with smaller pot steps near midpoint.
scan=[harmonic(0,float(p),r1,20) for p in np.linspace(.498,.502,17)]
ix=int(np.argmin([q['K2_dBc'] for q in scan]));lo=scan[max(ix-1,0)]['p'];hi=scan[min(ix+1,16)]['p']
fit=minimize_scalar(lambda p:10**(harmonic(0,p,r1,20)['K2_dBc']/20),bounds=(lo,hi),method='bounded',options={'xatol':1e-8,'maxiter':25})
p=float(fit.x)
pr('TRIM_BEST',harmonic(0,p,r1,20))
pr('OP_TRIM',dc(p=p,r1=r1).tolist())
rows=[]
for g in [-100,-80,-60,-40,-20,-10,0,10,20,30,40]:
    f,z=acm(g*slope,p,r1);h=interp(f,z[:,1],1000);rr=20*np.log10(np.abs(z[:,1]/h))
    rows.append(dict(g=g,gain_dB=float(20*np.log10(abs(h))),max_FR_dB=float(np.max(abs(rr))),phase20k=float(np.angle(z[-1,1]/h,deg=True)),Zin=float(abs(interp(f,z[:,0],1000)))))
pr('GAIN_FR',rows)
for g in [-20,0,20]:
    for a in [10,20,100]:
        pr('THD',harmonic(g,p,r1,a))
print('DBX200_BENCH_DONE',flush=True)
