"""20 kHz matched-depth attack fixture at physical terminal -10 dBu.
Pairs GR-disabled and enabled carrier envelopes; resolution one half cycle (25us).
Not a 1kHz cycle-RMS estimate. Attack endpoint is 63% of dB reduction from
the first reliable half-cycle to the 20ms plateau. Raw 1ms peak criterion also logged.
"""
import os,sys,json,math,multiprocessing as mp
import numpy as np
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
B=json.loads((P/'results'/'factory125_qbias.json').read_text())['bias']
F=20000.;T=.025;S=.25e-6
def job(args):
    ratio,a,release,high,target=args
    os.chdir(SP);s=Spice();p=SP/f'factory125_attack_{os.getpid()}.cir'
    # Use off-state AC transfer at 20k to ensure measured physical input.
    def base(rot,gr):
        return netlist(ratio=ratio or 4,rotation=rot,output=.025,bias=B,dbu=high,frequency=F,gr=gr,attack=a,release=release,all_buttons=(ratio==0),components='esr',native_magnetic=True,ratio_board='factory_125',fet_profile='onsemi_region')
    def peak(rot):
        p.write_text(base(rot,False));s.source(p);s.cmd('ac lin 1 20000 20000');return 2*.775*math.sqrt(2)*10**(high/20)/abs(s.vec('v(inp)')[0])
    def run(rot,gr,amp,burst=False):
        s0=base(rot,gr)
        line=next(x for x in s0.splitlines() if x.startswith('VIN '))
        if burst:s0=s0.replace(line,f'VAMP AMP 0 PWL(0 0 .004999999 0 .005 {amp} .03 {amp})\nBINPUT SRC 0 V=V(AMP)*sin(2*pi*20000*time)')
        else:s0=s0.replace(line,f'VIN SRC 0 SIN(0 {amp} {F}) AC 2')
        p.write_text(s0);s.source(p);s.cmd('save v(blue) v(inp) v(cv) v(xgr.gate)')
        dur=.03 if burst else .04
        s.cmd(f'tran {S} {dur} 0 {S}');t=s.vec('time');assert t[-1]>=dur-S,s.log[-10:]
        ts=(np.arange(round(dur/S))+.5)*S
        return ts,*[np.interp(ts,t,s.vec('v('+x+')')) for x in ['blue','inp','cv','xgr.gate']]
    def rms(v):return float(np.sqrt(np.mean(v[-8000:]**2)))
    lo,hi=0.,1.;best=None
    for k in range(10):
        rot=.999 if k==0 else (lo+hi)/2;amp=peak(rot)
        _,yo,*_=run(rot,False,amp,True);_,yi,*_=run(rot,True,amp,True)
        op=np.max(np.abs(yo[-10000:].reshape(-1,100)),axis=1);ip=np.max(np.abs(yi[-10000:].reshape(-1,100)),axis=1)
        gr=float(np.mean(20*np.log10(np.maximum(op,1e-20)/np.maximum(ip,1e-20))))
        if best is None or abs(gr-target)<abs(best[0]-target):best=(gr,rot,amp)
        if k==0 and gr<target-.1:break
        if gr>target:hi=rot
        else:lo=rot
        if abs(gr-target)<.05:break
    gr,rot,amp=best
    t,on,vin,cv,gate=run(rot,True,amp,True);_,off,*_=run(rot,False,amp,True)
    mask=t>=.005;t=t[mask]-.005;on=on[mask];off=off[mask];vin=vin[mask];cv=cv[mask];gate=gate[mask]
    m=len(t)//100;onpeak=np.max(np.abs(on[:m*100].reshape(m,100)),axis=1);offpeak=np.max(np.abs(off[:m*100].reshape(m,100)),axis=1)
    valid=offpeak>np.max(offpeak)*.2
    gain=20*np.log10(np.maximum(onpeak,1e-20)/np.maximum(offpeak,1e-20))
    final=float(np.mean(gain[-100:]));first=int(np.flatnonzero(valid)[0]);initial=float(gain[first]);threshold=initial+.6321205588*(final-initial)
    kval=np.flatnonzero(valid & (np.arange(m)>=first)&(gain<=threshold))
    peak1=np.argmax(onpeak[:10]);valley=peak1+np.argmin(onpeak[peak1:40])
    full_cross=np.flatnonzero(valid & (gain<=.6321205588*final))
    row=dict(attack=a,release=release,ratio=ratio or "ALL",target_gr_db=target,frequency_hz=F,input_rotation=rot,terminal_dbu=float(20*np.log10(np.sqrt(np.mean(vin[-8000:]**2))/.775)),steady_gr_db=-final,gr_match_error_db=-final-target,initial_halfcycle_gr_db=-initial,attack63_us=None if not len(kval) else float((kval[0]+.5)*25),resolution_us=25,attack63_from_uncompressed_us=None if not len(full_cross) else float((full_cross[0]+.5)*25),first_halfcycle_crossing=bool(len(full_cross) and full_cross[0]==first),first_peak_to_minimum_1ms_us=float((valley-peak1)*25),source_peak_v=amp)
    np.savetxt(P/'results'/f'factory125_attack_{ratio}_{a:.4f}_{release:.4f}.csv',np.column_stack([(np.arange(m)+.5)*25,onpeak,offpeak,gain]),delimiter=',',header='time_us,gr_on_peak,gr_off_peak,gain_db',comments='')
    p.unlink(missing_ok=True);return row
if __name__=='__main__':
    full=os.getenv('FACTORY125_ATTACK_FULL')=='1'
    ratio=int(os.getenv('FACTORY125_RATIO','20'))
    vals=[(ratio,a/6,r/6,12,5.8) for a in range(7) for r in range(7)] if full else [(20,a,0,-10,10) for a in ([float(x) for x in sys.argv[1:]] if len(sys.argv)>1 else [x/6 for x in range(7)])]
    with mp.Pool(min(int(os.getenv('FACTORY125_WORKERS','4')),len(vals))) as pool:
        rows=[]
        for result in pool.imap_unordered(job,vals):
            rows.append(result);print(json.dumps(result),flush=True)
    (P/'results'/'factory125_attack.json').write_text(json.dumps(rows,indent=2)+'\n')
