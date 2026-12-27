"""Independent static nodal control-voltage audit. All ohms and nominal parts
from the ART schematic. No fit to the published attenuation annotation.
Uses SciPy Newton/bracket solves, not the runtime's reduced circuit.
"""
import numpy as np
from scipy.optimize import brentq
import csv
VT=.025852
def curr(v,is_,n=1):return is_*np.expm1(np.clip(v/(n*VT),-75,45))
def inv(i,is_,n=1):return n*VT*np.log1p(i/is_)
def gp(vbe,vbc,kind):
    if kind=="5088":is_,bf,br,ise,ne,vaf,ikf=5.911e-15,1122,1.271,5.911e-15,1.394,62.37,.01492
    else:is_,bf,br,ise,ne,vaf,ikf=650.6e-18,216.2,3.0,58.72e-15,1.829,115.7,1.079
    f=curr(vbe,is_);r=curr(vbc,is_)
    q=(1+np.sqrt(max(.01,1+4*f/ikf)))/2/max(.05,1-vbc/vaf)
    ib=f/bf+curr(vbe,ise,ne)+r/br
    ic=(f-r)/q-r/br
    return ic,ib
def zener_rev(i):
    if i<=0:return 0
    a,u,b,w,r=.26781032,3.7427297,.01689911,5.02351117,1.91835325
    i01=1e-5*np.exp(-u/a)
    i02=1e-3*np.exp(-w/b)
    return brentq(lambda v:i01*np.expm1(v/a)+1e-3*np.exp(np.clip((v-w)/b,-700,60))-i02-i,0,6)+r*i
def diode_parallel(I):
    return brentq(lambda v:v/4990+curr(v,2.52e-9,1.752)-I,0,4990*I) if I>0 else 0.
def branch(n,o):
    drive=n-o*2210/3210
    if drive<=0:return 0.
    return brentq(lambda i: i*1000*2210/3210+zener_rev(i)+diode_parallel(i)-drive,0,drive/(1000*2210/3210))
def q12(n,o,rail):
    b0=rail*6800/7800; rb=1000*6800/7800+10
    def resid(v):
        # Base and collector currents are self-consistent, including Rc.
        b=b0
        for _ in range(4):
            ic,ib=gp(v,b-n,"5088")
            b=b0-rb*ib
        ic,ib=gp(v,b-n-1.61*ic,"5088")
        return v+1000*(ic+ib)+rb*ib-(b0-o),ic,ib
    v=brentq(lambda v:resid(v)[0],-10,.9)
    return resid(v)[1:]
def q15(o,r,tail_node):
    ie=max(0,(o-r)/7800)
    def calc(v):
        e=(o+r)/2; b=e+v
        ic,ib=gp(v,b-tail_node,"5088")
        return ic+ib-ie,ic
    if ie>1e-12:return calc(brentq(lambda v:calc(v)[0],-.2,.9))[1]
    return 0.
def solve(cv,tail_node):
    n=-cv
    r=-9.53
    for i in range(8):
        o=brentq(lambda o:(n-o)/75000+n/1000+branch(n,o)+q12(n,o,r)[0],-14,0) if cv>0 else 0
        ic12,ib12=q12(n,o,r)
        # Q17 PNP current and base loading, including Q12 base current
        def rad(e):
            b=brentq(lambda b:b*(1/1000+1/2210)+.015-gp(e-b,-15-b,"4403")[1],-10.4,e+.1)
            ic,ib=gp(e-b,-15-b,"4403")
            # R60 current with actual Q12 base loading.
            base12=e*6800/7800-(1000*6800/7800)*ib12
            load=-e/2210+(max(0,o-e)/7800)+(o-e)/20000+(base12-e)/1000+(tail_node-e)/220000
            return ic+ib-load
        r=brentq(rad,-10.3,-9.05)
    return o,r,q15(o,r,tail_node),branch(n,o),ic12
if __name__=='__main__':
    print('B3_V,A5D_V,Q17_V,Q15_mA,D9_uA,Q12_uA')
    for v in [0,.025,.05,.075,.1,.15,.2,.25,.3,.4,.5,.6,.75,1]:
        o,r,i,z,q=solve(v,.2)
        print(f'{-v:.5f},{o:.5f},{r:.5f},{i*1000:.6f},{z*1e6:.5f},{q*1e6:.5f}')
