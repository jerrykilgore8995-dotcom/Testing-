"""Process sensitivity screen, not proprietary extracted parameters. Retain all printed resistor values.
Scan base spreading resistance and junction capacitance using physical model parameters only."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,re,itertools
s=Spice();lib=Path('lm723_pass7_fixed_candidate.lib').read_text();p=Path('lm723_pass9_screen_scratch.cir');m=Path('lm723_pass9_screen_scratch.lib')
base="""LM723 datasheet test
.include lm723_pass9_screen_scratch.lib
VCC VP 0 DC 12 AC 1
XREG VP VP 0 REF P N COMP OUT OUT OUT LM723_P6
R1 REF P 2.15k
R2 P 0 4.99k
R3 OUT N 1.502591k
C1 COMP N 100p
CREF P 0 {cap}
ILOAD OUT 0 .001
.temp 25
.options method=gear reltol=1e-5 abstol=1e-13
.end
"""
for rbN,rbP,cscale in itertools.product([30,100,200],[50,150,300],[.5,1,2]):
 d=lib
 for typ,rb in [('N723',rbN),('P723',rbP)]:
  def change(match):
   line=match.group();line=re.sub(r'RB=[^ )]+',f'RB={rb}',line)
   return re.sub(r'(CJ[EC])=([0-9.]+)p',lambda q:f'{q[1]}={float(q[2])*cscale}p',line)
  d=re.sub(fr'^\.model {typ} .*$',change,d,flags=re.M)
 m.write_text(d);vals=[]
 try:
  for cap in ['1e-15','5u']:
   p.write_text(base.format(cap=cap));s.source(p);s.cmd('op');v=float(s.vec('v(ref)')[0]);o=float(s.vec('v(out)')[0]);i=-float(s.vec('i(vcc)')[0]);s.cmd('ac dec 80 50 10000');f=s.vec('frequency').real;w=s.vec('v(out)');psrr=float(-20*np.log10(abs(w[np.argmin(abs(f-120))])));worst=float(-20*np.log10(max(abs(w))))
   s.cmd('noise v(out) vcc dec 100 100 10000');n=float(s.vec('onoise_total')[0])*1e6
   vals.append(dict(cap=cap,ref=v,out=o,i=i,psrr120=psrr,worst=worst,noise_uV=n))
  print(json.dumps(dict(rbN=rbN,rbP=rbP,cscale=cscale,results=vals)),flush=True)
 except Exception as e: print(json.dumps(dict(rbN=rbN,rbP=rbP,cscale=cscale,error=str(e)[:100])),flush=True)
