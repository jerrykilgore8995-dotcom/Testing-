"""Windowed coherent spectral sweep for the v0.19 Crush.
Usage: python tests/crush_aa_measure.py ./new_measure output.csv [./v18_measure]
Optional v18 executable compiled with E26_REFERENCE_ENGINE using the same
measurement harness against the complete v0.18 src directory.
"""
import numpy as np,subprocess,sys,csv
from scipy.signal.windows import blackmanharris
from concurrent.futures import ThreadPoolExecutor
new=sys.argv[1];out=sys.argv[2];old=sys.argv[3] if len(sys.argv)>3 else None
def run(arg):
 label,exe,stage,mode,f,d,spec=arg
 rate=176400 if stage=='stage' else 44100
 a=subprocess.run([exe,stage,str(rate),str(mode),str(spec),str(f),str(d),'-999','0','0','.3','0'],capture_output=True,check=True)
 z=np.frombuffer(a.stdout,np.float32).reshape(-1,2)[:,0].astype(float)
 w=blackmanharris(len(z),sym=False);sp=np.fft.rfft((z-z.mean())*w)*2/w.sum();k=int(f*.4)
 fund=sp[k];harm=np.array([sp[j*k]/fund for j in range(2,int(20000/f)+1)])
 s=abs(sp[:8001]).copy();s[:9]=0
 for j in range(k,len(s),k):s[max(j-4,0):j+5]=0
 p=s.argmax();db=lambda x:20*np.log10(max(1e-15,abs(x)/8.7067))
 return dict(exe=label,stage=stage,mode=mode,hz=f,dbu=d,spec=spec,fund_dbfs=db(fund),thd_pct=100*np.linalg.norm(harm),phase_deg=np.angle(fund,deg=True),spur_hz=p/.4,spur_dbfs=db(s[p]),spur_5400_dbfs=db(sp[2160]),failures=int(a.stderr.decode().split('failures=')[1].split(',')[0]))
jobs=[]
for m in (1,2,3):
 for f in range(7000,20001,500):
  for d in (4,12,18): jobs.append(('final',new,'stage',m,f,d,0))
for m in (1,2,3):
 for f in (50,100,200,1000,5000):
  for d in (4,18):
   jobs.append(('final',new,'stage',m,f,d,0))
   if old:jobs.append(('base',old,'stage',m,f,d,0))
for m in (1,2,3):
 for f in (16000,17500,19000,19500,20000):
  for d in (4,18):jobs.append(('final',new,'engine',m,f,d,3))
for m in (1,2,3):
 for spec in (2,4):jobs.append(('final',new,'engine',m,19000,18,spec))
with open(out,'w',newline='') as f, ThreadPoolExecutor(max_workers=3) as pool:
 writer=None
 for result in pool.map(run,jobs):
  if writer is None:writer=csv.DictWriter(f,fieldnames=list(result));writer.writeheader()
  writer.writerow(result);f.flush()
