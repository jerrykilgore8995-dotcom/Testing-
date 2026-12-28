"""Independent dual-TL081 rectifier, physical LINK/TIME loading and LF351 buffer.
The TCV node is deliberately not named 'time': ngspice uses that token as scale.
"""
import argparse, subprocess
from pathlib import Path
import numpy as np
import csv
p=argparse.ArgumentParser();p.add_argument('--models',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--ngspice',required=True);p.add_argument('--runtime',type=Path);a=p.parse_args()
d=a.out.resolve();d.mkdir(exist_ok=True,parents=True);model=a.models.resolve()
base=(Path(__file__).resolve().parents[1]/'netlists/reference/e26.cir').read_text()
rect=base.split('* T6 precision rectifier and T7 summing amp; diode orientations verified.')[1].split('.ends E26PATH')[0].replace('GND','0')
f=d/'stereo_time.cir';dat=d/'stereo_time.dat'
f.write_text(f'''Dual independent detector/timing network
.include "{model}/TL081.301"
.include "{model}/LF351.lib"
V18 P18 0 17.88
VN18 N18 0 -17.88
V12 P12 0 12
VN12 N12 0 -12
.model DSW D(is=2.52n n=1.752 rs=.568 cjo=4p tt=4n)
.model DZ1V5 D(is=1n n=1.5 bv=1.5 ibv=1m)
.subckt RECT RECTIN LINK P18 N18 P12 N12 params:RATIO=1
{rect}
.ends RECT
XLEFT L LINK P18 N18 P12 N12 RECT
XRIGHT R LINK P18 N18 P12 N12 RECT
BL L 0 V=sin(2*pi*1000*time)*0.25*(time>0.01)*(time<0.15)
BR R 0 V=sin(2*pi*1731*time)*0.22*(time>0.01)*(time<0.15)
RA LINK TCV 82k
R13 TCV 0 3.3meg
RREL TCV 0 1.2meg
CREL TCV 0 .4465u
XBUF TCV TN1 P18 N18 BUF LF351
R14 BUF TN1 470k
R15 BUF METER 2k
RM METER 0 1k
D13 METER 0 DZ1V5
.options reltol=1e-5 abstol=1e-12 vntol=1e-7 method=gear
.control
tran 2u .22 0 2u
set wr_singlescale
set wr_vecnames
wrdata {dat} v(tcv) v(link) v(l) v(r)
quit
.endc
.end
''')
subprocess.run([a.ngspice,'-b',str(f)],check=True)
if a.runtime:
    x=np.loadtxt(dat,skiprows=1);y=np.loadtxt(a.runtime,delimiter=',');t=y[:,0];ref=-np.interp(t,x[:,0],x[:,1]);v=y[:,1]
    m=(t>.011)&(t<.149);err=v[m]-ref[m]
    with (d/'sidechain_stereo_timing_v11.csv').open('w') as out:
        w=csv.writer(out);w.writerow(['ms','spice_CV_V','runtime_CV_V','error_pct'])
        for ms in (20,40,80,100,149,170,210):
            k=np.argmin(abs(t-ms/1000));w.writerow([ms,ref[k],v[k],100*(v[k]/ref[k]-1)])
    print('Peak CV',max(ref),max(v),'Active trace normalized RMS error (%)',np.sqrt(np.mean(err**2))/max(ref[m])*100,'Max absolute error V',max(abs(err)))
