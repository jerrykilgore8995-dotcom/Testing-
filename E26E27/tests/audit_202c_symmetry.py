# Standalone external symmetry calibration of both frozen matched 202C models.
from pathlib import Path
src=Path('E26E27/tests/audit_matched_202c.py').read_text()
exec(src.split('with concurrent.futures.ThreadPoolExecutor(max_workers=2)')[0])
from scipy.optimize import minimize_scalar
original_net=net
original_params=params['audio']
candidate=out/'experimental_candidate_frozen.cir'
ss=nettext
for key,value in [('R15',608.8918213023778),('R22',36.42981374738873),('R11',6450.076997581505),('R12',6450.076997581505),('R24',6450.076997581505)]:
    ss,n=re.subn(r'(?m)^('+key+r'\s+\S+\s+\S+)\s+\S+\s*$',lambda m:m[1]+' '+str(value)+'\n',ss);assert n==1
candidate.write_text(ss)
candidate_params='RS1=35446.209001304844 RS5=484978.7927755686 RS6=2986.268496048952 RS14=3989.9039054074005 RS18=70795.47261305773 RS21=100028.76964283909'
# Manufacturer typical 202C application (dbx letter); ideal high-open-loop-gain
# equivalent output opamp to isolate VCA distortion from LF351 distortion.
# Independent identical rails for trim pot so core supply current excludes pot.
def app(p,g=0,total=100,scale=1,freq=1000,signal=None):
    amp=50000*total*1e-6*scale/(1+10**(g/20))
    s=signal or f'VIN SRC 0 DC {-amp*(2*np.pi*freq*.05)/(1+(2*np.pi*freq*.05)**2)} AC 1 SIN(0 {amp} {freq})'
    return f'''dbx 202C application trim
.include "{net}"
.include "{out/'models.local'}"
.options reltol=1e-7 abstol=1e-14 vntol=1e-9 method=gear numdgt=15
.temp 27
VP VP 0 15
VN VN 0 -15
VTP TP 0 15
VTN TN 0 -15
VEC EC 0 DC {-g*.05}
{s}
CIN SRC CAP 1u
RIN CAP IN 50k
RPT TP W {max(0.001,50000*(1-p))}
RPB W TN {max(0.001,50000*p)}
RST W SYM 1meg
XA IN OUT EC SYM VP VN 0 DBX202C {params['audio']}
VSENSE OUT SUM 0
EAMP VO 0 0 SUM 1e6
RF SUM VO 50k
CF SUM VO 10p
'''
counter=0
def trial(p,g=0,total=100,scale=1,freq=1000):
    global counter
    counter+=1
    # Settle capacitor initial conditions by OP; start steady-tone fit after 40 cycles.
    t0=16/freq;t1=28/freq;step=min(.5e-6,1/(freq*1000))
    try:
        a=run('trim_'+str(counter),app(p,g,total,scale,freq),f'tran {step} {t1} {t0} {step}','v(vo) i(vsense) v(in)')
    except RuntimeError:
        a=run('trim_retry_'+str(counter),app(p,g,total,scale,freq).replace('method=gear','method=trap').replace('reltol=1e-7','reltol=2e-7'),f'tran {step} {t1} {t0} {step}','v(vo) i(vsense) v(in)')
    assert a[-1,0] >= t1-step*2
    t=a[:,0];w=np.sqrt(np.gradient(t));x=2*np.pi*freq*t
    X=np.column_stack([np.ones(len(t)),np.exp(-(t-t0)/.05)]+[z for k in range(1,21) for z in (np.cos(k*x),np.sin(k*x))])
    b=np.linalg.lstsq(X*w[:,None],a[:,1:3]*w[:,None],rcond=None)[0]
    h=np.hypot(b[2::2],b[3::2]);ratio=h[1:]/h[0]
    return dict(p=float(p),gain=g,total_uA=total,scale=scale,freq=freq,THD_pct=float(100*np.linalg.norm(ratio[:,0])),K2_dBc=float(20*np.log10(max(ratio[0,0],1e-30))),K3_dBc=float(20*np.log10(max(ratio[1,0],1e-30))),K2_K20_dBc=(20*np.log10(np.maximum(ratio[:,0],1e-30))).tolist(),core_THD_pct=float(100*np.linalg.norm(ratio[:,1])),core_K2_dBc=float(20*np.log10(max(ratio[0,1],1e-30))),core_K3_dBc=float(20*np.log10(max(ratio[1,1],1e-30))),dc_out_V=float(b[0,0]))
def pr(tag,data): print(tag,json.dumps(data),flush=True)
for label,n,pstr in [('original',original_net,original_params),('candidate',candidate,candidate_params)]:
    net=n;params['audio']=pstr
    # Scan entire mechanically accessible range, then refine the best bracket.
    scan=[trial(float(p)) for p in np.linspace(0,1,11)]
    pr('TRIM_SCAN_'+label,[{k:r[k] for k in ['p','K2_dBc','K3_dBc','THD_pct']} for r in scan])
    idx=int(np.argmin([r['K2_dBc'] for r in scan]))
    lo=max(0,(idx-1)/10);hi=min(1,(idx+1)/10)
    fit=minimize_scalar(lambda p:10**(trial(float(p))['K2_dBc']/20),bounds=(lo,hi),method='bounded',options={'xatol':1e-5,'maxiter':20})
    p=min([float(fit.x),float(scan[idx]['p'])],key=lambda p:trial(p)['K2_dBc'])
    center=scan[5];best=trial(p);pr('TRIM_BEST_'+label,{'center':center,'best':best})
    q=run(f'{label}_trim_op',app(p),'op','v(in) v(sym) v(w) v(vo) i(vp) i(vn)')
    pr('TRIM_OP_'+label,q[0,1:].tolist())
    rows=[]
    for g in [-20,0,20]:
        for total in [10,100]:
            for scale in [1,math.sqrt(2)]:
                for setting in [.5,p]:
                    r=trial(setting,g,total,scale);r['setting']='center' if setting==.5 else 'trim';rows.append(r)
                    pr('TRIM_MEAS_'+label,r)
    (out/(label+'_trim_summary.json')).write_text(json.dumps({'best':best,'center':center,'scan':scan,'op':q[0,1:].tolist(),'rows':rows},indent=2))
print('TRIM_DONE',flush=True)
