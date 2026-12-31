"""Compare direct 2x native MNA candidate to identical SPICE fixture.
Usage: python circuit/factory125_candidate_native_parity.py /path/to/native-exe
Build exe: g++ -std=c++17 -O3 -DNDEBUG -DREVA_FACTORY125_SELECTED_FD333
           realtime/factory125_native_timing.cpp -o native
"""
import json,sys,subprocess,concurrent.futures
from pathlib import Path
import numpy as np
from build_closed_loop import P
DEST=P/'results'/'factory125_selected_native';DEST.mkdir(exist_ok=True)
def run(r):
 out=DEST/f"release_{r['release']}.csv"
 args=[str(Path(sys.argv[1]).resolve()),'20',str(r['input_rotation']),str(r['output_rotation']),'1',str(r['release']),'2000',str(r['source_high_peak_v']),str(r['source_low_peak_v']),'88200']
 with out.open('w') as f:
  ret=subprocess.run(args,stdout=f,stderr=subprocess.PIPE,text=True)
 if ret.returncode:raise RuntimeError(ret.stderr)
 x=np.genfromtxt(out,delimiter=',',names=True);t=x['t'];y=x['output_rms'];m=t>=1.6;final=y[t>t[-1]-.1].mean()
 def cross(a,l,sgn):
  z=np.flatnonzero((a>=l) if sgn else (a<=l));return float((t[m][z[0]]-1.6)*1000) if len(z) else None
 pred=cross(y[m],.6321205588*final,True)
 gate=x['gate'];high=gate[(t>1.5)&(t<1.6)].mean();low=gate[t>t[-1]-.1].mean()
 g=cross(gate[m],high+.6321205588*(low-high),low>high)
 return dict(release=r['release'],spice_output_t63_ms=r['release63_final_ms'],native_output_t63_ms=pred,relative_error_percent=100*(pred/r['release63_final_ms']-1),spice_gate_t63_ms=r['gate63_ms'],native_gate_t63_ms=g,rate=88200,solver_status=ret.stderr.strip())
if __name__=='__main__':
 rows=[r for r in json.loads((P/'results'/'factory125_discharge_sweep_selected.json').read_text()) if r['case']=='selected_5457_leak_3na']
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:results=list(e.map(run,rows))
 print(json.dumps(results,indent=2))
 (P/'results'/'factory125_candidate_native_parity.json').write_text(json.dumps(results,indent=2)+'\n')
