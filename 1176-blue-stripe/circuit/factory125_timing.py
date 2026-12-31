"""Factory 125–216 physical timing fixture. No timing multipliers or imposed gain law.
RMS over each tone cycle, measured terminal dBu, actual high-state GR vs GR disabled.
Nominal rails, legacy ESR passive mode; all-buttons shorts all ratio taps.
Usage: python circuit/factory125_timing.py [endpoints|full|factory] [workers]
"""
import os,sys,math,json,csv,multiprocessing as mp
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
CAL=json.loads((P/'results'/'factory125_qbias.json').read_text())
B=CAL['bias']
def dbu(x):return 20*np.log10(max(1e-20,x)/.775)
def crossing(t,y,level,rising=True):
    for i in range(len(t)-2):
        if (np.all(y[i:i+3]>=level) if rising else np.all(y[i:i+3]<=level)):
            return float(t[i])
    return None
def job(j):
    ratio,attack,release,high,low,target,frequency,*extra=j
    # Optional alternate criterion: match actual gain change, not high-level
    # GR-off reference; optional compression hold in seconds. Original jobs
    # retain their historical definitions and one-second hold.
    force_incremental=bool(extra[0]) if extra else False
    incremental=force_incremental or high!=-10
    lead=.6;hold=float(extra[1]) if len(extra)>1 else 1.;release_start=lead+hold
    highwindow=min(.1,hold*.25)
    os.chdir(SP); s=Spice();p=SP/('factory125_run_'+str(os.getpid())+'.cir')
    out=.025
    def base(rot,gr):
        return netlist(ratio=ratio or 4,rotation=rot,output=out,bias=B,dbu=0,frequency=frequency,gr=gr,attack=attack,release=release,components='esr',psu=False,native_magnetic=True,fet_profile='onsemi_region',ratio_board='factory_125',all_buttons=(ratio==0))
    def source_normalized(rot):
        p.write_text(base(rot,False));s.source(p);s.cmd(f'ac lin 1 {frequency} {frequency}')
        return 2*.775*np.sqrt(2)/abs(s.vec('v(inp)')[0])
    stepmax=min(20e-6,1/(frequency*24))
    def run(rot,gr,amp,dur,step=False):
        n=base(rot,gr)
        hi=amp*10**(high/20);lo=amp*10**(low/20)
        if step:
            n=n.replace(next(x for x in n.splitlines() if x.startswith('VIN ')),f'VAMP AMP 0 PWL(0 {lo} {lead-1e-9} {lo} {lead} {hi} {lead+hold-1e-9} {hi} {lead+hold} {lo} {dur} {lo})\nBINPUT SRC 0 V=V(AMP)*sin(2*pi*{frequency}*time)')
        else:
            n=n.replace(next(x for x in n.splitlines() if x.startswith('VIN ')),f'VIN SRC 0 SIN(0 {hi} {frequency}) AC 2')
        p.write_text(n);s.source(p)
        sig=['blue','inp','cv','qbias','xgr.gate','paout','scin','thresh','xdet.det','xdet.atw','xdet.rlw','xmeter.gm','xmeter.sm']
        s.cmd('save '+' '.join(f'v({x})' for x in sig))
        s.cmd(f'tran {stepmax} {dur} 0 {stepmax}')
        t=s.vec('time')
        if t[-1]<dur-2*stepmax: raise RuntimeError('incomplete transient '+str(s.log[-10:]))
        # uniform samples at 48 points/cycle for RMS, no dependence on adaptive time steps
        m=int(round(dur*frequency));per=48
        ts=(np.arange(m*per)+.5)/(frequency*per)
        def cycles(n):
            v=np.interp(ts,t,s.vec('v('+n+')')).reshape(m,per)
            return v.mean(1),np.sqrt(np.mean((v-v.mean(1)[:,None])**2,axis=1))
        return {n:cycles(n) for n in sig}
    def end(d,n): return float(np.mean(d[n][1][-max(5,int(.03*frequency)):]))
    # At each candidate, true GR at identical electrical input, knob positions.
    loR,hiR=0.,1.;best=None
    for k in range(11):
        rot=(loR+hiR)/2 if k else .999
        amp=source_normalized(rot)
        off=run(rot,False,amp,.12);on=run(rot,True,amp,release_start+.001,True)
        n=int(.1*frequency);h=float(np.mean(on['blue'][1][int((release_start-highwindow)*frequency):int(release_start*frequency)]));base0=float(np.mean(on['blue'][1][int(.5*frequency):int(.6*frequency)]))
        g=20*np.log10(end(off,'blue')/h) if not incremental else (high-low)-20*np.log10(h/base0)
        if best is None or abs(g-target)<abs(best[0]-target):best=(float(g),rot,amp)
        if k==0 and g<target-.1:break
        if g>target:hiR=rot
        else:loR=rot
        if abs(g-target)<.05:break
    g,rot,amp=best
    # Factory reference output +10 dBu with GR defeated. Adjust only output.
    if high==-10:
        def output_error(o):
            nonlocal out
            out=o
            return dbu(end(run(rot,False,amp,.12),'blue'))-10
        try:out=brentq(output_error,.005,.8,xtol=2e-6)
        except ValueError:out=.025
    # Release with true high and low operating states, measure output and storage/gate.
    dur=release_start+(12 if release>=.5 else 3)
    off=run(rot,False,amp,.2)
    d=run(rot,True,amp,dur,True)
    t=(np.arange(len(d['blue'][1]))+.5)/frequency
    highmask=(t>release_start-highwindow)&(t<release_start);basemask=(t>.5)&(t<.6);tailmask=t>dur-.1; rmask=t>=release_start
    env=d['blue'][1];cv=d['cv'][0];gate=d['xgr.gate'][0];tr=t[rmask]-release_start
    y=env[rmask]; c=cv[rmask]; ga=gate[rmask]
    # final and initial mean across declared actual time windows
    final=float(np.mean(env[tailmask]));initial=float(y[1]);cvhigh=float(np.mean(cv[highmask]));cvfinal=float(np.mean(cv[tailmask]));gh=float(np.mean(gate[highmask]));gf=float(np.mean(gate[tailmask]))
    highout=float(np.mean(env[highmask]));baseout=float(np.mean(env[basemask]))
    gr_actual=20*np.log10(end(off,'blue')/highout)
    off_low=run(rot,False,amp*10**((low-high)/20),.12)
    low_gr=20*np.log10(end(off_low,'blue')/final)
    delta_gr=(high-low)-20*np.log10(highout/baseout)
    match_depth=delta_gr if incremental else gr_actual
    def rc_time(data,start,finish):
        diff=finish-start
        if abs(diff)<1e-8:return None
        return crossing(tr,data,start+.6321205588*diff,diff>0)
    def rms(n,mask):return float(np.mean(d[n][1][mask]))
    def dc(n,mask):return float(np.mean(d[n][0][mask]))
    row=dict(ratio=ratio or 'ALL',attack=attack,release=release,target_gr_db=target,match_definition="gain change relative to pre-step low state" if incremental else "absolute high GR",compression_hold_s=hold,actual_high_gr_db=float(gr_actual),actual_low_gr_db=float(low_gr),actual_gr_delta_db=float(delta_gr),match_error_db=float(match_depth-target),input_rotation=rot,output_rotation=out,source_high_peak_v=float(amp*10**(high/20)),source_low_peak_v=float(amp*10**(low/20)),frequency_hz=frequency,high_input_dbu=float(dbu(rms('inp',highmask))),low_input_dbu=float(dbu(rms('inp',tailmask))),high_output_dbu=float(dbu(highout)),gr_off_high_output_dbu=float(dbu(end(off,'blue'))),low_output_dbu=float(dbu(final)),pre_step_output_dbu=float(dbu(baseout)),release63_final_ms=None,release63_recovery_ms=None,release63_db_ms=None,release95_recovery_ms=None,cv63_ms=None,gate63_ms=None,attack_cv63_us=None,cv_high=cvhigh,cv_final=cvfinal,gate_high=gh,gate_final=gf,thresh_high=dc('thresh',highmask),thresh_low=dc('thresh',tailmask),qbias_high=dc('qbias',highmask),qbias_low=dc('qbias',tailmask),scin_high_rms=rms('scin',highmask),paout_high_rms=rms('paout',highmask),meter_gate_high=dc('xmeter.gm',highmask),meter_gate_low=dc('xmeter.gm',tailmask),meter_leak_high_na=(cvhigh-dc('xmeter.gm',highmask))/3.9e6*1e9,release_current_high_ua=(cvhigh-dc('xdet.rlw',highmask))/max(.001,5e6*release)*1e6)
    vals={'release63_final_ms':crossing(tr,y,.6321205588*final),'release63_recovery_ms':crossing(tr,y,initial+.6321205588*(final-initial)),'release63_db_ms':crossing(tr,20*np.log10(np.maximum(y,1e-20)),20*np.log10(initial)+.6321205588*20*np.log10(final/initial)),'release95_recovery_ms':crossing(tr,y,initial+.95*(final-initial)),'cv63_ms':rc_time(c,cvhigh,cvfinal),'gate63_ms':rc_time(ga,gh,gf)}
    for k,v in vals.items():row[k]=None if v is None else 1000*v
    amask=(t>=.6)&(t<release_start);astart=float(np.mean(cv[basemask]));aend=cvhigh
    av=crossing(t[amask]-.6,cv[amask],astart+.6321205588*(aend-astart),aend>astart)
    row['attack_cv63_us']=None if av is None else 1e6*av
    # The CV attack here has cycle resolution only at 1 kHz. Do not report it as a 20us attack test.
    dest=P/'results'/'factory125_traces';dest.mkdir(exist_ok=True)
    key=f'{ratio}_{attack:.4f}_{release:.4f}_{high}_{target}_{frequency}'+(f'_inc{int(force_incremental)}_hold{hold:.6f}' if extra else '')
    take=(np.arange(len(t))%max(1,int(frequency/100))==0)|((t>=.598)&(t<=.612))|((t>=release_start-.002)&(t<=release_start+.02))
    data=np.column_stack([t[take],env[take],cv[take],gate[take],d['qbias'][0][take],d['thresh'][0][take],d['xdet.det'][0][take],d['xdet.rlw'][0][take],d['xmeter.gm'][0][take]])
    np.savetxt(dest/(key+'.csv'),data,delimiter=',',header='time_s,output_rms,cv,gate,qbias,threshold,det,release_wiper,meter_gate',comments='')
    p.unlink(missing_ok=True)
    return row
def safe(j):
    try:return job(j)
    except Exception as e:return {'ratio':j[0] or 'ALL','attack':j[1],'release':j[2],'high_input_requested':j[3],'target_gr_db':j[5],'error':repr(e)}
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'endpoints'
    workers=int(sys.argv[2]) if len(sys.argv)>2 else 4
    if mode=='factory':jobs=[(20,a,r,-10,-30,10,1000) for a in [1,0] for r in [0,1]]
    elif mode=='full':jobs=[(ra,a/6,r/6,12,0,5.8,1000) for ra in [4,8,12,20,0] for a in range(7) for r in range(7)]
    else:jobs=[(ra,1,r,12,0,5.8,1000) for ra in [4,8,12,20,0] for r in [0,1]]
    if os.getenv('FACTORY125_RATIO') is not None:jobs=[j for j in jobs if j[0]==int(os.getenv('FACTORY125_RATIO'))]
    rows=[]
    with mp.Pool(workers) as pool:
        for row in pool.imap_unordered(safe,jobs):
            rows.append(row)
            print(json.dumps(row),flush=True)
            (P/'results'/f'factory125_{mode}_timing.json').write_text(json.dumps(rows,indent=2)+'\n')
    keys=sorted({k for r in rows for k in r})
    with (P/'results'/f'factory125_{mode}_timing.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
