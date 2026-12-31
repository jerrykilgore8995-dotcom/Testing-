"""Isolate discharge paths without changing the factory profile or claiming
that the modified cases represent a real Rev A. Same drive and knob settings."""
import os,json,math,re,multiprocessing as mp
import numpy as np
from pathlib import Path
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
def case(args):
    variant,rel=args
    os.chdir(SP);s=Spice()
    r=next(x for x in json.loads((P/'results'/'factory125_factory_timing.json').read_text()) if x['attack']==1 and x['release']==rel)
    b=json.loads((P/'results'/'factory125_qbias.json').read_text())['bias']
    n=netlist(ratio=20,rotation=r['input_rotation'],output=r['output_rotation'],bias=b,attack=1,release=rel,components='esr',native_magnetic=True,ratio_board='factory_125',fet_profile='onsemi_region')
    lib=SP/'stage5_circuit_esr.lib';txt=lib.read_text()
    if variant=='c1-open':
        # Keep gate's DC path through R7; remove only the drain-to-gate coupling.
        k=txt.index('.subckt GR_CELL_125');l=txt.index('.ends GR_CELL_125',k)
        btxt=txt[k:l];btxt=re.sub(r'(?m)^C1 \S+ \S+ .+$','C1 GR C1B 1f',btxt)
        txt=txt[:k]+btxt+txt[l:]
    if variant=='meter-open':
        k=txt.index('.subckt METER_125');l=txt.index('.ends METER_125',k)
        txt=txt[:k]+txt[k:l].replace('R65 CV GM 3.9Meg','R65 CV GM 1e15')+txt[l:]
    if variant=='meter-open' and 'R65 CV GM 1e15' not in txt:
        txt=re.sub(r'(?m)^R65 CV GM .+$','R65 CV GM 1e15',txt)
    lib2=SP/f'factory125_isolation_{variant}_{rel}.lib';lib2.write_text(txt)
    n=n.replace('stage5_circuit_esr.lib',lib2.name)
    hi=r['source_high_peak_v'];lo=r['source_low_peak_v'];dur=13.6 if rel else 4.6
    n=n.replace(next(x for x in n.splitlines() if x.startswith('VIN ')),f'VAMP AMP 0 PWL(0 {lo} .599999999 {lo} .6 {hi} 1.599999999 {hi} 1.6 {lo} {dur} {lo})\nBINPUT SRC 0 V=V(AMP)*sin(2*pi*1000*time)')
    p=SP/f'factory125_isolation_{variant}_{rel}.cir';p.write_text(n);s.source(p)
    s.cmd('save v(blue) v(cv) v(xgr.gate) v(qbias) v(xmeter.gm)')
    s.cmd(f'tran 20u {dur} 0 20u');t=s.vec('time');assert t[-1]>=dur-2e-5,s.log[-10:]
    ts=(np.arange(int(dur*1000)*48)+.5)/48000;tm=(np.arange(int(dur*1000))+.5)/1000
    def data(n,dc=False):
        a=np.interp(ts,t,s.vec('v('+n+')')).reshape(-1,48)
        return a.mean(1) if dc else np.sqrt(np.mean((a-a.mean(1)[:,None])**2,axis=1))
    hold=(tm>1.5)&(tm<1.6);tail=tm>dur-.1;rm=tm>=1.6;tr=tm[rm]-1.6
    res={'variant':variant,'release':rel}
    for n in ['cv','xgr.gate','blue']:
        y=data(n,n!='blue');start=float(y[hold].mean()) if n!='blue' else float(y[rm][1]);finish=float(y[tail].mean());threshold=start+.6321205588*(finish-start)
        k=np.flatnonzero((y[rm]>=threshold) if finish>start else (y[rm]<=threshold))
        res[n]={'start':start,'final':finish,'t63_ms':float(tr[k[0]]*1e3) if len(k) else None}
    res['high_output_dbu']=float(20*np.log10(data('blue')[hold].mean()/.775))
    p.unlink();lib2.unlink();return res
if __name__=='__main__':
    jobs=[(v,r) for v in ['baseline','c1-open','meter-open'] for r in [0,1]]
    with mp.Pool(4) as pool:
        rows=[]
        for r in pool.imap_unordered(case,jobs):
            rows.append(r);print(json.dumps(r),flush=True)
    (P/'results'/'factory125_isolation.json').write_text(json.dumps(rows,indent=2)+'\n')
