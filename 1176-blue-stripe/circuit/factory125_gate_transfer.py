"""Independent static gain-vs-gate fixture for real capacitor feedback topology.
Q1 gate is not directly forced: CV is clamped to a DC value for the diagnostic,
allowing audio feedback through C1/R6 and R7/C6. All signal-path stages retained.
Use the measured -30 dBu step amplitude and controls, then compare the predicted
dynamic gain from actual gate traces with the full simulated output."""
import os,json,multiprocessing as mp
import numpy as np
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
def run(rel):
 os.chdir(SP);s=Spice()
 ref=next(x for x in json.loads((P/'results'/'factory125_2khz_timing.json').read_text()) if x['release']==rel)
 bias=json.loads((P/'results'/'factory125_qbias.json').read_text())['bias']
 path=SP/f'factory125_gate_transfer_{rel}.cir'
 freq=2000;low=ref['source_low_peak_v']
 base=netlist(ratio=20,rotation=ref['input_rotation'],output=ref['output_rotation'],bias=bias,attack=1,release=rel,components='esr',native_magnetic=True,ratio_board='factory_125',fet_profile='onsemi_region',gr=False,frequency=freq)
 base=base.replace(next(x for x in base.splitlines() if x.startswith('VIN ')),f'VIN SRC 0 SIN(0 {low:.12g} {freq}) AC 2')
 rows=[]
 for dc in np.linspace(-2.015,-1.875,57):
  path.write_text(base.replace('.end\n',f'VCLAMP CV 0 {dc:.12g}\n.end\n'))
  s.source(path);s.cmd('save v(blue) v(inp) v(grn) v(paout) v(xgr.gate) v(cv)')
  s.cmd('tran 15u .08 0 15u')
  t=s.vec('time');assert t[-1]>=.07998,s.log[-10:]
  ts=np.arange(.06,.08,1/(freq*96))
  def stats(n):
   y=np.interp(ts,t,s.vec('v('+n+')'))
   return [float(y.mean()),float(np.std(y)),float(np.max(abs(y-y.mean())))]
  row=dict(cv_clamp=float(dc),**{n:stats(n) for n in ['blue','inp','grn','paout','xgr.gate','cv']})
  rows.append(row)
 path.unlink(missing_ok=True)
 tr=np.genfromtxt(P/'results'/'factory125_traces'/f'20_1.0000_{rel:.4f}_-10_10_2000.csv',names=True,delimiter=',')
 tr=tr[tr['time_s']>=1.6]
 g=np.array([r['xgr.gate'][0] for r in rows]);y=np.array([r['blue'][1] for r in rows]);idx=np.argsort(g);g=g[idx];y=y[idx]
 pred=np.interp(tr['gate'],g,y)
 actual=tr['output_rms']
 final=actual[-1]
 target=.6321205588*final
 def cross(arr):
  k=np.flatnonzero(arr>=target)
  if len(k)==0:return None
  k=k[0]
  if k==0:return (tr['time_s'][k]-1.6)*1000
  return ((tr['time_s'][k-1]-1.6)+(target-arr[k-1])/(arr[k]-arr[k-1])*(tr['time_s'][k]-tr['time_s'][k-1]))*1000
 # Invert monotonic static curve to get actual gate voltage at factory output level.
 gate_at_target=float(np.interp(target,y[::-1],g[::-1]))
 errors_db=20*np.log10(np.maximum(pred,1e-10)/np.maximum(actual,1e-10))
 mask=tr['time_s']>1.62
 return dict(release=rel,static_transfer=rows,actual_t63_output_ms=ref['release63_final_ms'],static_gate_prediction_t63_ms=cross(pred),gate_v_at_output63=gate_at_target,initial_gate_v=ref['gate_high'],final_gate_v=ref['gate_final'],relative_remaining_gate_swing=(gate_at_target-ref['gate_final'])/(ref['gate_high']-ref['gate_final']),rms_dynamic_prediction_error_db=float(np.sqrt(np.mean(errors_db[mask]**2))),max_abs_prediction_error_db=float(np.max(abs(errors_db[mask]))))
if __name__=='__main__':
 with mp.Pool(2) as pool:rows=list(pool.imap_unordered(run,[0,1]))
 (P/'results'/'factory125_gate_transfer.json').write_text(json.dumps(rows,indent=2)+'\n')
 for r in rows:print(json.dumps({k:v for k,v in r.items() if k!='static_transfer'}),flush=True)
