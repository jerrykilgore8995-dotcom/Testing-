"""Full candidate timing grid. Model-validation regression, not hardware measurements.
5 ratios including ALL, 7 attack × 7 release electrical positions per ratio;
match 5.8dB actual incremental GR in each release case, 5.8dB high-state GR at 20kHz
for microsecond attack. Never label unmatched rows as valid."""
import os,sys,json,multiprocessing as mp
from build_closed_loop import P
from factory125_candidate_profile import prepare,candidate_netlist
import factory125_timing as timing
import factory125_attack as attack
MODE=sys.argv[1] if len(sys.argv)>1 else 'release'
RATIO=int(os.getenv('FACTORY125_RATIO','20'))
B=next(r['calibration_bias'] for r in json.loads((P/'results'/'factory125_discharge_sweep_selected.json').read_text()) if r.get('case')=='selected_5457_leak_3na')
def safe(j):
 timing.B=attack.B=B;timing.netlist=attack.netlist=candidate_netlist
 try:
  if MODE=='release':r=timing.job(j)
  else:r=attack.job(j)
  r['matched']=abs(r.get('match_error_db',r.get('gr_match_error_db',999)))<=.1
  r['device_profile']='selected_5457_fd333_upper_bound'
  return r
 except Exception as e:return {'ratio':j[0] or 'ALL','attack':j[1],'release':j[2],'error':repr(e),'matched':False}
if __name__=='__main__':
 prepare()
 jobs=[(RATIO,a/6,r/6,12,0,5.8,1000) for a in range(7) for r in range(7)] if MODE=='release' else [(RATIO,a/6,r/6,12,5.8) for a in range(7) for r in range(7)]
 dest=P/'results'/f'factory125_selected_grid_{MODE}_{RATIO}.json'
 rows=[]
 with mp.Pool(int(os.getenv('FACTORY125_WORKERS','2')),maxtasksperchild=3) as pool:
  for row in pool.imap_unordered(safe,jobs):
   rows.append(row);print(json.dumps(row),flush=True);dest.write_text(json.dumps(rows,indent=2)+'\n')
