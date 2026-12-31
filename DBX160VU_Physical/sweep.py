from pathlib import Path
import numpy as np,re,sys,json
from scipy.optimize import brentq
from ngspice_runner import Spice
root=Path(__file__).resolve().parent
orig=(root/'dbx208.cir').read_text();s=Spice(); mode=sys.argv[1] if len(sys.argv)>1 else 'ti'
if mode!='ti':
 S=float(mode)
 gm=188.5e-6/S; lim=15e-6/S
 lm=f''' .subckt LM301 P N Y VP VN C1 C8
IBP P VN 250n
IBN N VN 250n
RIN P N 2meg
CIN P N 3p
BGM 0 C1 I={{max(-{lim},min({lim},{gm}*(v(P)-v(N))))}}
RDOM C1 0 1.061G
CDOM C1 0 2p
RREF C8 0 1
BCL C1 0 I={{0.001*(max(0,v(C1)-(v(VP)-2)/{S})+min(0,v(C1)-(v(VN)+2)/{S}))}}
BDRIVE Y0 0 V={{max(v(VN)+2,min(v(VP)-2,{S}*v(C1)))}}
RO Y0 Y 75
.ends LM301'''
 orig=re.sub(r'(?is)\.subckt LM301 P N Y VP VN C1 C8.*?\.ends LM301',lm.strip(),orig)
(root/'candidate.cir').write_text(orig)
def run(db,trim=8483.876,dc=None):
 src=f'VIN SRC 0 DC {dc}' if dc is not None else f'VIN SRC 0 SIN(0 {1.228*2**.5*10**(db/20)} 100)'
 p=root/'scratch.cir';p.write_text(f'''208 low current sweep
.include {root/'candidate.cir'}
.include {root/'models.lib'}
.options reltol=2e-4 abstol=1e-12 vntol=1e-7 method=gear
VP VP 0 15
VN VN 0 -15
{src}
R38 SRC IN 23.2k
R35 VP OUT 909k
R36 VP TRIM {trim}
R37 0 SYM 1.5meg
C15 CAP 0 22u
X1 IN OUT CAP TRIM SYM VP VN 0 DBX208
.end
''')
 q=s.run(p,'op' if dc is not None else 'tran 40u .9 .8 40u', ['v(out)'] if dc is not None else ['time','v(out)','v(x1.log)','v(in)'])
 if dc is not None:return float(q['v(out)'][0])
 t=q['time'];assert t[-1]>.899, (t[-1],s.log[-6:]);time=np.arange(.85,.9,4e-5);v=np.interp(time,t,q['v(out)']);return dict(db=db,out_mV=float(1000*v.mean()),ripple_mV=float(1000*np.ptp(v)),in_mV=float(1000*np.max(abs(q['v(in)']))))
try:trim=brentq(lambda r:run(0,r,dc=.001228)-run(0,r,dc=-.001228),8000,75000)
except Exception as e:print('TRIM FAIL',type(e).__name__,str(e)[:200]);trim=8483.876
print('TRIM',mode,trim,flush=True)
for db in [-60,-50,-40,-20,0,10]:
 try:print(mode,json.dumps(run(db,trim)),flush=True)
 except Exception as e:print(mode,db,'FAIL',str(e)[:200],flush=True)
