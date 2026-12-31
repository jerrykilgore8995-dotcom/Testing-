#!/usr/bin/env python3
"""Validate the shipped core against independent C1-off timing and C1-on audio.
Direct tests and interpolation-grid verification are kept distinct."""
import argparse,io,json,math,subprocess,time
from pathlib import Path
import numpy as np
P=1-1/math.e
def rows(p):return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
def write(p,r):
 with p.open('a') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
def rms(x):return float(np.std(x))
def med(x):return float(np.median(x))
def db(x):return 20*math.log10(max(1e-20,x)/.775)
def cross(t,v,target,start,inc):
 ids=np.flatnonzero((t>=start)&((v>=target) if inc else (v<=target)))
 if not len(ids):return None
 i=int(ids[0])
 if i>0 and t[i-1]>=start and v[i]!=v[i-1]:
  return float(t[i-1]+(t[i]-t[i-1])*(target-v[i-1])/(v[i]-v[i-1])-start)
 return float(t[i]-start)
class Test:
 def __init__(self,exe,out,scale=1):self.exe=str(Path(exe).resolve());self.out=out;self.scale=scale;self.baselines={}
 def run(self,ref,test,active,f,sr=88200,scale=None):
  a=ref.get('attack_pct',100)/100;r=ref.get('release_pct',50)/100;ratio=ref['ratio'];level=ref['level_tenth_dbu']/10
  args=[self.exe,str(ratio if ratio!='ALL' else 0),str(a),str(r),str(level),str(sr),str(ref['input_rotation']),str(ref['output_rotation']),str(active),test,str(f),str(ref['source_peak_v']),str(self.scale if scale is None else scale)]
  q=subprocess.run(args,capture_output=True,text=True,timeout=120)
  if q.returncode:raise RuntimeError(f'{q.returncode}: {q.stderr[-400:]}')
  x=np.genfromtxt(io.StringIO(q.stdout),delimiter=',',names=True)
  if not len(x) or not all(np.isfinite(x[k]).all() for k in x.dtype.names):raise RuntimeError('invalid waveform')
  return x
 def timing(self,r,scale=None):
  k=(r['ratio'],r['source_peak_v'],r['input_rotation'],r['output_rotation'])
  if k not in self.baselines:
   base=r|{'release_pct':0,'attack_pct':100}
   x=self.run(base,'step',0,2000)
   self.baselines[k]=(med(x['output_rms'][(x['t']>1.15)&(x['t']<1.29)]),med(x['output_rms'][x['t']>x['t'][-1]-.15]))
  offhi,offlo=self.baselines[k];x=self.run(r,'step',1,2000,scale=scale)
  t=x['t'];hi=(t>1.15)&(t<1.29);lo=t>t[-1]-.15;y=x['output_rms'];v0=float(y[np.flatnonzero(t>=1.3)[0]]);yf=med(y[lo])
  report=dict(ratio=r['ratio'],level_tenth_dbu=r['level_tenth_dbu'],attack_pct=r['attack_pct'],release_pct=r['release_pct'],group=r.get('group','original'),actual_high_input_dbu=db(med(x['input_rms'][hi])),high_gr_db=20*math.log10(max(1e-20,offhi)/max(1e-20,med(y[hi]))),low_gr_db=20*math.log10(max(1e-20,offlo)/max(1e-20,yf)),release_scale=self.scale if scale is None else scale)
  for node in ('cv','gate','audio_cv'):
   h=med(x[node][hi]);l=med(x[node][lo]);dt=cross(t,x[node],h+P*(l-h),1.3,l>h) if abs(h-l)>1e-5 else None;report[node+'_release63_ms']=None if dt is None else dt*1000
  for metric,target in [('release_factory63_ms',P*yf),('release_audio63_ms',v0+P*(yf-v0))]:
   dt=cross(t,y,target,1.3,True);report[metric]=None if dt is None else dt*1000
  report['reference']={k:r.get(k) for k in ['high_gr_db','low_gr_db','release_factory63_ms','release_audio63_ms','cv_release63_ms','gate_release63_ms','attack_gate63_us','attack_cv63_us']}
  if r.get('attack_gate63_us') is not None or r.get('attack_cv63_us') is not None:
   br=r.copy();cal=self.run(br,'tone',0,20000);err=r['level_tenth_dbu']/10-db(np.std(cal['input']));br['source_peak_v']*=10**(err/20);x=self.run(br,'burst',1,20000,scale=scale);t=x['t']
   for n in ['cv','gate']:
    v=x[n];h=float(v[0]);l=med(v[t>.023]);dt=cross(t,v,h+P*(l-h),0,l>h) if abs(l-h)>1e-5 else None
    report['attack_'+n+'63_us']=None if dt is None else dt*1e6
  return report
 def audio(self,r):
  x=self.run(r,r['test'],r['active_gr'],r['frequency_hz'],176400)
  t=x['t'];f=r['frequency_hz'];w=2*np.hanning(len(t));w/=np.sum(w)/2
  def z(k,fr):return np.sum(w*x[k]*np.exp(-2j*np.pi*fr*t))
  inp=z('input',f);out=z('output',f)
  d={k:r[k] for k in ['ratio','level_tenth_dbu','test','frequency_hz','active_gr']};ref={};metric={}
  if r['test']=='tone':
   for k in ['input','primary','secondary','grn','preamp','collector','slate','output']:
    a=k+'_fundamental_vrms';b=k+'_phase_deg'
    ref[a]=r[a];metric[a]=float(abs(z(k,f))/math.sqrt(2));ref[b]=r[b];metric[b]=float(np.angle(z(k,f)/inp,deg=True))
   h=[abs(z('output',i*f))/max(1e-20,abs(out)) for i in range(2,21) if i*f<88200 and i*f<=80000]
   for i,v in enumerate(h,2):
    k=f'K{i}_dbc'
    if k in r:ref[k]=r[k];metric[k]=20*math.log10(max(1e-20,v))
   ref['THD_available_harmonics_pct']=r['THD_available_harmonics_pct'];metric['THD_available_harmonics_pct']=float(100*np.linalg.norm(h))
  else:
   f2=7000 if f==60 else 20000;fund=abs(z('output',f2));products=[f2-f,f2+f,f2-2*f,f2+2*f] if f==60 else [1000,18000,21000,2000]
   for v in products:
    k=f'IMD_{v}_Hz_dbc';ref[k]=r[k];metric[k]=20*math.log10(max(1e-20,abs(z('output',v))/max(1e-20,fund)))
   ref['IMD_listed_products_pct']=r['IMD_listed_products_pct'];metric['IMD_listed_products_pct']=100*math.sqrt(sum((abs(z('output',v))/max(1e-20,fund))**2 for v in products))
  d['reference']=ref;d['candidate']=metric;return d
def main():
 p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--bench',required=True);p.add_argument('--shard',type=int,required=True);p.add_argument('--pilot',action='store_true')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);T=Test(a.bench,a.out)
 refs=rows(a.prior/'timing_reference_c1_open.jsonl')+rows(a.prior/'timing_new_direct.jsonl');refs=[r for r in refs if 'error' not in r and r.get('mode')==1]
 audio=[r for r in rows(a.prior/'audio_reference_c1_connected.jsonl') if r.get('mode')==0 and 'error' not in r]
 if a.pilot:refs=refs[:1];audio=audio[:1]
 for r in refs:
  try:q=T.timing(r)
  except Exception as e:q={'ratio':r['ratio'],'level_tenth_dbu':r['level_tenth_dbu'],'attack_pct':r['attack_pct'],'release_pct':r['release_pct'],'error':str(e)}
  write(a.out/'bounded_timing_direct.jsonl',q);print(json.dumps(q),flush=True)
 for r in audio:
  try:q=T.audio(r)
  except Exception as e:q={'ratio':r['ratio'],'level_tenth_dbu':r['level_tenth_dbu'],'frequency_hz':r['frequency_hz'],'error':str(e)}
  write(a.out/'bounded_audio_direct.jsonl',q)
 t=rows(a.out/'bounded_timing_direct.jsonl');au=rows(a.out/'bounded_audio_direct.jsonl')
 tm={}
 for metric in ('cv_release63_ms','gate_release63_ms','release_factory63_ms','release_audio63_ms','attack_cv63_us','attack_gate63_us','high_gr_db'):
  errs=[];missing=0;na=0
  for x in t:
   if 'error' in x:missing+=1;continue
   ref=x['reference'].get(metric)
   if ref is None or abs(ref)<1e-9:na+=1;continue
   value=x.get(metric)
   if value is None:missing+=1;continue
   errs.append(abs(value-ref)/abs(ref))
  tm[metric]={'valid':len(errs),'no_reference':na,'missing':missing,'worst_relative_error':max(errs) if errs else None,'pass_5pct':bool(errs) and not missing and max(errs)<=.05}
 am={};ph=[]
 for x in au:
  if 'error' in x:continue
  for k,v in x['reference'].items():
   c=x['candidate'][k]
   if k.endswith('_phase_deg'):
    # Phase is circular; compare absolute wrapped angle and relative tolerance
    # with 0.5-degree resolution floor at near-zero phase.
    err=abs((c-v+180)%360-180);ratio=err/max(.5,.05*abs(v));ph.append((err,ratio));continue
   if k.endswith('_dbc'):
    if v<-100:continue
    v=10**(v/20);c=10**(c/20)
   if abs(v)<1e-10:continue
   d=am.setdefault(k,[]);d.append(abs(c-v)/abs(v))
 am={k:{'n':len(v),'max_relative_error':max(v),'pass_5pct':max(v)<=.05} for k,v in am.items()}
 summary={'shard':a.shard,'timing_direct_cases':len(t),'timing_errors':sum('error' in x for x in t),'audio_direct_cases':len(au),'audio_errors':sum('error' in x for x in au),'timing':tm,'audio':am,'phase_max_abs_degrees':max([x[0] for x in ph],default=None),'phase_pass':bool(ph) and max(x[1] for x in ph)<=1,'all_timing_pass':all(v['pass_5pct'] for v in tm.values()),'all_audio_pass':bool(am) and all(v['pass_5pct'] for v in am.values()) and bool(ph) and max(x[1] for x in ph)<=1}
 (a.out/'bounded_acceptance.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
