"""Matched-depth 20:1 endpoint tests for both independent timing choices."""
import argparse,json,sys,math
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from validate_reduced import Test,med,db,cross,P
def main():
 p=argparse.ArgumentParser();p.add_argument('--bench',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=True);T=Test(a.bench,a.out)
 base={'ratio':20,'level_tenth_dbu':-100,'attack_pct':100,'release_pct':0,'input_rotation':.69071484375,'output_rotation':.08310449306347707,'source_peak_v':.601728618318971}
 cache={}
 def tone(rot,output,active):
  r=base|{'input_rotation':rot,'output_rotation':output}
  key=rot,output,active
  if key not in cache:
   x=T.run(r,'tone',active,2000);corr=-10-db(np.std(x['input']))
   if abs(corr)>.005:r['source_peak_v']*=10**(corr/20);x=T.run(r,'tone',active,2000)
   cache[key]=(db(np.std(x['output'])),r['source_peak_v'])
  return cache[key]
 try:
  rot=brentq(lambda z:tone(z,base['output_rotation'],0)[0]-tone(z,base['output_rotation'],1)[0]-10,.35,.94,xtol=.0002)
  o=brentq(lambda z:tone(rot,z,0)[0]-10,.02,.4,xtol=.00002)
  base.update(input_rotation=rot,output_rotation=o,source_peak_v=tone(rot,o,0)[1])
 except Exception as e:
  (a.out/'factory_validation.json').write_text(json.dumps({'error':str(e),'validated':False}));return
 data=[]
 for scale in (1.,.65):
  for rel in (0,100):
   for attack in (0,100):
    r=base|{'release_pct':rel,'attack_pct':attack}
    try:
     q=T.timing(r,scale=scale);q['matched_10db_gr']=abs(q['high_gr_db']-10)<=.1
     q['release_factory_pass']=bool(q['matched_10db_gr'] and q['release_factory63_ms'] is not None and (q['release_factory63_ms']>=50 if rel==0 else q['release_factory63_ms']<=1100))
     x=T.run(r,'burstshort',1,20000,scale=scale);t=x['t'];y=abs(x['output']);peaks=np.flatnonzero((y[1:-1]>=y[:-2])&(y[1:-1]>y[2:]))+1
     first=int(peaks[0]);tail=peaks[peaks>first];last=int(tail[np.argmin(y[tail])]);q['scope_peak_to_min_us']=float((t[last]-t[first])*1e6);q['scope_min_capture_boundary']=bool(t[last]>.00095)
     q['attack_factory_pass']=bool(q['matched_10db_gr'] and not q['scope_min_capture_boundary'] and (q['scope_peak_to_min_us']<20 if attack==100 else q['scope_peak_to_min_us']>800))
    except Exception as e:q={'attack_pct':attack,'release_pct':rel,'release_scale':scale,'error':str(e)}
    data.append(q);print(json.dumps(q),flush=True)
 report={'fixture':base,'rows':data,'default_factory_validated':all(q.get('release_factory_pass') and q.get('attack_factory_pass') for q in data if q.get('release_scale')==1)}
 (a.out/'factory_validation.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
