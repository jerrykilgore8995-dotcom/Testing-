"""Explore R1's existing circuit with physical gate-feedback and FET drive changes.
No production changes. Uses R1's InterFET SPICE model and detector."""
import sys, os, csv, math, itertools
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'E26-Crush-Prototype-r1'))
from probe import circuit,run
def make_net(f, amp, fb=.46, drive=.14, att=3300, release=1e6, cap=100e-9, preR=10000., preC=18e-9, balance=0., detector_bias=-1.27, maxcv=-.771515613, slope=.1425, detector=True, sense=0.):
    # VCR divider topology unchanged. Adjustable feedback/drive and timing.
    net=circuit(f,amp,drive,fb,detector_bias,1000,2,True)
    # Normalize pre-emphasis network to unity at DC, retain an EXACT inverse
    # in the residual path. For R1 values these are identical to R1.
    net=net.replace('CPRE band pre 18n',f'CPRE band pre {preC}').replace('RP2 pre 0 10k',f'RP2 pre 0 {preR}').replace(f'EDRV drv 0 pre 0 {drive*2}',f'EDRV drv 0 pre 0 {drive*(1+10000/preR)}')
    # Rde=10k, Rde2=preR (inverse network DC gain 1), resonance-free.
    # Hpre=(1+s*10000*Cpre)/(1+s*(10000||preR)*Cpre);
    # Hde=(1+s*Rde2*Cde)/(1+s*(10000+Rde2)*Cde).
    # Cde=(10000||preR)*Cpre/preR = 10000*Cpre/(10000+preR)
    net=net.replace('RDE2 de dec 10k',f'RDE2 de dec {preR}').replace('CDE dec 0 9n',f'CDE dec 0 {10000*preC/(10000+preR)}')
    if detector:
        control=f'''CSCHP band sc 82n
RSCHP sc 0 10k
BRECT rect 0 V=abs(V(sc))
SPEAK rect ra rect env SPEAKMOD
RATT ra env {att}
CENV env 0 {cap}
RREL env 0 {release}
.model SPEAKMOD SW(RON=10 ROFF=1e12 VT=0 VH=1e-5)
BCTRL ctl 0 V=min({maxcv},max({detector_bias},{detector_bias}+{slope}*max(V(env)-0.1,0)))
'''
        if sense:
            control=control.replace('CSCHP band sc 82n',f'BPOST post 0 V=V(band)+{sense}*V(bde)\nCSCHP post sc 82n')
        net=net.replace(f'VCTRL ctl 0 {detector_bias}\n',control)
    return net
def measures(cfg, f, dbu, two_tone=False):
    amp=.775*np.sqrt(2)*10**(dbu/20);net=make_net(f,amp,**cfg)
    step=1/f/160;settle=.25;cycles=20
    if two_tone:
        bass=.775*np.sqrt(2)*10**(12/20)
        net=net.replace(f'VIN in 0 SIN(0 {amp} {f})',f'BINPUT in 0 V={bass}*sin(2*pi*60*time)+{amp}*sin(2*pi*{f}*time)')
        # 100 ms coherent window for 60Hz/1k; retain dense timestep.
        cycles=int(.1*f)
    start=np.ceil(max(settle,15/f)*f)/f
    end=start+(cycles+1)/f
    d=run(net,f'tran {step:.12g} {end:.12g} {start-1/f:.12g} {step/2:.12g}\nwrdata $OUT v(in) v(out) v(d) v(drv) v(ctl) v(g)')
    t=start+np.arange(cycles*160)/160/f
    a=np.array([np.interp(t,d[:,0],d[:,k]) for k in range(1,7)])
    spec=lambda y:np.abs(np.fft.rfft(y-y.mean()))
    sp=spec(a[1]);x=spec(a[0]);fund=sp[cycles];k=sp[2*cycles:21*cycles:cycles]/fund
    harm_n=max(0,min(19,int(20000/f)-1))
    k2=k[:harm_n:2];k3=k[1:harm_n:2]
    row={'sense':cfg.get('sense',0.),'slope':cfg.get('slope',.1425),'fb':cfg.get('fb',.46),'drive':cfg.get('drive',.14),'attack_R':cfg.get('att',3300),'release_R':cfg.get('release',1e6),'pre_shunt':cfg.get('preR',10000),'pre_cap':cfg.get('preC',18e-9),'hz':f,'dbu':dbu,'two_tone':int(two_tone),'out_gain_db':20*np.log10(fund/x[cycles]),'fet_gr_db':-20*np.log10(spec(a[2])[cycles]/spec(a[3])[cycles]),'thd_pct':100*np.linalg.norm(k[:harm_n]),'even_pct':100*np.linalg.norm(k2),'odd_pct':100*np.linalg.norm(k3),'odd_energy_pct':100*np.dot(k3,k3)/max(np.dot(k[:harm_n],k[:harm_n]),1e-40),'gate_vs_max':float(np.max(a[5])),'gate_vd_max':float(np.max(a[5]-a[2])),'fet_v_peak':float(np.max(abs(a[2]))),'ctl_min':float(np.min(a[4])),'ctl_max':float(np.max(a[4]))}
    for i, h in enumerate(k,2):row[f'K{i}_db']=20*np.log10(max(h,1e-20)) if i*f<=20000 else ''
    if two_tone:
        row.update(bass_gain_db=20*np.log10(sp[6]/x[6]),imd60_pct=100*np.hypot(sp[cycles-6],sp[cycles+6])/fund,imd120_pct=100*np.hypot(sp[cycles-12],sp[cycles+12])/fund)
    else:row.update(bass_gain_db='',imd60_pct='',imd120_pct='')
    return row
def save(path,rows):
    with open(P/path,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def execute(jobs,path):
    with ThreadPoolExecutor(max_workers=6) as pool:
        results=[]
        for i,r in enumerate(pool.map(lambda j:measures(*j),jobs)):
            results.append(r)
            if (i+1)%10==0:print(f'{path}: {i+1}/{len(jobs)}',flush=True)
    save(path,results)
    return results
if __name__=='__main__':
    configs=[dict(fb=fb,drive=dr) for fb,dr in itertools.product([.46,.48,.49,.50,.51,.52],[.14,.20,.26,.32])]
    # Compare identical dynamic detector, gain controls and 1 kHz levels; trim
    # and bias remain the same. Vary actual FET drain drive and feedback.
    execute([(cfg,1000,dbu) for cfg,dbu in itertools.product(configs,[4,12,18])],'gate_drive_sweep.csv')
