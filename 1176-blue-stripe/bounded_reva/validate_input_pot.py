#!/usr/bin/env python3
"""Independent input pot x actual terminal level validation.

No training, refitting, or acceptance tolerance changes. Mode 1 on the
original circuit is the C1-open timing target. Mode 0 is the C1-connected
audio target. Record failures independently; never count them as agreement.
The pot is the electrical rotation, not equivalent input dBu.
"""
import argparse, io, json, math, subprocess, time
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.optimize import brentq

RATIOS=(4,8,12,20,0)
POTS=((0.,.25),(.50,),(.69071484375,.75),(1.,))
LEVELS=(-20,-10,0,10,20)
FREQS=(20,100,1000,2000,5000,10000,20000)
CONTROLS=((0,0),(0,100),(50,50),(100,0),(100,100))
OUT=.08310449306347707
P=1-math.exp(-1)
EPS=1e-20

def dbu(x): return 20*math.log10(max(EPS,float(x))/.775)
def db_ratio(x,y): return 20*math.log10(max(EPS,float(x))/max(EPS,float(y)))
def rms(x): return float(np.std(x))
def med(x): return float(np.median(x))
def cross(t,y,threshold,start,rising):
    hits=np.flatnonzero((t>=start)&((y>=threshold) if rising else (y<=threshold)))
    if not len(hits): return None
    i=int(hits[0])
    if i>0 and t[i-1]>=start and y[i]!=y[i-1]:
        return float(t[i-1]+(t[i]-t[i-1])*(threshold-y[i-1])/(y[i]-y[i-1])-start)
    return float(t[i]-start)
def error_text(e): return str(e)[:600]
def append(path,row):
    with path.open('a') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
    print(json.dumps(row,allow_nan=False),flush=True)

class Model:
    def __init__(self,exe,kind,ratio,rot):
        self.exe=str(Path(exe).resolve());self.kind=kind;self.ratio=ratio;self.rot=rot
        self.cache={}
    def run(self,mode,level,f,a,r,active,test,amp,sr):
        if self.kind=='reference':
            args=[self.exe,str(mode),str(self.ratio),str(a/100),str(r/100),str(level),str(sr),str(self.rot),str(OUT),test,str(active),str(f),str(amp)]
        else:
            args=[self.exe,str(self.ratio),str(a/100),str(r/100),str(level),str(sr),str(self.rot),str(OUT),str(active),test,str(f),str(amp),'1']
        q=subprocess.run(args,capture_output=True,text=True,timeout=180)
        if q.returncode:raise RuntimeError(f'{self.kind} return {q.returncode}: {q.stderr[-250:]}')
        x=np.genfromtxt(io.StringIO(q.stdout),delimiter=',',names=True)
        if not len(x) or not all(np.isfinite(x[k]).all() for k in x.dtype.names):raise RuntimeError('invalid or incomplete waveform')
        return x
    def tone(self,mode,level,f=2000,active=0,sr=88200,r=0,a=100):
        # Adjust open-circuit source independently for an actual terminal level.
        # The uncorrected first source test is recorded, then loaded input is
        # matched within 0.02 dB or the case is rejected.
        key=(mode,round(level,7),f,active,sr,r,a)
        if key in self.cache:return self.cache[key]
        # Use first prior calibrated source/terminal attenuation at this pot.
        # Initial value is an open-circuit peak, same for both models.
        amp=.775*math.sqrt(2)*10**(level/20)
        first=None
        for _ in range(4):
            x=self.run(mode,level,f,a,r,active,'tone',amp,sr)
            actual=dbu(rms(x['input']))
            if first is None:first=actual
            err=level-actual
            if abs(err)<=.02:break
            amp*=10**(err/20)
        if abs(err)>.02:raise RuntimeError(f'actual input calibration error {err:.4f} dB')
        value={'source_peak_v':amp,'source_dbu_open_circuit':dbu(amp/math.sqrt(2)),
               'first_same_source_terminal_dbu':first,'terminal_dbu':actual,
               'output_dbu':dbu(rms(x['output'])),'secondary_rms_v':rms(x['secondary']),
               'primary_rms_v':rms(x['primary']),'preamp_rms_v':rms(x['preamp']),
               'input_attenuation_db':actual-dbu(amp/math.sqrt(2)),
               'secondary_per_terminal':rms(x['secondary'])/max(EPS,rms(x['input'])),
               'cv_mean_v':float(np.mean(x['cv'])),'gate_mean_v':float(np.mean(x['gate']))}
        if sr==176400:
            t=x['t'];w=np.hanning(len(t));w*=2/np.sum(w)
            def ph(n,fr):return np.sum(w*x[n]*np.exp(-2j*np.pi*fr*t))
            z=ph('output',f);zi=ph('input',f)
            value['output_fundamental_vrms']=float(abs(z)/math.sqrt(2))
            value['input_fundamental_vrms']=float(abs(zi)/math.sqrt(2))
            value['transfer_db']=db_ratio(abs(z),abs(zi))
            value['phase_deg']=float(np.angle(z/zi,deg=True))
            # Source-to-terminal complex R=600 ohms: measure input impedance
            # at the fundamental rather than infer it from pot resistance.
            vs=complex(0,-amp);current=(vs-zi)/600
            if abs(current)>1e-12:
                zin=zi/current;value['input_z_real_ohm']=float(zin.real);value['input_z_imag_ohm']=float(zin.imag);value['input_z_abs_ohm']=float(abs(zin))
            value['stage_fundamental_vrms']={n:float(abs(ph(n,f))/math.sqrt(2)) for n in ('primary','secondary','grn','preamp','collector','slate','output')}
            h={str(k):float(abs(ph('output',k*f))/max(EPS,abs(z))) for k in range(2,21) if k*f<=80000 and k*f<sr/2}
            value['harmonics_dbc']={k:20*math.log10(max(EPS,v)) for k,v in h.items()}
            value['thd_pct']=100*math.sqrt(sum(v*v for v in h.values()))
            value['harmonics_measured']=len(h)
            value['spectral_floor_flag']=bool(abs(z)<1e-7)
        self.cache[key]=value
        return value
    def steady_gr(self,mode,level):
        x=self.tone(mode,level,active=0)
        y=self.tone(mode,level,active=1)
        return x['output_dbu']-y['output_dbu']
    def release(self,mode,level,a,r):
        # High/low baselines calibrated at the same pot and terminal level.
        high=self.tone(mode,level,active=0)
        amp=high['source_peak_v']
        low=self.tone(mode,level-20,active=0)
        x=self.run(mode,level,2000,a,r,1,'step',amp,88200)
        t=x['t'];hi=(t>1.15)&(t<1.29);tail=t>t[-1]-.15;y=x['output_rms']
        yh=med(y[hi]);yf=med(y[tail]);y0=float(y[np.flatnonzero(t>=1.3)[0]])
        highgr=high['output_dbu']-dbu(yh);lowgr=low['output_dbu']-dbu(yf)
        initial=low['output_dbu']-dbu(y0)
        row={'terminal_high_dbu':dbu(med(x['input_rms'][hi])),
             'terminal_low_dbu':dbu(med(x['input_rms'][tail])),
             'secondary_high_rms_v':med(x['secondary_rms'][hi]),
             'source_peak_v':amp,'high_gr_db':highgr,'low_gr_db':lowgr,
             'release_initial_gr_db':initial,'high_out_dbu':dbu(yh),'final_out_dbu':dbu(yf),
             'tail_drift_db':db_ratio(yf,med(y[t>t[-1]-.05]))}
        valid=highgr-lowgr>=.3 and initial-lowgr>=.3
        row['measurable_gr_step']=bool(valid)
        for name in ('cv','gate'):
            vh=med(x[name][hi]);vl=med(x[name][tail]);row[name+'_high_v']=vh;row[name+'_final_v']=vl
            dt=cross(t,x[name],vh+P*(vl-vh),1.3,vl>vh) if valid and abs(vh-vl)>1e-5 else None
            row[name+'_release63_ms']=None if dt is None else 1000*dt
        for name,target in [('release_factory63_ms',P*yf),('release_audio63_ms',y0+P*(yf-y0))]:
            dt=cross(t,y,target,1.3,True) if valid else None;row[name]=None if dt is None else dt*1000
        g=20*np.log10(np.maximum(EPS,y)/max(EPS,10**(low['output_dbu']/20)*.775))
        dt=cross(t,g,-initial+P*(initial-lowgr),1.3,True) if valid else None
        row['release_db63_ms']=None if dt is None else 1000*dt
        return row
    def matched_level(self,mode,depth):
        # Stay within the requested terminal operating range. Do not
        # extrapolate a target GR that the circuit cannot actually attain.
        # Scan first; failed nonlinear solves are not treated as zero GR.
        samples=[]
        for lev in LEVELS:
            try:samples.append((lev,self.steady_gr(mode,lev)))
            except Exception:continue
        for l,g in samples:
            if abs(g-depth)<=.03:return float(l)
        for (lo,glo),(hi,ghi) in zip(samples,samples[1:]):
            if (glo-depth)*(ghi-depth)<0:
                root=brentq(lambda z:self.steady_gr(mode,z)-depth,lo,hi,xtol=.015)
                return float(root)
        raise ValueError(f'{depth} dB GR not bracketed in usable -20..+20 dBu: {samples}')

def get(fn):
    try:return fn(),None
    except Exception as e:return None,error_text(e)
def compare(row):
    ref=row.get('reference');cand=row.get('bounded')
    if not ref or not cand:return row
    comp={}
    if row['kind'] in ('fixed_release','matched_release'):
        comp['gr_error_db']=cand['high_gr_db']-ref['high_gr_db']
        comp['terminal_difference_db']=cand['terminal_high_dbu']-ref['terminal_high_dbu']
        comp['gain_reduction_depth_matched']=abs(comp['gr_error_db'])<=.2
        for metric in ('cv_release63_ms','gate_release63_ms','release_factory63_ms','release_audio63_ms','release_db63_ms'):
            a,b=ref[metric],cand[metric]
            comp[metric+'_relative_error']=None if a is None or b is None or abs(a)<.001 else abs(b-a)/abs(a)
    else:
        comp['terminal_difference_db']=cand['terminal_dbu']-ref['terminal_dbu']
        comp['output_level_error_db']=cand['output_dbu']-ref['output_dbu']
        comp['thd_relative_error']=None if ref['spectral_floor_flag'] or cand['spectral_floor_flag'] or ref['thd_pct']<.00001 else abs(cand['thd_pct']-ref['thd_pct'])/ref['thd_pct']
        comp['phase_error_deg']=abs((cand['phase_deg']-ref['phase_deg']+180)%360-180)
        comp['secondary_loading_relative_error']=abs(cand['secondary_per_terminal']-ref['secondary_per_terminal'])/max(EPS,abs(ref['secondary_per_terminal']))
        comp['harmonic_magnitude_relative_error']={k:abs(10**((cand['harmonics_dbc'][k]-v)/20)-1) for k,v in ref['harmonics_dbc'].items() if v>=-100 and k in cand['harmonics_dbc']}
    row['comparison']=comp;return row
def decision(rows):
    result={}
    for kind in ('fixed_release','matched_release','c1_connected_audio'):
        q=[r for r in rows if r['kind']==kind];both=[r for r in q if r.get('reference') and r.get('bounded')]
        metrics={}
        for k in ('cv_release63_ms_relative_error','gate_release63_ms_relative_error','release_factory63_ms_relative_error','release_audio63_ms_relative_error','release_db63_ms_relative_error','thd_relative_error','secondary_loading_relative_error'):
            vals=[r['comparison'][k] for r in both if r.get('comparison',{}).get(k) is not None]
            if vals:metrics[k]={'evaluated':len(vals),'within_5pct':sum(x<=.05 for x in vals),'worst':max(vals),'median':float(np.median(vals))}
        result[kind]={'planned_rows':len(q),'paired_rows':len(both),
            'reference_errors':sum(bool(r.get('reference_error')) for r in q),'bounded_errors':sum(bool(r.get('bounded_error')) for r in q),
            'matched_gr_pairs':sum(bool(r.get('comparison',{}).get('gain_reduction_depth_matched')) for r in both),'metrics':metrics}
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--bounded',required=True);p.add_argument('--shard',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--pilot',action='store_true');p.add_argument('--only',choices=('timing','audio','both'),default='both');p.add_argument('--pot',type=float);p.add_argument('--level',type=float);a=p.parse_args()
    ratio=RATIOS[a.shard//4];pots=POTS[a.shard%4] if a.pot is None else (a.pot,)
    levels=LEVELS if a.level is None else (a.level,)
    a.out.mkdir(parents=True,exist_ok=True);path=a.out/'input_pot_results.jsonl'
    if path.exists():path.unlink()
    for rot in pots:
        ref=Model(a.reference,'reference',ratio,rot);cand=Model(a.bounded,'bounded',ratio,rot)
        base={'ratio':ratio or 'ALL','input_pot_pct':100*rot,'output_pot_pct':100*OUT}
        if a.only!='audio':
            # First fixed source-level comparisons; even if GR disagrees,
            # retain results and flag the depth difference.
            for lev in levels:
                for attack,release in (((100,0),(100,100)) if a.pilot else CONTROLS):
                    row=base|{'kind':'fixed_release','terminal_target_dbu':lev,'attack_pct':attack,'release_pct':release}
                    row['reference'],row['reference_error']=get(lambda:ref.release(1,lev,attack,release))
                    row['bounded'],row['bounded_error']=get(lambda:cand.release(1,lev,attack,release))
                    append(path,compare(row))
            if not a.pilot:
                for depth in (4,10):
                    rl,re=get(lambda:ref.matched_level(1,depth));cl,ce=get(lambda:cand.matched_level(1,depth))
                    for release in (0,100):
                        row=base|{'kind':'matched_release','target_gr_db':depth,'reference_level_dbu':rl,'bounded_level_dbu':cl,'attack_pct':100,'release_pct':release}
                        row['reference'],row['reference_error']=(None,re) if rl is None else get(lambda:ref.release(1,rl,100,release))
                        row['bounded'],row['bounded_error']=(None,ce) if cl is None else get(lambda:cand.release(1,cl,100,release))
                        append(path,compare(row))
        if a.only!='timing':
            for lev in levels:
                for f in ((1000,2000) if a.pilot else FREQS):
                    for active in (0,1):
                        release=100 if f==20 else 50
                        row=base|{'kind':'c1_connected_audio','terminal_target_dbu':lev,'frequency_hz':f,'attack_pct':100,'release_pct':release,'gain_reduction_active':bool(active)}
                        row['reference'],row['reference_error']=get(lambda:ref.tone(0,lev,f,active,176400,release))
                        row['bounded'],row['bounded_error']=get(lambda:cand.tone(0,lev,f,active,176400,release))
                        append(path,compare(row))
    rows=[json.loads(s) for s in path.read_text().splitlines()]
    report={'shard':a.shard,'ratio':ratio or 'ALL','input_pots_pct':[100*x for x in pots],'level_targets_dbu':levels,'pilot':a.pilot,'summary':decision(rows)}
    (a.out/'input_pot_summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print('POT_SUMMARY '+json.dumps(report),flush=True)
if __name__=='__main__':main()
