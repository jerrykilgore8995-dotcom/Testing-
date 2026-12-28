"""Provisional full-topology charge-aware transient reference.
No original manufacturer device capacitances or reverse-transit data available.
Numerical device approximation, not SPICE model parity or hardware.
Implicit backward Euler on nodes; actual compensation C1, provisional
junction geometrical charge and forward base diffusion charge.
"""
from vca_reference import *
def charges(x,ec):
    v=dict(zip(nodes,x));v.update(GND=0.,VP=15.,VN=-15.,OUT=0.,EC=ec)
    q={n:0. for n in v}
    def cap(a,b,c):
        z=c*(v[a]-v[b]);q[a]+=z;q[b]-=z
    def charge(a,b,z):q[a]+=z;q[b]-=z
    cap('N1','NE3',560e-12)
    for r in rows:
        if r[0][0]=='Q':
            _,c,b,e,m=r;p=-1 if m in ('DBX142091','DBX142161') else 1
            cap(b,e,12e-12 if m=='DBX142091' else 8e-12)
            cap(b,c,5e-12 if m=='DBX142091' else 4e-12)
            tf=.8e-9 if m=='DBX142091' else .4e-9
            charge(b,e,p*tf*1e-14*np.expm1(np.clip(p*(v[b]-v[e])/VT,-50,28)))
        elif r[0][0]=='J':
            _,d,g,s,m=r;cap(g,s,6e-12);cap(g,d,3e-12)
        elif r[0][0]=='D':
            _,a,b,m=r;cap(a,b,3e-12)
    return q
def run(freq=1000.,ec=.5,rate=176400.,cycles=4,peak=.0005):
    dt=1/rate; x=solve(initial(),ec);n=round(cycles*rate/freq);out=[]
    for j in range(n):
        iin=peak*np.sin(2*np.pi*freq*j/rate);q0=charges(x,ec)
        def residual(z):
            q=charges(z,ec)
            return op(z,ec,iin)+1e3*np.array([q[name]-q0[name] for name in nodes])/dt
        y=root(residual,x,tol=1e-9)
        if max(abs(residual(y.x)))>1e-5:raise RuntimeError('transient MNA failed')
        x=y.x;q=charges(x,ec)
        v,k=op(x,ec,iin,report=True)
        output=k['OUT']+(q['OUT']-q0['OUT'])/dt
        out.append((j/rate,iin,output,v['IN'],max(abs(residual(x)))))
    return np.asarray(out)
if __name__=='__main__':
    p=Path(__file__).resolve().parents[1]/'documentation'
    data=run()
    np.savetxt(p/'vca_transient_provisional.csv',data,delimiter=',',header='time_s,input_A,output_A,input_V,max_residual_mA',comments='')
    print('provisional transient, 1 kHz 500uA peak, Ec=+0.5V, 176.4kHz')
    print('steps:',len(data),'max residual nA:',max(data[:,4])*1e6)
    # Least-squares sinusoidal fit last 2+ cycles, not a hardware result.
    a=data[len(data)//2:];t=a[:,0];y=a[:,2]
    basis=[np.ones_like(t)]
    for k in range(1,11):basis.extend([np.sin(2*np.pi*1000*k*t),np.cos(2*np.pi*1000*k*t)])
    fit=np.linalg.lstsq(np.array(basis).T,y,rcond=None)[0]
    h=np.hypot(fit[1::2],fit[2::2]);print('fundamental gain dB:',20*np.log10(h[0]/.0005))
    print('K2-K10 normalized to fundamental dB:',20*np.log10(np.maximum(h[1:]/h[0],1e-15)))
