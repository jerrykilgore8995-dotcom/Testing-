# Experimental datasheet-target candidate. Never changes committed production netlist.
# Reuse exact device library, deck creator and measurement functions from standalone bench.
from pathlib import Path
src=Path('E26E27/tests/audit_matched_202c.py').read_text()
exec(src.split('with concurrent.futures.ThreadPoolExecutor(max_workers=2)')[0])
from scipy.optimize import least_squares
from scipy.optimize import brentq
import itertools
orig=nettext
kind='audio'
candidate=out/'experimental_candidate.cir'
net=candidate
# All pair areas still exactly one. Only explicitly listed component values are changed.
def setnet(r15,r22,rbias):
    global net
    ss=orig
    for key,value in [('R15',r15),('R22',r22),('R11',rbias),('R12',rbias),('R24',rbias)]:
        ss,n=re.subn(r'(?m)^('+key+r'\s+\S+\s+\S+)\s+\S+\s*$',lambda m:m[1]+' '+str(value)+'\n',ss);assert n==1
    candidate.write_text(ss)
def eval_candidate(r15,r22,rbias):
    setnet(r15,r22,rbias)
    q=op(kind,0)
    f,z=ac(kind,0);h0=interp(f,z[:,1],1000)
    f,z=ac(kind,1);h=interp(f,z[:,1],1000)
    slope=20*np.log10(abs(h/h0))
    r=abs(.02/(op(kind,.01)[2]-op(kind,-.01)[2]))
    n=noise(kind,0)
    return dict(R15=r15,R22=r22,R11_R12_R24=rbias,gain0=20*np.log10(abs(h0)),slope_dB_V=slope,control_R=r,noise_pA=n,railP_mA=-q[3]*1e3,railN_mA=q[4]*1e3)
# Test fixed-resistor alternatives transparently, not assert them authentic.
rows=[]
for rb in [3320,4700,5600,6800,7500,8200,10000]:
    z=guard(eval_candidate,608.5,36.8,rb);rows.append(z);print('BIAS_SCAN',json.dumps(z),flush=True)
valid=[x for x in rows if 'error' not in x and abs(x['gain0'])<1]
if not valid:raise RuntimeError('No electrically valid candidate')
# Fit two control divider values and common bias resistor to impedance, the measured slope, and average rail draw.
def f(x):
    r15,r22,rb=x
    d=guard(eval_candidate,r15,r22,rb)
    if 'error' in d:return [100,100,100]
    return [(d['control_R']-650)/6.5,(d['slope_dB_V']+20)/.2,((d['railP_mA']+d['railN_mA'])/2-5)/.25]
best=min(valid,key=lambda z:((z['railP_mA']+z['railN_mA'])/2-5)**2+100*(z['slope_dB_V']+20)**2+(z['control_R']-650)**2/100)
opt=least_squares(f,[best['R15'],best['R22'],best['R11_R12_R24']],bounds=([400,15,3320],[800,100,16000]),max_nfev=22,diff_step=.001)
v=eval_candidate(*opt.x);print('CANDIDATE_PRETRIM',json.dumps(v),flush=True)
# Existing factory-selected resistors may be recalibrated to their intended nominal function.
# Fit log-valued RS1,RS5,RS6,RS14,RS18,RS21 to gain, current, distortion and noise targets, no output shapers.
# Use actual DC terminal curve to score low-level and high-level harmonics at three gains without repeated transient.
base_params=params['audio']
names=['RS1','RS5','RS6','RS14','RS18','RS21']
start=np.array([float(re.search(n+r'=([\d.]+)',base_params)[1]) for n in names])
def fast_dist(g,total):
    peak=total*1e-6/(1+10**(g/20))
    a=run('candidate_dc',deck('audio',-g*.05),f'dc IIN {-peak} {peak} {peak/24}','i(vout)')
    if len(a)<48:raise RuntimeError('incomplete curve')
    t=2*np.pi*np.arange(2048)/2048
    from scipy.interpolate import CubicSpline
    y=CubicSpline(a[:,0],a[:,1])(peak*np.sin(t))
    h=np.abs(np.fft.rfft(y));th=100*np.linalg.norm(h[2:21])/h[1]
    return 20*np.log10((2*h[1]/len(y))/peak),th
def fit(x):
    params['audio']=' '.join(f'{k}={a}' for k,a in zip(names,np.exp(x)))
    try:
        q=op('audio',0);f,z=ac('audio',0);h0=interp(f,z[:,1],1000)
        f,z=ac('audio',1);h=interp(f,z[:,1],1000)
        err=[20*np.log10(abs(h0))/.2,(20*np.log10(abs(h/h0))+20)/.2,(np.mean([-q[3],q[4]])*1000-5)/.7,(noise('audio',0)-300)/150]
        for g in [-20,0,20]:
            for total,target in [(10,.01),(100,.03)]:
                gain,th=fast_dist(g,total)
                err.append(np.log(max(th,1e-8)/target))
        # Avoid arbitrary large drift of unknown selected resistor values.
        err.extend(.06*(x-np.log(start)))
        return err
    except Exception as e:return [100]*16
x0=np.log(start)
# Bounds permit selected resistors to be recalibrated, but no fabricated original values claimed.
sol=least_squares(fit,x0,bounds=(x0-np.log(20),x0+np.log(20)),max_nfev=40,diff_step=.001)
fit(sol.x)
print('CANDIDATE_TRIM',params['audio'],'residuals',json.dumps(list(sol.fun)),flush=True)
# Full independent transient and AC remeasurement; bench fingerprint is intentionally nonmatching.
result=bench('audio')
result['changed_fixed']=v; result['selected_resistors']=params['audio'];result['fit_objective']=list(sol.fun)
(out/'candidate_summary.json').write_text(json.dumps(result,indent=2))
print('CANDIDATE_DONE',flush=True)
