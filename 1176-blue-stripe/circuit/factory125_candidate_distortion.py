"""Static gain-cell distortion with original C1 audio feedback vs intentionally
opened C1, matched 10 dB electrical gain attenuation. CV clamped for diagnostic
only; no detector envelope distortion included. Physical input near -10 dBu,
2kHz, real signal-path amplifiers and output magnetics."""
import os,json,re,multiprocessing as mp
import numpy as np
from scipy.optimize import brentq
from build_closed_loop import netlist,SP,P
from factory125_candidate_profile import prepare,candidate_netlist,CIRCUIT
from ngspice_runner import Spice
def run(profile):
 os.chdir(SP);s=Spice()
 if profile=='selected':
  r=next(x for x in json.loads((P/'results'/'factory125_discharge_sweep_selected.json').read_text()) if x['case']=='selected_5457_leak_3na' and x['release']==0)
  b=r['calibration_bias'];make=candidate_netlist
 else:
  r=next(x for x in json.loads((P/'results'/'factory125_2khz_timing.json').read_text()) if x['release']==0)
  b=json.loads((P/'results'/'factory125_qbias.json').read_text())['bias'];make=netlist
 base=make(ratio=20,rotation=r['input_rotation'],output=r['output_rotation'],bias=b,attack=1,release=0,components='esr',native_magnetic=True,ratio_board='factory_125',fet_profile='onsemi_region',gr=False,frequency=2000)
 hi=r['source_high_peak_v']
 base=base.replace(next(x for x in base.splitlines() if x.startswith('VIN ')),f'VIN SRC 0 SIN(0 {hi:.12g} 2000) AC 2')
 cell=CIRCUIT if profile=='selected' else 'stage5_circuit_esr.lib'
 opened=f'factory125_distortion_open_{profile}.lib'
 txt=(SP/cell).read_text();i=txt.index('.subckt GR_CELL_125');j=txt.index('.ends GR_CELL_125',i)
 (SP/opened).write_text(txt[:i]+re.sub(r'(?m)^C1 C1i C1B .+$','C1 C1i C1B 1f',txt[i:j])+txt[j:])
 path=SP/f'factory125_distortion_{profile}.cir'
 rows=[]
 for mode in ['connected','open']:
  n=base if mode=='connected' else base.replace(cell,opened)
  def measure(cv,step=5e-6):
   path.write_text(n.replace('.end\n',f'VCLAMP CV 0 {cv:.12g}\n.end\n'))
   s.source(path);s.cmd('save v(blue) v(inp) v(grn) v(xgr.gate)');s.cmd(f'tran {step} .08 0 {step}')
   t=s.vec('time');assert t[-1]>=.08-step,s.log[-10:]
   ts=.06+(np.arange(40*128)+.5)/(2000*128)
   def stats(k):
    v=np.interp(ts,t,s.vec('v('+k+')'))
    h=np.fft.rfft(v)/len(v)*2
    har=abs(h[np.arange(1,21)*40]);return dict(rms=float(np.std(v)),dc=float(np.mean(v)),thd_percent=float(np.linalg.norm(har[1:])/har[0]*100),harmonics_dbc=[float(20*np.log10(max(1e-20,x/har[0]))) for x in har])
   return {k:stats(k) for k in ['blue','inp','grn','xgr.gate']}
  off=measure(-3)
  def err(cv):return 20*np.log10(off['blue']['rms']/measure(cv)['blue']['rms'])-10
  cv=brentq(err,-2.1,-1.5,xtol=5e-6)
  d=measure(cv,1e-6)
  rows.append(dict(profile=profile,c1=mode,cv=cv,actual_gr_db=float(20*np.log10(off['blue']['rms']/d['blue']['rms'])),actual_input_dbu=float(20*np.log10(d['inp']['rms']/.775)),**d))
 path.unlink(missing_ok=True);(SP/opened).unlink(missing_ok=True)
 return rows
if __name__=='__main__':
 prepare()
 with mp.Pool(2) as pool:rows=sum(pool.map(run,['baseline','selected']),[])
 (P/'results'/'factory125_candidate_distortion.json').write_text(json.dumps(rows,indent=2)+'\n')
 for r in rows:print(json.dumps({k:r[k] for k in ['profile','c1','cv','actual_gr_db','actual_input_dbu']}|{'gain_cell_thd_percent':r['grn']['thd_percent'],'output_thd_percent':r['blue']['thd_percent']}),flush=True)
