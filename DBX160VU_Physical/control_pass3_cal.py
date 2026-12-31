"""Factory level trim on isolated control stage using actual prior 100Hz RMS observation.
Ratio sweep is electrical control slope only, not measured compressor ratio."""
from ngspice_runner import Spice
from pathlib import Path
import numpy as np,json
from scipy.optimize import brentq
s=Spice();p=Path('control_pass3_scratch.cir')
def calc(rms,lc,th=.001,rp=.575,rc=.7):
 p.write_text(f'''160VU factory control stage fixture
.include tl082.lib
.include period_board_models.lib
VP VP 0 15
VN VN 0 -15
VR RMSOUT 0 {rms}
.param LEVELCAL={lc} THPOS={th} RATIOPOS={rp} RATIOCAL={rc} R64SEL=1e12 R66SEL=1e12
.include control_160.inc
R48 DRIVE CTRL 200
R30 CTRL 0 200
R31 CTRL 0 24.9k
.options reltol=1e-5
.end
''')
 q=s.run(p,'op',['v(level)','v(ctrl)','v(rectout)','v(thsum)','v(thfb)','v(drive)'])
 return {k:float(v[0]) for k,v in q.items()}
data=json.load(open('accuracy_pass2_harmonics.json'))
reference=next(r['rmsout_mean'] for r in data if r['hz']==100 and r['db']==4)
target=-.011
lc=brentq(lambda l:calc(reference,l)['v(level)']-target,.001,.999)
print('factory level trim',lc,'RMS source',reference,calc(reference,lc),flush=True)
# These are extrapolated detector levels only, not physical low-level detector validation.
slope=(next(r['rmsout_mean'] for r in data if r['hz']==1000 and r['db']==-18 and r['threshold']==.999)-next(r['rmsout_mean'] for r in data if r['hz']==1000 and r['db']==4 and r['threshold']==.999))/22
for rp in [.5,.575,.6,.625,.75,.999]:
 for rc in [.001,.5,.999]:
  a=calc(reference+30*slope,lc,rp=rp,rc=rc);b=calc(reference-10*slope,lc,rp=rp,rc=rc)
  print(json.dumps(dict(ratio_pot=rp,ratio_cal=rc,ctrl_a=a['v(ctrl)'],ctrl_b=b['v(ctrl)'],ctrl_slope_mV_per_dB=1000*(b['v(ctrl)']-a['v(ctrl)'])/40)),flush=True)
