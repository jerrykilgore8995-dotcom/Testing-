"""SMPTE-style 50 Hz/7 kHz, amplitude 4:1. Prior fixed-rail full-board deck,
not the pass8 transistor OA6/209 candidate; provides a historical comparator."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,sys
db=float(sys.argv[1]);ratio=float(sys.argv[2]);th=float(sys.argv[3]);s=Spice()
deck=Path('full_160_die_fit_seeded.cir').read_text().replace('THPOS=.5 RATIOPOS=.75',f'THPOS={th} RATIOPOS={ratio}').replace('LEVELCAL=.5','LEVELCAL=.2001').replace('RATIOCAL=.7','RATIOCAL=.2123')
a=.775*np.sqrt(2)*10**(db/20)/2
deck=deck.replace('VINP INP0 0 DC 0 AC -.5 SIN(0 -.614 1000)\nVINM INM0 0 DC 0 AC .5 SIN(0 .614 1000)',f'VLO LO 0 SIN(0 {a*.8} 50)\nVHI HI 0 SIN(0 {a*.2} 7000)\nBP INP0 0 V={{-v(LO)-v(HI)}}\nBM INM0 0 V={{v(LO)+v(HI)}}')
p=Path(f'full_pass9_imd_{db:g}_{ratio:g}_{th:g}_scratch.cir');p.write_text(deck)
s.source(p);s.cmd('op');assert s.vec('v(vpv)')[0]>7 and s.vec('v(oa6vp)')[0]>10 and s.vec('v(oa6vn)')[0]<-10 and s.vec('v(muteg)')[0]<-5
s.cmd('tran 2u .16 .12 2u');t=s.vec('time');assert t[-1]>.1599
y=s.vec('v(outplus)')-s.vec('v(outminus)')
# Fourier projection on the coherent final 40ms, uniformly resampled at 500kHz.
tt=.12+np.arange(20000)*2e-6;x=np.interp(tt,t,y);h=np.abs(np.fft.rfft(x))*2/len(x);f=np.fft.rfftfreq(len(x),2e-6)
def amp(freq):return float(h[np.argmin(abs(f-freq))])
side=[amp(7000+50*k) for k in range(-10,11) if k!=0];carrier=amp(7000)
print(json.dumps(dict(input_equivalent_peak_dBu=db,ratio_pos=ratio,threshold=th,carrier_Vpk=carrier,low_Vpk=amp(50),imd_rss_pct=100*np.linalg.norm(side)/carrier,imd_arithmetic_pct=100*sum(side)/carrier,sideband_dBc=[20*np.log10(v/carrier) for v in side])),flush=True)
