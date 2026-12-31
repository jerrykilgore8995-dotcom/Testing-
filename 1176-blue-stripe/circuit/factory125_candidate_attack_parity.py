import json,subprocess,concurrent.futures,numpy as np,sys
from scipy.interpolate import CubicSpline
from pathlib import Path
rows=json.load(open(sys.argv[1]))
def job(x,fs):
 ratio=0 if x['ratio']=='ALL' else x['ratio']
 ts=np.arange(20000,120000)*.25e-6+.125e-6
 status=[]
 def run(rot,amp,gr):
  cmd=['/tmp/factory125_attack_native_level',str(ratio),str(rot),str(x['attack']),str(x['release']),str(amp),str(fs),str(gr)]
  p=subprocess.run(cmd,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stderr)
  status.append(p.stderr.strip())
  trace=np.genfromtxt(p.stdout.splitlines(),delimiter=',',names=True)
  y=CubicSpline(trace['time'],trace['y'])(ts)
  lev=np.max(np.abs(y.reshape(-1,100)),axis=1)
  v=trace['inp'][trace['time']>=.028];db=20*np.log10(np.sqrt(np.mean((v-v.mean())**2))/.775)
  return lev,db
 def pair(rot,amp):
  off,db=run(rot,amp,0)
  if abs(db-12)>.01:
   amp*=10**((12-db)/20);off,db=run(rot,amp,0)
  on,lvl=run(rot,amp,1)
  gain=20*np.log10(np.maximum(on,1e-20)/np.maximum(off,1e-20))
  return float(-np.mean(gain[-100:])),gain,off,lvl,amp
 target=x["steady_gr_db"];lo=max(0,x['input_rotation']-.06);hi=min(1,x['input_rotation']+.06);rot=x['input_rotation'];amp=x['source_peak_v'];best=None
 for k in range(12):
  g,gain,off,lvl,amp=pair(rot,amp)
  if best is None or abs(g-target)<abs(best[0]-target):best=g,gain,off,lvl,amp,rot
  if abs(g-target)<=.012:break
  if g>target:hi=rot
  else:lo=rot
  rot=(lo+hi)*.5
 g,gain,off,lvl,amp,rot=best
 eligible=(off>np.max(off)*.2)&(gain<=-.6321205588*g)
 k=np.flatnonzero(eligible);t=(k[0]+.5)*25 if len(k) else None
 return dict(ratio=x['ratio'],attack=x['attack'],release=x['release'],fs=fs,solver_failures=sum(int(s.split('failures=')[1].split()[0]) for s in status),native_input_rotation=rot,native_input_dbu=lvl,native_steady_gr_db=g,spice_steady_gr_db=x['steady_gr_db'],native_error_db=g-target,matched=bool(abs(g-target)<=.02 and abs(lvl-12)<=.05),native_attack63_us=t,spice_attack63_us=x['attack63_from_uncompressed_us'],error_us=None if t is None else t-x['attack63_from_uncompressed_us'])
res=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:
 futures={e.submit(job,x,fs):(x,fs) for x in rows for fs in [88200,176400]}
 for future in concurrent.futures.as_completed(futures):
  try:r=future.result()
  except Exception as ex:
   x,fs=futures[future];r={'ratio':x['ratio'],'attack':x['attack'],'release':x['release'],'fs':fs,'error':repr(ex),'matched':False}
  print(json.dumps(r),flush=True);res.append(r)
  Path(sys.argv[2]).write_text(json.dumps(res,indent=2))
