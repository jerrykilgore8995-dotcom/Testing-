"""Nominal complex MNA loading/thermal-noise audit of E26 T2 and T4.
Original resistor/capacitor values. Single-pole NE5534 is a reduced
small-signal reference, not its manufacturer SPICE transistor model.
Finite A0 and GBW from TI SLOS070D. Open-loop Rout parameter is
illustrative; not attributed to TI. Exact external compensation
device behavior, opamp current noise and 1/f are not fully modeled.
"""
from pathlib import Path
import numpy as np
import csv
KB=1.380649e-23
class Network:
    def __init__(self,n):
        self.a=np.zeros((n,n),complex); self.b=np.zeros(n,complex);self.res=[]
    def y(self,a,b,g):
        for n,k in [(a,b),(b,a)]:
            if n>=0:
                self.a[n,n]+=g
                if k>=0:self.a[n,k]-=g
    def r(self,a,b,r):self.y(a,b,1/r);self.res.append((a,b,r))
    def c(self,a,b,c,w):self.y(a,b,1j*w*c)
    def i(self,a,b,i):
        if a>=0:self.b[a]+=i
        if b>=0:self.b[b]-=i
def analyze(f,stage,rout=50.,load=100000.,temperature=298.15):
    # nodes: source patch+, patch-, cap+ midpoint, cap- midpoint,
    # cap+ exit, cap- exit, opamp minus, plus, output
    w=2*np.pi*f;net=Network(9)
    a0=1e5;gbw=10e6;a=a0/(1+1j*f*a0/gbw)
    net.r(0,-1,47.);net.i(0,-1,1./47.)
    net.r(1,-1,10.)
    net.r(0,1,5000. if stage==2 else 15000.)
    for i,j,k in [(0,2,4),(1,3,5)]:
        net.c(i,j,10e-6,w);net.c(j,k,10e-6,w)
    net.r(4,6,30100);net.r(5,7,10000);net.r(7,-1,10000);net.c(7,-1,100e-12,w)
    net.r(8,6,30100);net.c(8,6,33e-12,w)
    net.r(8,-1,load)
    # Thevenin-controlled open-loop amplifier: current leaving output
    # equals (Vout - A*(Vplus-Vminus))/Rout.
    net.a[8,8]+=1/rout;net.a[8,7]-=a/rout;net.a[8,6]+=a/rout
    x=np.linalg.solve(net.a,net.b)
    # Independent thermal sources on each physical resistor, propagated
    # through same complex circuit. Exclude specified external driver R's?
    # Here they are included; output downstream load noise included.
    row=np.linalg.inv(net.a)[8]
    n2=0.
    for p,q,r in net.res:
        transfer=(row[p] if p>=0 else 0)-(row[q] if q>=0 else 0)
        n2+=4*KB*temperature/r*abs(transfer)**2
    # 4 nV/sqrtHz and 0.6 pA/sqrtHz @1kHz (ordinary NE5534, not A bin).
    # Input-noise source appears as voltage in controlled source; both current
    # generators enter physical input nodes, independent per datasheet.
    en=4e-9;ins=.6e-12
    n2+=abs(row[8]*a/rout*en)**2+(abs(row[6])**2+abs(row[7])**2)*ins**2
    isrc=(1-x[0])/47.
    return x[8],1/isrc-47.,max(abs(x[0]-x[2]),abs(x[2]-x[4]),abs(x[1]-x[3]),abs(x[3]-x[5])),np.sqrt(n2)
if __name__=='__main__':
    path=Path(__file__).resolve().parents[1]/'documentation'/'stage_ac_provisional.csv'
    with path.open('w') as o:
        writer=csv.writer(o);writer.writerow(['stage','Hz','gain_dB','phase_deg_inverting','input_impedance_mag_ohm','input_impedance_phase_deg','max_single_coupling_cap_V_peak_per_V_peak','noise_density_V_sqrtHz'])
        for stage in [2,4]:
            for f in [20,100,1000,5000,10000,20000]:
                h,z,v,n=analyze(f,stage)
                writer.writerow([stage,f,20*np.log10(abs(h)),np.angle(h,deg=True),abs(z),np.angle(z,deg=True),v,n])
    print(path.read_text())
