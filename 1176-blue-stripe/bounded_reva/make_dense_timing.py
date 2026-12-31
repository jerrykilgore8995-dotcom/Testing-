"""Numerically instantiate the entire 20,453,005-condition prediction grid.
This validates table quantization, NOT independent circuit measurements."""
import argparse,json,struct
from pathlib import Path
import numpy as np
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
RATIOS=[4,8,12,20,'ALL'];N=5*401*101*101
def rc(r):
 x=r/100.;tail=5e6*(1-x);return .22e-6*(5e6*x+tail*270000/(tail+270000))
def ra(a):
 b=25000*(1-a/100.);return 18+.22*(12000*b/(12000+b))
def quant(v,lo,hi):
 v=np.clip(v,lo,hi);q=np.rint(np.log(v/lo)/np.log(hi/lo)*65535).astype('<u2')
 dec=lo*np.exp(q.astype(float)/65535*np.log(hi/lo));return q,float(np.max(abs(dec-v)/v))
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 rows=[]
 for f in a.data.glob('shard-*.json'):
  d=json.loads(f.read_text());rows.extend(dict(zip(d['cols'],r)) for r in d['rows'])
 rows=[r for r in rows if r.get('group')!='new_holdout']
 attack=np.memmap(a.out.with_suffix('.attack.tmp'),dtype='<u2',mode='w+',shape=(N,));rel=np.memmap(a.out.with_suffix('.release.tmp'),dtype='<u2',mode='w+',shape=(N,))
 report={'conditions':N,'classification':'model_prediction_grid_not_direct_measurements','max_quantization_relative_error_attack':0.,'max_quantization_relative_error_release':0.,'attack_interpolation_supported':0,'release_interpolation_supported':0,'attack_extrapolated_or_nearest':0,'release_physics_only_fallback':0}
 k=0
 for ratio in RATIOS:
  rs=[r for r in rows if r['ratio']==ratio or ratio=='ALL' and r['ratio']==0]
  ar=[r for r in rs if (r.get('attack_gate63_us') or 0)>0];rr=[r for r in rs if (r.get('cv_release63_ms') or 0)>0]
  ax=np.array([[r['level_tenth_dbu']/10,r['attack_pct'],r['release_pct']] for r in ar]);av=np.array([r['attack_gate63_us'] for r in ar])/ra(ax[:,1])
  rx=np.array([[r['level_tenth_dbu']/10,r['attack_pct'],r['release_pct']] for r in rr]);rv=np.array([r['cv_release63_ms']/1000/rc(r['release_pct']) for r in rr])
  af=LinearNDInterpolator(ax,av,fill_value=np.nan,rescale=True);an=NearestNDInterpolator(ax,av,rescale=True);rf=LinearNDInterpolator(rx,rv,fill_value=np.nan,rescale=True)
  for chunk in np.array_split(np.arange(-200,201),4):
   v=np.array(np.meshgrid(chunk/10,np.arange(101),np.arange(101),indexing='ij')).reshape(3,-1).T
   z=af(v);valid=np.isfinite(z);report['attack_interpolation_supported']+=int(valid.sum());report['attack_extrapolated_or_nearest']+=int((~valid).sum())
   z[~valid]=an(v[~valid]);at=np.clip(z*ra(v[:,1]),3,3000)
   z=rf(v);valid=np.isfinite(z);report['release_interpolation_supported']+=int(valid.sum());report['release_physics_only_fallback']+=int((~valid).sum())
   z[~valid]=1.;rt=np.clip(z,.25,4.)
   atq,ae=quant(at,3,3000);rtq,re=quant(rt,.25,4)
   attack[k:k+len(v)]=atq;rel[k:k+len(v)]=rtq;k+=len(v)
   report['max_quantization_relative_error_attack']=max(report['max_quantization_relative_error_attack'],ae)
   report['max_quantization_relative_error_release']=max(report['max_quantization_relative_error_release'],re)
   print('grid',ratio,int(chunk[0]),int(chunk[-1]),k,flush=True)
 assert k==N
 with open(a.out,'wb') as f:
  f.write(struct.pack('<8sQ',b'REVA20M1',N));attack.tofile(f);rel.tofile(f)
 del attack,rel;a.out.with_suffix('.attack.tmp').unlink();a.out.with_suffix('.release.tmp').unlink()
 a.out.with_name('grid_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
