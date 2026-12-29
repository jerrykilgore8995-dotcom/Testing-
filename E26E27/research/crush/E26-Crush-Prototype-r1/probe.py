from pathlib import Path
import subprocess, numpy as np
from concurrent.futures import ThreadPoolExecutor
import csv, itertools, math, tempfile, os
P=Path(__file__).resolve().parent
EXE=os.environ.get('NGSPICE','ngspice')
# InterFET CTC-023, p11. MFG metadata omitted (not an ngspice parameter).
MODEL='.model J5457 NJF(VTO=-1.25 BETA=1.04m LAMBDA=30.8m CGD=3.58p CGS=3.58p PB=3.99 IS=95.6f)'
def run(text,commands):
    with tempfile.TemporaryDirectory(dir=P) as tmp:
        p=Path(tmp);out=p/'out.dat';deck=p/'probe.cir'
        deck.write_text('CRUSH experimental 2N5457 circuit\n'+text+'\n'+MODEL+'\n.options reltol=1e-6 abstol=1e-12 vntol=1e-8\n.control\nset noaskquit\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\n'+commands.replace('$OUT',str(out))+'\nquit\n.endc\n.end\n')
        proc=subprocess.run([EXE,'-b',str(deck)],capture_output=True,text=True)
        if proc.returncode or not out.exists() or 'Error:' in proc.stderr:raise RuntimeError(proc.stdout[-1200:]+proc.stderr[-1200:])
        return np.loadtxt(out,skiprows=1)
def circuit(f=1000,amp=1.737,drive=.06,fb=.25,bias=-1.1,rs=2200,hp=1,tilt=True,in_sig=None):
    # HP1 = 200 Hz, HP2 = two 129 Hz poles (-3 dB near 200 Hz).
    hpc='82n' if hp==1 else '120n'
    s=f'''VIN in 0 {in_sig or f'SIN(0 {amp} {f})'}
C1 in h1 {hpc}
R1 h1 0 10k
E1 b1 0 h1 0 1
'''
    if hp==2:s+='C2 b1 h2 120n\nR2 h2 0 10k\nE2 band 0 h2 0 1\n'
    else:s+='E2 band 0 b1 0 1\n'
    s+=f'''RPRE band pre 10k
CPRE band pre 18n
RP2 pre 0 10k
EDRV drv 0 pre 0 {drive*2}
RSER drv d {rs}
VCTRL ctl 0 {bias}
EGF gb 0 VALUE={{V(ctl)+{fb}*V(d)}}
RG gb g 10k
JF d g 0 J5457
BDIFF diff 0 V=(V(d)-V(drv))/{drive}
RDE diff de 10k
RDE2 de dec 10k
CDE dec 0 9n
EDE bde 0 de 0 1
BSUM sum 0 V=V(in)+V(bde)
'''
    if tilt:s+='RT sum t 2.2k\nCT sum t 33n\nRB t 0 10k\nEOUT out 0 t 0 1.22\n'
    else:s+='EOUT out 0 sum 0 1\n'
    return s
def calib(rs,drive,fb):
    # DC derivative near zero, same topology core, voltage gain calibration at low signal.
    s=f'''VIN drv 0 0
RSER drv d {rs}
VCTRL ctl 0 -1.15
EGF gb 0 VALUE={{V(ctl)+{fb}*V(d)}}
RG gb g 10k
JF d g 0 J5457
'''
    d=run(s,'dc VIN -.001 .001 .002 VCTRL -1.249 -.3 .001\nwrdata $OUT v(ctl) v(d)')
    b=d[0::2,1];gain=(d[1::2,2]-d[0::2,2])/.002
    return [float(np.interp(10**(-gr/20),gain[::-1],b[::-1])) for gr in (0.5,3,6)]
def tone(f,dbu,dr,fb,bias,rs,hp,tilt=True):
    amp=.775*np.sqrt(2)*10**(dbu/20)
    # 30 cycles minimum. Coherent final 20 cycles, 256 samples/cycle.
    period=1/f; step=period/256; start=max(9,int(np.ceil(.025*f))); ncycles=start+21
    cir=circuit(f,amp,dr,fb,bias,rs,hp,tilt)
    d=run(cir,f'tran {step:.12g} {ncycles*period:.12g} {max(0,(start-1)*period):.12g} {step/2:.12g}\nwrdata $OUT v(in) v(out) v(d) v(drv) v(ctl) v(g)')
    t=(np.arange(20*256)/256/f+start/f)
    y=np.interp(t,d[:,0],d[:,2]);x=np.interp(t,d[:,0],d[:,1]);v=np.interp(t,d[:,0],d[:,3]);drive=np.interp(t,d[:,0],d[:,4])
    sp=np.abs(np.fft.rfft(y-y.mean()));fund=sp[20]
    k=sp[40:401:20]/fund
    def mag(v):return abs(np.fft.rfft(v-v.mean())[20])
    return dict(f=f,dbu=dbu,drive=dr,feedback=fb,bias=bias,rs=rs,hp=hp,tilt=int(tilt),output_gain_db=20*np.log10(fund/mag(x)),fet_gr_db=-20*np.log10(mag(v)/mag(drive)),thd_pct=100*np.linalg.norm(k),thd_20k_pct=100*np.linalg.norm(k[:max(0,min(19,int(20000/f)-1))]),k2_db=20*np.log10(max(k[0],1e-20)),k3_db=20*np.log10(max(k[1],1e-20)),k4_db=20*np.log10(max(k[2],1e-20)),k5_db=20*np.log10(max(k[3],1e-20)),fet_peak_v=max(abs(v)),gate_min=min(d[:,6]),gate_max=max(d[:,6]))
def save(results,filename):
    with open(P/filename,'w') as f:
      w=csv.DictWriter(f,fieldnames=results[0].keys());w.writeheader();w.writerows(results)
if __name__=='__main__':
    jobs=[];biases={}
    for rs in (1000,2200,4700):
      biases[rs]=calib(rs,.06,.25)
      print('Biases',rs,biases[rs],flush=True)
      for dr,fb,gr,dbu in itertools.product([.04,.08,.12],[0.,.25,.5],[3,6],[4,12,18]):
        jobs.append((1000,dbu,dr,fb,biases[rs][1 if gr==3 else 2],rs,1,True))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(lambda x:tone(*x),jobs))
    save(results,'core.csv')
    for rs in (1000,2200,4700):
      sub=[r for r in results if r['rs']==rs and r['dbu']==4 and r['drive']==.08]
      print('R',rs,[(r['feedback'],round(r['fet_gr_db'],2),round(r['thd_pct'],3),round(r['output_gain_db'],2)) for r in sub],flush=True)
