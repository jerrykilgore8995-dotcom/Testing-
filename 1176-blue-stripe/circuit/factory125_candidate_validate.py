"""Selected-device candidate, matched increment in actual output gain (10 dB)
for real program durations at the same -10/-30dBu electrical input.
Microsecond attack measured separately with matched 20 kHz carrier envelope.
All negative/unmatched cases retained. No production model changes."""
import os,json,multiprocessing as mp
from build_closed_loop import P
from factory125_candidate_profile import prepare,candidate_netlist
import factory125_timing as ft
import factory125_attack as fa
def case(args):
 profile,metric,setting,hold=args
 if profile=='selected':
  b=next(r['calibration_bias'] for r in json.loads((P/'results'/'factory125_discharge_sweep_selected.json').read_text()) if r.get('case')=='selected_5457_leak_3na')
  ft.B=fa.B=b
  ft.netlist=fa.netlist=candidate_netlist
 dest=P/'results'/'factory125_program_validation'/f'{profile}_{metric}_{setting}_{hold}'
 (dest/'results').mkdir(parents=True,exist_ok=True)
 ft.P=fa.P=dest
 try:
  if metric=='release':r=ft.job((20,1,setting,-10,-30,10,2000,True,hold))
  else:r=fa.job((20,setting,0,-10,10))
  return dict(profile=profile,metric=metric,**r)
 except Exception as e:return dict(profile=profile,metric=metric,setting=setting,hold=hold,error=repr(e))
if __name__=='__main__':
 prepare()
 jobs=[('selected','release',0,h) for h in [.01,.1,1.]] + [('selected','release',1,1.),('baseline','release',0,.01),('baseline','release',0,1.),('selected','attack',0,0),('selected','attack',1,0)]
 rows=[]
 with mp.Pool(5,maxtasksperchild=1) as pool:
  for r in pool.imap_unordered(case,jobs):
   rows.append(r);print(json.dumps(r),flush=True)
   (P/'results'/'factory125_candidate_validation.json').write_text(json.dumps(rows,indent=2)+'\n')
