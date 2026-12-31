"""Actual 100Hz carrier, 208 surrogate. Test each R36 for stable virtual ground
and low half-cycle asymmetry. COMP1 used as proxy, 209 comp pad not identified.
A DC-fixed-cap trim cannot be accepted without this test."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,re,json
base=Path('rms_pass7_fixture.cir').read_text()
def test(r):
 name=f'rms7ac_{r:g}';p=Path(name+'_scratch.cir')
 deck=re.sub(r'^R36 VP TRIM .*$',f'R36 VP TRIM {r}',base,flags=re.M)
 deck=deck.replace('.options method=gear maxord=1 reltol=1e-3 abstol=1e-10 vntol=1e-5 gmin=1e-9 trtol=10 itl4=150','.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6')
 p.write_text(deck)
 code=f"""from ngspice_runner import Spice
import numpy as np,json
s=Spice();s.source('{p}');s.cmd('op');s.cmd('save v(in) v(out) v(cap) v(x208.log) v(x208.comp1) v(x208.comp8)');s.cmd('tran 10u .02 0 10u');t=s.vec('time');v=s.vec('v(in)');q=t>.01;assert t[-1]>.01999
z=np.linspace(.01,.015,501);w=np.interp(z,t,s.vec('v(x208.comp1)'));w2=np.interp(z+.005,t,s.vec('v(x208.comp1)'));u=(w+w2)/2;odd=(w-w2)/2;even=u-np.mean(u);print(json.dumps(dict(r={r},points=len(t),input_peak=float(max(abs(v[q]))),cap_V=float(s.vec('v(cap)')[-1]),comp1_even_rms=float(np.std(even)),comp1_odd_rms=float(np.sqrt(np.mean(odd**2))))))"""
 try:
  o=subprocess.run(['python','-c',code],capture_output=True,text=True,timeout=22)
  d=json.loads(o.stdout.splitlines()[-1])
 except Exception as e:d=dict(r=r,error=str(e))
 print(json.dumps(d),flush=True)
with ThreadPoolExecutor(max_workers=4) as e:list(e.map(test,[8133.748466,12000,18000,22000,28000,32000,35000,38000,38300]))
