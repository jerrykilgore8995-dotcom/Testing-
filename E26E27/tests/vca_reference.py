"""Experimental DC MNA of dbx 340140-02 with explicit provisional devices.
Solver checks topology and produces candidate calibration data, not actual THD.
No manufacturer models. Persistent results must retain the provisional label."""
import numpy as np
from scipy.optimize import root, least_squares
from pathlib import Path
import re, csv
NET=Path(__file__).resolve().parents[1]/'netlists'/'dbx202c.cir'
RSEL={'RS1':76097.,'RS5':15000.,'RS6':100000.,'RS14':100000.,'RS18':100000.,'RS21':100000.}
def number(s):
    if s.startswith('{'):return RSEL[s[1:-1]]
    return float(s[:-1])*{'k':1e3,'p':1e-12}[s[-1]] if s[-1] in 'kp' else float(s)
rows=[l.split() for l in NET.read_text().splitlines() if l and l[0] in 'RQJD']
nodes=sorted(set(n for r in rows for n in r[1:-1]) - {'GND','VP','VN','OUT','EC'})
index={n:i for i,n in enumerate(nodes)}
VT=0.02585
# branch current positive from n1 to n2
def op(x, ec=0., iin=0., sym=0., rail=15., report=False):
    v=dict(zip(nodes,x));v.update(GND=0.,VP=rail,VN=-rail,OUT=0.,EC=ec)
    k={n:0. for n in v}
    def branch(n1,n2,i):
        k[n1]+=i;k[n2]-=i
    def ej(v):
        # C1 continuation above high current prevents exponential overflow.
        a=v/VT
        return np.expm1(min(a,28)) + np.exp(28)*max(a-28,0.)
    for r in rows:
        kind=r[0][0]
        if kind=='R':
            _,a,b,z=r;branch(a,b,(v[a]-v[b])/number(z))
        elif kind=='Q':
            _,c,b,e,m=r
            p=-1 if m in ('DBX142091','DBX142161') else 1
            bf=150. if m=='DBX142091' else 200.
            br=4.
            f=1e-14*ej(p*(v[b]-v[e]))
            z=1e-14*ej(p*(v[b]-v[c]))
            # Ebers Moll, approximate Early effect, no charge at DC.
            transport=(f-z)*(1+max(p*(v[c]-v[e]),0.)/100.)
            branch(c,e,p*transport)
            branch(b,e,p*f/bf)
            branch(b,c,p*z/br)
        elif kind=='J':
            _,d,g,s,m=r
            vd=v[d]-v[s];vg=v[g]-v[s];u=max(vg+2,0)
            # Illustrative JFET, same orientation as drawing.
            vd0=min(max(vd,0),u)
            branch(d,s,75e-6*(2*u*vd0-vd0**2)*(1+0.01*max(vd,0.)))
            branch(g,s,1e-12*ej(vg));branch(g,d,1e-12*ej(v[g]-v[d]))
        elif kind=='D':
            _,a,b,m=r;branch(a,b,2e-9*np.expm1(np.clip((v[a]-v[b])/(1.7*VT),-50,25)))
    k['IN']-=iin
    # external symmetry trim injected as current; nominal zero.
    k['SYM']-=sym
    # gmin small regularization, not component
    f=np.array([k[n]+1e-10*v[n] for n in nodes])*1000
    if report:return v,k
    return f
def initial():
    guess={ 'NUP':.65,'NLOW':-.65,'N1':.8,'ND':.7,'NB3':14.2,'NE3':14.85,'NE2':.05,
            'NB4':0.,'NB5':14.2,'NNEG':-.65,'NPOS':.65,'NM1':0.,'NM2':0.,
            'NM3':0.,'NM4':0.,'CPL':0.,'CPN':0.,'CBOT':0.,'CTOP':0.,'IN':0.,'SYM':0.,'BS4':0.}
    return np.array([guess.get(n,0.) for n in nodes])
def solve(x,ec=0.,iin=0.):
    f=lambda s:op(s,ec,iin)
    y=root(f,x,tol=1e-10)
    if np.max(np.abs(f(y.x)))>1e-6:
        y=least_squares(f,x,ftol=1e-12,xtol=1e-12,gtol=1e-12,max_nfev=400)
    residual=np.max(np.abs(f(y.x)))
    if residual>1e-5: raise RuntimeError(f'MNA failed residual {residual} mA')
    return y.x
def main():
    x=solve(initial())
    v,k=op(x,report=True)
    print('DC convergence maximum residual (mA):',max(abs(op(x))))
    print('DC voltages:',v)
    print('Current output A:',k['OUT'],'rails A:',k['VP'],k['VN'])
    for ec in [0.,.05,.1,.25,.5,1.]:
        x=solve(x,ec)
        z=solve(x,ec,1e-5)
        a=op(x,ec,report=True)[1]['OUT'];b=op(z,ec,1e-5,report=True)[1]['OUT']
        print('EC (V)',ec,'gain dB',20*np.log10(max(abs((b-a)/1e-5),1e-12)), 'offset uA', a*1e6)
if __name__=='__main__': main()
