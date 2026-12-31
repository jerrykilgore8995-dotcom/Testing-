"""Trace the actual C1 charge and R6/R7 branch current after the service-level
step, with no changes to the factory 125–216 model. A passive-only calculation
then checks history dependence while holding the initial gate swing constant."""
import os,json,multiprocessing as mp
import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
R6=R7=2.2e6
C1=.15e-6
C22=.22e-6
def passive():
    out=[]
    for rel in [0,1]:
        rr=1/(1/5e6+1/270e3) if not rel else 5e6
        rs=R6+R7
        a=np.array([[-(1/rr+1/rs)/C22,1/(rs*C22)],[1/(rs*C1),-1/(rs*C1)]])
        for hold in [.001,.01,.1,1,4]:
            xfactor=1-np.exp(-hold/((R6+R7)*C1))
            cv=.2/(1+xfactor)
            x=cv*xfactor
            init=np.array([cv,x])
            def y(t):return expm(a*t)@init
            row=dict(release=rel,hold_ms=1000*hold,initial_gate_swing_mv=100,initial_cv_swing_mv=1000*cv,initial_c1_swing_mv=1000*x,cv_t63_ms=1000*brentq(lambda t:y(t)[0]-cv*np.exp(-1),0,30),gate_t63_ms=1000*brentq(lambda t:y(t).mean()-.1*np.exp(-1),0,30),c1_open_tau_ms=1000*rr*C22,poles_ms=sorted(-1000/np.linalg.eigvals(a)))
            out.append(row)
    return out
def trace(rel):
    os.chdir(SP);s=Spice()
    r=next(x for x in json.loads((P/'results'/'factory125_2khz_timing.json').read_text()) if x['release']==rel)
    b=json.loads((P/'results'/'factory125_qbias.json').read_text())['bias']
    n=netlist(ratio=20,rotation=r['input_rotation'],output=r['output_rotation'],bias=b,attack=1,release=rel,components='esr',native_magnetic=True,ratio_board='factory_125',fet_profile='onsemi_region')
    hi=r['source_high_peak_v'];lo=r['source_low_peak_v'];dur=13.6 if rel else 4.6
    n=n.replace(next(x for x in n.splitlines() if x.startswith('VIN ')),f'VAMP AMP 0 PWL(0 {lo} .599999999 {lo} .6 {hi} 1.599999999 {hi} 1.6 {lo} {dur} {lo})\nBINPUT SRC 0 V=V(AMP)*sin(2*pi*2000*time)')
    p=SP/f'factory125_c1_charge_{rel}.cir';p.write_text(n);s.source(p)
    sig=['blue','cv','xgr.gate','xgr.c1b','xgr.c1i','qbias','xdet.rlw']
    s.cmd('save '+' '.join('v('+n+')' for n in sig))
    s.cmd(f'tran 20u {dur} 0 20u');t=s.vec('time');assert t[-1]>=dur-2e-5,s.log[-10:]
    p.unlink(missing_ok=True)
    tm=(np.arange(int(dur*2000))+.5)/2000;ts=(np.arange(len(tm)*48)+.5)/96000
    vs={n:np.interp(ts,t,s.vec('v('+n+')')).reshape(-1,48) for n in sig}
    ds={n:v.mean(1) for n,v in vs.items()}
    ds['out_rms']=np.sqrt(np.mean((vs['blue']-ds['blue'][:,None])**2,axis=1))
    ds['c1_charge_nc']=C1*(ds['xgr.c1b']-ds['xgr.c1i'])*1e9
    ds['r7_cv_to_gate_na']=(ds['cv']-ds['xgr.gate'])/R7*1e9
    ds['r6_gate_to_c1_na']=(ds['xgr.gate']-ds['xgr.c1b'])/R6*1e9
    rr=1/(1/5e6+1/270e3) if not rel else 5e6
    ds['release_cv_to_bias_na']=(ds['cv']-ds['qbias'])/rr*1e9
    rows=[]
    for delay in [-.05,.005,.025,.05,.1,.2,.5,1,2,3,5,8,11]:
        tt=1.6+delay
        if tt>=dur:continue
        mask=abs(tm-tt)<.0025
        rows.append(dict(time_after_release_ms=delay*1000,**{k:float(v[mask].mean()) for k,v in ds.items()}))
    return dict(release=rel,frequency_hz=2000,actual_high_gr_db=r['actual_high_gr_db'],high_input_dbu=r['high_input_dbu'],low_input_dbu=r['low_input_dbu'],rows=rows)
if __name__=='__main__':
    data={'passive_only':passive()}
    print(json.dumps(data,indent=2),flush=True)
    with mp.Pool(2) as pool:
        data['full_circuit']=list(pool.imap_unordered(trace,[0,1]))
    (P/'results'/'factory125_c1_charge.json').write_text(json.dumps(data,indent=2)+'\n')
    for x in data['full_circuit']:print(json.dumps(x),flush=True)
