#!/usr/bin/env python3
"""C1 connected = audio target; C1 open = timing target. Do not mix them."""
import argparse,itertools,json,math,sys,time
from pathlib import Path
import numpy as np
from scipy.interpolate import LinearNDInterpolator
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'reduced_reva'))
import shard_measure as m
def records(p):return [json.loads(s) for s in p.read_text().splitlines()] if p.exists() else []
def key(r):return tuple(r[k] for k in ('level_tenth_dbu','attack_pct','release_pct'))
def tau(r):
    x=np.asarray(r,dtype=float)/100
    tail=5e6*(1-x)
    return .22e-3*(5e6*x+tail*270000/(tail+270000)) # ms
def fit(rows,metric):
    valid=[r for r in rows if r.get(metric) is not None and r[metric]>0 and 'error' not in r]
    if len(valid)<4:return None
    x=np.array([key(r) for r in valid],float);v=np.array([r[metric] for r in valid])
    v/=tau(x[:,2])
    # Normalized residual times physical timing RC; no generic log time surface.
    try:return LinearNDInterpolator(x,v,fill_value=np.nan,rescale=True)
    except Exception:return None
def check(fn,rows,metric):
    res=[];unavailable=0;missing=0
    for r in rows:
        if 'error' in r:missing+=1;continue
        a=r.get(metric)
        if a is None or a<=0:unavailable+=1;continue
        v=float(fn(np.array([key(r)],float))[0])*tau(r['release_pct']) if fn else np.nan
        if not np.isfinite(v):missing+=1;continue
        res.append(float(abs(v-a)/a))
    return {'independently_tested_measurable':len(res),'no_measurable_reference':unavailable,'missing_or_unpredicted':missing,'worst_relative_error':max(res) if res else None,'pass_5_percent':bool(res) and not missing and max(res)<=.05}
def detailed_attack(M,level,attack,release):
    lev=level/10;source=M.amplitude(lev,20000)
    x=M.run(1,attack,release,lev,'burstlong',1,20000,source)
    t=x['t'];out={'attack_capture_seconds':float(t[-1]),'attack_capture_sample_interval_us':.25}
    # Gate and CV independent of audio harmonics. Step starts at t=0.
    for node in ['cv','gate']:
        v=x[node];initial=float(v[0]);final=float(np.median(v[t>.023]));step=final-initial
        out[node+'_initial_v']=initial;out[node+'_steady_v']=final
        drift=abs(float(np.median(v[(t>.020)&(t<.022)]))-final)
        if abs(step)<1e-5 or drift>max(.001,.02*abs(step)):
            out['attack_'+node+'63_us']=None;continue
        t0=m.cross(t,v,0,initial+(1-1/math.e)*step,step>0)
        out['attack_'+node+'63_us']=None if t0 is None else t0*1e6
    # In the historical scope fixture the first carrier crest and subsequent
    # envelope minima are separate from the gate 63% step metric.
    y=abs(x['output']);n=100;N=len(y)//n
    peaks=np.max(y[:n*N].reshape(N,n),axis=1);times=(np.arange(N)+.5)*25
    steady=float(np.median(peaks[times>23000]))
    initial=float(max(peaks[:2]))
    out['long_burst_output_first_peak_v']=initial
    out['long_burst_output_plateau_peak_v']=steady
    out['attack_envelope63_us']=None
    if initial>steady*1.02:
        hits=np.flatnonzero(peaks<=initial+(1-1/math.e)*(steady-initial))
        if len(hits):out['attack_envelope63_us']=float(times[hits[0]])
    return out
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--shard',type=int,required=True,choices=range(20))
    p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--bench',required=True);p.add_argument('--pilot',action='store_true')
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    ratio,levels,anchors,rots,train,oldhold=m.plan(a.shard)
    data=records(a.prior/'timing_direct.jsonl')
    timing=[r for r in data if r.get('mode')==1 and 'error' not in r]
    if len(timing)!=83 and not a.pilot:raise RuntimeError(f'missing C1-open prior rows: {len(timing)}/83')
    audio=[r for r in records(a.prior/'audio_direct.jsonl') if r.get('mode')==0 and 'error' not in r]
    # Keep source targets separately and never learn audio distortion on mode 1.
    for r in timing:m.write(a.out/'timing_reference_c1_open.jsonl',r)
    for r in audio:m.write(a.out/'audio_reference_c1_connected.jsonl',r)
    metrics=['cv_release63_ms','gate_release63_ms','release_factory63_ms','release_audio63_ms','release_db63_ms']
    # Prior holdouts become training because model form was selected after
    # observing them. Only truly new conditions qualify for final validation.
    used={key(r) for r in timing};rng=np.random.default_rng(81176+a.shard)
    newtrain=[];newhold=[]
    # Densify level boundaries at clipping and near fast/slow control extremes.
    for i in range(12):
        level=int(levels[round((i+.5)*(len(levels)-1)/12)])
        attack=[5,12,37,63,88,95][i%6]
        release=[2,12,37,63,88,98][(i*5+2)%6]
        k=(level,attack,release)
        if k not in used:newtrain.append(k);used.add(k)
    while len(newhold)<8:
        k=(int(rng.choice(levels)),int(rng.integers(101)),int(rng.integers(101)))
        if k not in used:newhold.append(k);used.add(k)
    if a.pilot:newtrain=newtrain[:1];newhold=[]
    M=m.Measure(a.bench,ratio,a.out)
    refine=[]
    for group,cases in [('refinement',newtrain),('new_holdout',newhold)]:
        for l,attack,release in cases:
            try:
                row=M.timing(1,l,attack,release)
                row.update(detailed_attack(M,l,attack,release))
            except Exception as e:row={'mode':1,'ratio':ratio,'level_tenth_dbu':l,'attack_pct':attack,'release_pct':release,'error':str(e)}
            row['group']=group;m.write(a.out/'timing_new_direct.jsonl',row);refine.append(row)
            print(json.dumps(row),flush=True)
    fitted=timing+[r for r in refine if r['group']=='refinement' and 'error' not in r]
    held=[r for r in refine if r['group']=='new_holdout']
    report={'shard':a.shard,'ratio':ratio or 'ALL','c1_open_prior_direct_rows':len(timing),'c1_connected_audio_reference_rows':len(audio),
            'new_refinement_measurements':sum(r['group']=='refinement' and 'error' not in r for r in refine),
            'new_independent_holdout_measurements':sum(r['group']=='new_holdout' and 'error' not in r for r in refine),
            'new_errors':sum('error' in r for r in refine),'release_model_criteria':{},'all_release_criteria_pass':False,
            'note':'C1-open distortion is not a target. Factory audible release times remain a separate constraint. No VST3 release from this step.'}
    for metric in metrics:report['release_model_criteria'][metric]=check(fit(fitted,metric),held,metric)
    report['all_release_criteria_pass']=all(v['pass_5_percent'] for v in report['release_model_criteria'].values())
    (a.out/'split_target_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
