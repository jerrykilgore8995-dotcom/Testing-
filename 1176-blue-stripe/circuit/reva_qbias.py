"""UREI 1 dB Q-bias calibration, actual 1 kHz 0 dBu source, loaded output."""
import os,json,math
import numpy as np
from scipy.optimize import brentq
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
os.chdir(SP)
s=Spice()
p=SP/'reva_qbias_bench.cir'
def level(b,out,actual=True):
    p.write_text(netlist(ratio=20,rotation=.5,output=out,bias=b,dbu=0,frequency=1000,gr=False,attack=1,release=0,components=True,psu=True,native_magnetic=True,fet_profile='onsemi_region',ratio_board='original'))
    s.source(p)
    if actual:
        s.cmd('save v(blue) v(cv) v(inp)')
        s.cmd('tran 10u .15 0 10u')
        t=s.vec('time')
        if t[-1]<.14999: raise RuntimeError('incomplete transient: '+str(s.log[-10:]))
        y=s.vec('v(blue)')
        ts=np.arange(.13,.15,1e-5)
        rms=np.sqrt(np.mean(np.interp(ts,t,y)**2))
    else:
        s.cmd('ac lin 1 1000 1000')
        rms=abs(s.vec('v(blue)')[0])*.775
    return 20*np.log10(rms/.775)
if __name__=='__main__':
    for b in [1,.35,.18,.1]:
        print(b,level(b,.5,False),flush=True)
    out=brentq(lambda o:level(1,o,False)-11,.01,.99)
    print('AC output rotation',out,flush=True)
    print('transient baseline',level(1,out),flush=True)
    out=brentq(lambda o:level(1,o)-11,max(.001,out-.08),min(.999,out+.08),xtol=1e-7)
    bias=brentq(lambda b:level(b,out)-10,.05,.35,xtol=1e-8)
    result=dict(input_rotation=.5,output_rotation=out,bias=bias,reference_dbu=level(1,out),calibrated_dbu=level(bias,out),source_dbu=0,ratio=20,attack_off=True,release_fastest=True)
    result['drop_db']=result['reference_dbu']-result['calibrated_dbu']
    print(result,flush=True)
    (P/'results'/'reva_qbias.json').write_text(json.dumps(result,indent=2)+'\n')
