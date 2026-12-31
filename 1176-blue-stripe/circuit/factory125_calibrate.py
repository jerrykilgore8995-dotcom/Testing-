"""Factory serial 125–216: Q-bias calibration and node diagnostics.
0 dBu at loaded input (not unloaded generator), 1 kHz, GR off; +11 then +10 dBu.
"""
import os,json,math
import numpy as np
from scipy.optimize import brentq
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
os.chdir(SP);s=Spice();p=SP/'factory125_cal_esr.cir'
def run(b,out,actual=False,ratio=20,gr=False,dbu=0,rotation=.5,rel=0,attack=1,duration=.12,components='esr'):
    def prep(d):
        p.write_text(netlist(ratio=ratio,rotation=rotation,output=out,bias=b,dbu=d,frequency=1000,gr=gr,attack=attack,release=rel,components=components,psu=False,native_magnetic=True,fet_profile='onsemi_region',ratio_board='factory_125'))
        s.source(p)
    prep(dbu)
    s.cmd('ac lin 1 1000 1000')
    input_ac=abs(s.vec('v(inp)')[0])
    # AC voltage source magnitude 2, unloaded; target terminal voltage.
    correction=-20*math.log10(input_ac)
    if actual:
        prep(dbu+correction)
        s.cmd('save v(blue) v(inp) v(cv) v(qbias) v(grn) v(paout) v(thresh) v(scin) v(xgr.gate) v(xmeter.gm) v(xmeter.sm) v(xdet.det) v(xdet.atw) v(xdet.rlw)')
        s.cmd(f'tran 5u {duration} 0 5u')
        t=s.vec('time');assert t[-1] >= duration-1e-6, s.log[-15:]
        ts=np.arange(duration-.04,duration,5e-6)
        def stat(n):
            y=np.interp(ts,t,s.vec('v('+n+')'));return float(y.mean()),float(np.sqrt(np.mean((y-y.mean())**2)))
        stats={n:stat(n) for n in ('blue','inp','cv','qbias','grn','paout','thresh','scin','xgr.gate','xmeter.gm','xmeter.sm','xdet.det','xdet.atw','xdet.rlw')}
        return 20*math.log10(stats['blue'][1]/.775),20*math.log10(stats['inp'][1]/.775),stats,dbu+correction
    return 20*math.log10(abs(s.vec('v(blue)')[0])/input_ac)+dbu
if __name__=='__main__':
    print('AC range',[(b,run(b,.1)) for b in [0,.02,.05,.1,.3,1]],flush=True)
    o=brentq(lambda o:run(1,o)-11,.005,.9)
    print('AC output',o,flush=True)
    o=brentq(lambda o:run(1,o,True)[0]-11,max(.001,o-.05),min(.99,o+.05),xtol=2e-6)
    b=brentq(lambda b:run(b,o,True)[0]-10,0,1,xtol=2e-6)
    off=run(1,o,True);on=run(b,o,True)
    r=dict(input_rotation=.5,output_rotation=o,bias=b,reference_dbu=off[0],calibrated_dbu=on[0],source_dbu=on[3],terminal_dbu=on[1],drop_db=off[0]-on[0],ratio=20,attack_off=True,release_fastest=True,nodes=on[2])
    print(r,flush=True)
    (P/'results'/'factory125_qbias.json').write_text(json.dumps(r,indent=2)+'\n')
