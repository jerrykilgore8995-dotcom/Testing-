"""Fit control-only data from actual C1-open measurements.
Retain original group split: newly withheld refinement rows not training.
Use physical RC normalization, not log-time interpolation over controls.
"""
from pathlib import Path
import argparse,json,math
import numpy as np
from scipy.interpolate import PchipInterpolator,LinearNDInterpolator,NearestNDInterpolator
RATIOS=[4,8,12,20,'ALL']
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 rows=[];held=[]
 for f in a.data.glob('shard-*.json'):
  d=json.loads(f.read_text())
  for v in d['rows']:
   r=dict(zip(d['cols'],v))
   if r.get('group')=='new_holdout':held.append(r)
   else:rows.append(r)
 # 0.1dB table at reference input-pad equivalence. Outside the measured
 # range clamp to the rail limits; do not claim verified behavior there.
 lv=np.linspace(-40,20,601);cv=[];attack=[];release=[]
 def tr(r):
  v=r/100.;tail=5e6*(1-v);return .22e-6*(5e6*v+tail*270000/(tail+270000))
 for ratio in RATIOS:
  rs=[r for r in rows if r['ratio']==ratio or ratio=='ALL' and r['ratio']==0]
  groups={}
  for x in rs:
   for l,v,q in [(x['actual_high_input_dbu'],x['cv_high_v'],x['qbias_high_v']),(x['actual_low_input_dbu'],x['cv_pre_v'],x['qbias_pre_v'])]:
    if None not in (l,v,q):groups.setdefault(round(l*10)/10,[]).append(max(0.,v-q))
  xs=np.array(sorted(groups));ys=np.array([np.median(groups[k]) for k in xs])
  # fit reference gate-voltage shift, including actual low-level bias.
  cv.append(np.maximum(0,PchipInterpolator(xs,ys,extrapolate=False)(np.clip(lv,xs.min(),xs.max()))))
  # Attack surface sampled at 0.5 dB and 5% control, extending the measured
  # 4MHz gate response; prior 25us half-cycle measurements remain separate.
  ar=[r for r in rs if (r.get('attack_gate63_us') or 0)>0]
  ax=np.array([[r['level_tenth_dbu']/10,r['attack_pct'],r['release_pct']] for r in ar])
  av=np.array([r['attack_gate63_us'] for r in ar])
  # Normalize by attack path resistance, so extrapolation has defensible shape.
  def ta(a):
   b=25000*(1-a/100.);return 18.0+.22*(12000*b/(12000+b))
  atgrid=np.array(np.meshgrid(np.linspace(-20,20,81),np.linspace(0,100,21),np.linspace(0,100,5),indexing='ij')).reshape(3,-1).T
  if len(ar)>=4:
   try:
    z=av/ta(ax[:,1]);fn=LinearNDInterpolator(ax,z,fill_value=np.nan,rescale=True);pred=fn(atgrid);nn=NearestNDInterpolator(ax,z,rescale=True)(atgrid);pred=np.where(np.isfinite(pred),pred,nn)
   except Exception:pred=np.ones(len(atgrid))
  else:pred=np.ones(len(atgrid))
  attack.append(np.clip(pred*ta(atgrid[:,1]),3.,3000.))
  rr=[r for r in rs if (r['cv_release63_ms'] or 0)>0]
  rx=np.array([[r['level_tenth_dbu']/10,r['attack_pct'],r['release_pct']] for r in rr])
  rv=np.array([r['cv_release63_ms']/1000/tr(r['release_pct']) for r in rr])
  rgrid=np.array(np.meshgrid(np.linspace(-20,20,81),np.linspace(0,100,21),np.linspace(0,100,21),indexing='ij')).reshape(3,-1).T
  if len(rr)>=4:
   try:
    fn=LinearNDInterpolator(rx,rv,fill_value=np.nan,rescale=True);z=fn(rgrid);z=np.where(np.isfinite(z),z,1.)
   except Exception:z=np.ones(len(rgrid))
  else:z=np.ones(len(rgrid))
  release.append(np.clip(z,.25,4.))
 def emit(name,data):
  d=np.asarray(data,dtype=np.float32)
  return 'inline constexpr float '+name+'['+str(d.size)+']={\n'+',\n'.join(','.join(format(float(v),'.8g')+'f' if '.' in format(float(v),'.8g') or 'e' in format(float(v),'.8g') else format(float(v),'.8g')+'.0f' for v in line) for line in np.array_split(d.ravel(),(d.size+63)//64))+'\n};\n'
 a.out.write_text('#pragma once\nnamespace native1176::fit {\n'+emit('cv',cv)+emit('attackUs',attack)+emit('releaseResidual',release)+'}\n')
 np.savez_compressed(a.out.with_suffix('.npz'),cv=np.asarray(cv),attackUs=np.asarray(attack),releaseResidual=np.asarray(release))
 print('fit',len(rows),'direct timing training rows;',len(held),'reserved new holdouts; CV and timing tables',np.size(cv)+np.size(attack)+np.size(release),'floats')
if __name__=='__main__':main()
