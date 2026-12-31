import itertools,subprocess,concurrent.futures,re,json
params=[(a,b,j) for a,b,j in itertools.product([5,15,30],[3,5,8,12],[15,50,150])]
def run(p):
 a,b,j=p
 try:
  t=subprocess.run(['python','lm301_die_bench.py',f'A21={a}',f'BP={b}',f'JBIAS={j}u'],capture_output=True,text=True,timeout=8)
  m=re.search(r'gain (\S+) BW (\S+) peak (\S+)',t.stdout);n=re.search(r'stop (\S+) out (\S+) slew (\S+)',t.stdout);i=re.search(r'i\(vin\) (\S+)',t.stdout)
  if m and n and i:
   g,bw,pk=map(float,m.groups());stop,out,slew=map(float,n.groups())
   return dict(a=a,b=b,j=j,bw=bw,pk=pk,out=out,slew=slew,bias=float(i.group(1)))
 except:pass
 return dict(a=a,b=b,j=j,failed=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
 for x in ex.map(run,params):print(json.dumps(x),flush=True)
