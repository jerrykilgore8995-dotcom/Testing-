"""Fit C1-connected analog transfer from original 2kHz preamp fundamentals.
C1-disconnected distortion is not used."""
import argparse,concurrent.futures,json,subprocess
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
R=[4,8,12,20,'ALL']
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--control',type=Path,required=True);p.add_argument('--bench',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
 a=p.parse_args();cv=np.load(a.control)['cv'];levels=np.linspace(-40,20,601);tests=[]
 for i in range(20):
  rows=[json.loads(s) for s in (a.reference/f'split-targets-shard-{i}'/'audio_reference_c1_connected.jsonl').read_text().splitlines()]
  tests.extend(r for r in rows if r.get('mode')==0 and r.get('test')=='tone' and r.get('frequency_hz')==2000 and r.get('active_gr')==1)
 def run(r):
  ratio=r['ratio'];ri=R.index(ratio);lev=r['actual_input_dbu']
  raw=float(np.interp(lev,levels,cv[ri]))
  args=[str(Path(a.bench).resolve()),str(ratio if ratio!='ALL' else 0),str(r['input_rotation']),str(r['output_rotation']),str(r['source_peak_v']),'2000',str(r['preamp_fundamental_vrms']),str(raw),'88200']
  try:
   p=subprocess.run(args,capture_output=True,text=True,timeout=180)
   if p.returncode:raise RuntimeError(f'{p.returncode}: {p.stderr[-500:]}')
   x=json.loads(p.stdout);x.update(ratio=ratio,level_dbu=lev,reference_thd_pct=r.get('THD_available_harmonics_pct'),reference_output_vrms=r.get('output_fundamental_vrms'))
  except Exception as e:x={'ratio':ratio,'level_dbu':lev,'raw_cv_shift':raw,'error':str(e)}
  return x
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
  rows=list(ex.map(run,tests))
 grid=np.linspace(0,5.5,1101);maps=[]
 for ratio in R:
  good=[x for x in rows if x['ratio']==ratio and 'error' not in x and x['relative_preamp_error']<.01]
  groups={0:[0.]}
  for x in good:
   k=round(x['raw_cv_shift'],5);groups.setdefault(k,[]).append(x['audio_cv_shift'])
  xx=np.array(sorted(groups)); yy=np.array([np.median(groups[k]) for k in xx])
  # Monotonic gain-cell control transfer through measured connected audio.
  yy=np.maximum.accumulate(yy)
  if len(xx)>=2:
   m=np.interp(grid,xx,yy);m=np.where(grid>xx[-1],yy[-1]+(grid-xx[-1]),m)
  else:m=grid
  maps.append(np.clip(m,0,5.5))
 flat=np.asarray(maps).ravel()
 def fs(x):
  s=format(float(x),'.8g');return s+('f' if '.' in s or 'e' in s else '.0f')
 a.output.write_text('#pragma once\nnamespace native1176::fit { inline constexpr float audioMap[5505]={\n'+',\n'.join(','.join(fs(v) for v in chunk) for chunk in np.array_split(flat,87))+'\n}; }\n')
 report={'calibration_points':len(rows),'successful_within_1_percent':sum('error' not in x and x['relative_preamp_error']<.01 for x in rows),'source':'C1-connected 2kHz fundamental, independent of C1-open timing','rows':rows}
 a.output.with_name('audio_transfer_calibration.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k!='rows'}))
if __name__=='__main__':main()
