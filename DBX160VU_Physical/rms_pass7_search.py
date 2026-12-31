"""Screen physical LM301 process/compensation estimates; external RMS module unchanged."""
import subprocess,concurrent.futures,re,json
from pathlib import Path
src=Path('lm301_die_pass5.lib').read_text()
def run(args):
 j,r,scale,tf=args
 n=f'lm301_v7g{j}'
 v=re.sub(r'RCOMP=\S+',f'RCOMP={r}',src)
 for name in ['PCJE','PCJC','NCJE','NCJC','PTF']:
  m=re.search(r'\b'+name+r'=([\d.e-]+)([pn]?)',v)
  old=float(m[1])*{'p':1e-12,'n':1e-9,'':1}[m[2]]
  v=v[:m.start()]+f'{name}={old*(tf if name=="PTF" else scale)}'+v[m.end():]
 Path(n+'.lib').write_text(v)
 try:
  out=subprocess.run(['python','rms_pass7_variants.py',n,'.001'],capture_output=True,text=True,timeout=12).stdout
  d=json.loads(out.splitlines()[-1]);d.update(r=r,scale=scale,tf=tf)
  print(json.dumps(d),flush=True)
 except Exception as e: print(json.dumps(dict(variant=n,r=r,scale=scale,tf=tf,error=str(e))),flush=True)
grid=[(r,c,t) for r in [.001,500,2500,10000] for c,t in [(.1,.1),(.3,1),(1,1),(3,3),(10,10)]]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as e:list(e.map(run,[(j,*x) for j,x in enumerate(grid)]))
