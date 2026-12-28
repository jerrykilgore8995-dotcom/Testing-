"""E26 binary vs Thompson/Heilemann's 1991 FX G384 calibration signals.
Only synthetic calibration files are fetched. Dataset CC BY 4.0, DOI
10.60593/ur.d.31892026; arXiv:2606.18573. No DSP changes.
"""
import os, sys, pathlib, zipfile, hashlib, json, time, math, re, csv
from concurrent.futures import ThreadPoolExecutor
import urllib.request
import numpy as np
import scipy.signal as sig
from scipy.ndimage import uniform_filter1d, median_filter
import pandas as pd
import soundfile as sf
from pedalboard import load_plugin

P=pathlib.Path(__file__).resolve().parent
OUT=P/'g384_results'; OUT.mkdir(exist_ok=True)
CACHE=P/'g384_cache'; CACHE.mkdir(exist_ok=True)
FS=44100; BLOCK=512; W=44
REV='64f1aebb431da651fa0792956eade9516fb35ef3'
ROOT='https://huggingface.co/datasets/bthomp23/SSL_bus_compressor_control_voltage_dataset/resolve/'+REV+'/'
SHA='aae069d9958708d6f2b1bb3c94e3a138dc31eecbc932431753e531d9e5ceb5f0'
def fetch(path):
    p=CACHE/path
    if p.exists(): return p
    p.parent.mkdir(parents=True,exist_ok=True)
    for n in range(4):
        try:
            with urllib.request.urlopen(ROOT+path,timeout=90) as f:
                b=f.read()
            tmp=p.with_suffix('.tmp');tmp.write_bytes(b);tmp.replace(p)
            return p
        except Exception as e:
            print('RETRY',path,n,str(e),flush=True);time.sleep(2**n)
    raise RuntimeError('Download failed: '+path)
def wav(path):
    a,fs=sf.read(fetch(path),dtype='float64',always_2d=True)
    assert fs==FS and a.shape[0]==30*FS and np.isfinite(a).all(), (path,fs,a.shape)
    return a[:,0]
def write(name,value):
    (OUT/name).write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with (P/'g384_vst.zip').open('wb') as f:
    for part in sorted((P/'assets'/'plugin').glob('*.part')):f.write(part.read_bytes())
with zipfile.ZipFile(P/'g384_vst.zip') as z:z.extractall(P/'g384_plugin')
vst=next((P/'g384_plugin').glob('*.vst3')); assert sha(vst)==SHA
plugin=load_plugin(str(vst)); params=plugin.parameters
def text(p,v=None): return str(p.get_text_for_raw_value(float(p.raw_value if v is None else v)))
def find(token):
    ks=[k for k in params if token in k.lower()]
    if not ks:raise ValueError(token)
    return min(ks,key=len)
def num(t):
    m=re.search(r'[-+]?(?:\d+\.?\d*|\.\d+)',str(t).replace('−','-'))
    return float(m.group()) if m else None
def seconds(t,kind):
    n=num(t)
    if n is None:return None
    if 'ms' in t.lower():return n/1000
    if 's' in t.lower():return n
    return n/1000 if kind=='attack' else n
def choice(k,v,kind):
    p=params[k];grid=np.linspace(0,1,401);labels=[text(p,i) for i in grid]
    if v=='Auto': ix=[i for i,t in enumerate(labels) if 'auto' in t.lower()]
    else:
        def val(t):return num(t) if kind=='ratio' else seconds(t,kind)
        ix=[i for i,t in enumerate(labels) if 'auto' not in t.lower() and val(t) is not None and abs(val(t)-v)<max(1e-8,abs(v)*.001)]
    if not ix:raise ValueError((k,v,sorted(set(labels))))
    p.raw_value=float(grid[ix[len(ix)//2]])
    return text(p)
TH=find('threshold')
def configure(r,a,rel,raw):
    choice(find('ratio'),r,'ratio');choice(find('attack'),a,'attack');choice(find('release'),rel,'release')
    params[TH].raw_value=float(raw)
    params[find('makeup')].raw_value=0
    params[find('mix')].raw_value=0
    params[find('noise')].raw_value=0
    params[find('bypass')].raw_value=0
    return {k:{'text':text(p),'raw':float(p.raw_value)} for k,p in params.items()}
def render(x):
    # Calibration files are mono; route only to left; right gets silence.
    a=np.zeros((2,len(x)),dtype=np.float32);a[0]=x
    t=time.perf_counter()
    y=np.asarray(plugin(a,FS,buffer_size=BLOCK,reset=True),dtype=np.float64)
    assert y.shape==a.shape and np.isfinite(y).all()
    return y[0],time.perf_counter()-t
def db(a):return 20*np.log10(np.maximum(a,1e-15))
def gain(x,y,cv=None):
    # One carrier-cycle energy estimate; reference CV filtered with identical
    # input-squared weighting. Captures are aligned as supplied.
    den=uniform_filter1d(x*x,W)
    g=10*np.log10(np.maximum(uniform_filter1d(y*y,W),1e-30)/np.maximum(den,1e-30))
    if cv is None:return g
    ref=10*np.log10(np.maximum(uniform_filter1d(x*x*10**(cv/10),W),1e-30)/np.maximum(den,1e-30))
    return g,ref
def ramp_level(x):return db(np.sqrt(np.maximum(uniform_filter1d(x*x,4410)*2,1e-30)))
def baseline(g,x,kind):
    if kind=='ramp': return float(np.median(g[FS//4:FS]))
    return float(np.median(g[int(.04*FS):int(.16*FS)]))
def error(p,h,mask):
    e=(p-h)[mask]
    if len(e)==0:return {}
    return dict(mae_db=float(np.mean(np.abs(e))),rmse_db=float(np.sqrt(np.mean(e*e))),bias_db=float(np.mean(e)),p95_abs_db=float(np.percentile(np.abs(e),95)),max_abs_db=float(np.max(np.abs(e))),n=int(len(e)))
def first_cross(v,threshold,above=True):
    mask=v>=threshold if above else v<=threshold
    idx=np.flatnonzero(mask)
    return None if not len(idx) else float(idx[0]*1000/FS)
def timing(g,lo,hi):
    # g is positive attenuation. Smooth carrier ripple (2 ms for release only).
    p=np.maximum(g,0); peak=float(np.percentile(p[lo:hi],99))
    if peak<.2:return {'peak_gr_db':peak}
    at=p[lo:hi]
    release=median_filter(p[hi:],size=45)
    return dict(peak_gr_db=peak,attack_t50_ms=first_cross(at,.5*peak),attack_t90_ms=first_cross(at,.9*peak),
        release_t50_ms=first_cross(release,.5*peak,False),release_t90_ms=first_cross(release,.1*peak,False),
        gr_after_burst_db=float(np.median(p[hi:min(hi+44,len(p))])),
        gr_100ms_after_db=float(np.median(p[hi+FS//10:hi+FS//10+44])),
        gr_1s_after_db=float(np.median(p[hi+FS:hi+FS+44])),
        gr_5s_after_db=float(np.median(p[hi+5*FS:hi+5*FS+44])))
def curve_metrics(level,g):
    # Compare high-level output slope, not a nominal switch legend.
    idx=(level>-12)&(level<-2)
    slope=float(np.polyfit(level[idx][::441],(level[idx]-g[idx])[::441],1)[0])
    mask=(g>.5)&(level>-45)
    th=float(level[np.flatnonzero(mask)[0]]) if np.any(mask) else None
    return dict(effective_ratio_high_level=(1/slope if slope>.01 else None),onset_0_5db_at_peak_dbfs=th,
        gr_at_peak_dbfs={str(a):float(np.median(g[np.abs(level-a)<.1])) for a in [-36,-30,-24,-18,-12,-8,-4,-1]})
def harmonics(x,at):
    seg=x[at:at+4410]; n=np.arange(len(seg));win=np.hanning(len(seg));vals=[]
    for k in range(1,21):
        v=abs(np.sum(seg*win*np.exp(-2j*np.pi*k*1000*n/FS)))
        vals.append(v)
    rel=np.array(vals)/max(vals[0],1e-30)
    return dict(thd_percent=float(100*np.linalg.norm(rel[1:])),harmonics_db=[float(db(v)) for v in rel[1:]])
def fr(x,y):
    f,p=sig.welch(x,FS,nperseg=16384,noverlap=8192)
    _,cross=sig.csd(x,y,FS,nperseg=16384,noverlap=8192)
    h=cross/np.maximum(p,1e-25)
    freq=np.array([20,30,40,60,80,100,200,500,1000,2000,5000,10000,15000,18000,20000])
    mag=db(abs(h));ref=float(np.interp(1000,f,mag))
    phase=np.unwrap(np.angle(h))*180/np.pi
    return dict(frequency_hz=freq.tolist(),relative_db=(np.interp(freq,f,mag)-ref).tolist(),phase_deg=np.interp(freq,f,phase).tolist(),gain_1khz_db=ref)
def align_mls(x,y):
    a=x[:FS];b=y[:FS]
    cc=sig.correlate(b,a,mode='full',method='fft'); c=len(a)-1
    lag=int(np.argmax(abs(cc[c-256:c+257]))-256)
    return lag
def shift(y,lag):
    if not lag:return y
    z=np.zeros_like(y)
    if lag>0:z[:-lag]=y[lag:]
    else:z[-lag:]=y[:lag]
    return z
def choose_row(p,name):
    return cal[(cal.permutation_id==p)&(cal.name==name)].iloc[0]
def data(r):
    return float(r.ratio),float(r.attack_time_nom_sec),('Auto' if r.release_mode=='auto' else float(r.release_time_nom_sec))
with ThreadPoolExecutor(max_workers=3) as ex:
    a,b=list(ex.map(fetch,['metadata/metadata_permutation.parquet','metadata/metadata_cal.parquet']))
perm=pd.read_parquet(a);cal=pd.read_parquet(b)
assert len(perm)==90 and len(cal)==450
assert len(perm[['ratio','attack_time_nom_sec','release_time_nom_sec','release_mode']].drop_duplicates())==90

def calibrate():
    # ONE globally matched threshold. Same raw position thereafter preserves
    # ratio-dependent threshold differences. Match G384 p062 at -10 dBFS
    # peak on quasi-static ramp, using steady E26 sine, not per-setting tuning.
    row=choose_row('p062','ramp_1000Hz')
    x=wav(row.audio_in_path);cv=wav(row.cv_path)
    level=ramp_level(x);target=float(np.median(cv[(level>-10.1)&(level<-9.9)])-np.median(cv[FS//4:FS]))
    t=np.arange(3*FS)/FS
    low=np.sin(2*np.pi*1000*t[:FS])*10**(-48/20)
    hi=np.sin(2*np.pi*1000*t[FS:])*10**(-10/20)
    probe=np.concatenate([low,hi])
    checks=[]
    def check(raw):
        cfg=configure(4,.01,.1,raw);y,elapsed=render(probe);g=gain(probe,y)
        measured=float(np.median(g[-FS//4:])-np.median(g[FS//2:FS-100]))
        a=dict(raw=float(raw),nominal=text(params[TH]),gain_db=measured,elapsed_s=elapsed)
        checks.append(a);print('ANCHOR',a,flush=True);return measured
    lo,hi=0.,1.;v0=check(lo);v1=check(hi)
    if not min(v0,v1)<=target<=max(v0,v1):raise ValueError(('anchor not bracketed',target,v0,v1))
    for _ in range(9):
        mid=(lo+hi)/2;v=check(mid)
        if abs(v-target)<.03:break
        if (v0-target)*(v-target)<=0:hi=mid;v1=v
        else:lo=mid;v0=v
    best=min(checks,key=lambda x:abs(x['gain_db']-target))
    info=dict(plugin_sha256=SHA,dataset_revision=REV,anchor='p062 / 4:1 / 10ms / 100ms / -10 dBFS peak',
        hardware_gain_db=target,chosen=best,probes=checks)
    write('anchor.json',info);print('ANCHOR RESULT',json.dumps(info),flush=True)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('threshold_raw='+str(best['raw'])+'\n')
    return best['raw']

def compare(row,raw):
    pid=row.permutation_id;r,a,rel=data(row);cfg=configure(r,a,rel,raw);print('SETTING',pid,r,a,rel,cfg,flush=True)
    rows=cal[cal.permutation_id==pid].sort_values('name')
    paths=set(rows.audio_in_path)|set(rows.cv_path)|set(rows.audio_out_path)
    with ThreadPoolExecutor(max_workers=5) as ex:list(ex.map(fetch,sorted(paths)))
    mls=choose_row(pid,'MLS_30sec')
    x=wav(mls.audio_in_path)[:8*FS];cv=wav(mls.cv_path)[:8*FS];hardware_y=wav(mls.audio_out_path)[:8*FS]
    y,elapsed=render(x);lag=align_mls(x,y);h_lag=align_mls(x,hardware_y)
    y=shift(y,lag);hardware_y=shift(hardware_y,h_lag)
    result=dict(permutation_id=pid,ratio=r,attack_ms=a*1000,release=rel,plugin_sha256=SHA,dataset_revision=REV,
        calibration_raw=raw,settings=cfg,hardware_threshold_metadata_db=float(row.threshold_dB),
        hardware_makeup_metadata_db=float(row.makeup_gain_dB),sample_rate=FS,buffer_size=BLOCK,
        mls=dict(plugin_lag_samples=lag,hardware_lag_samples=h_lag,hardware_cv_range_db=float(np.ptp(cv[FS:])),
            plugin=fr(x[FS:-FS],y[FS:-FS]),hardware=fr(x[FS:-FS],hardware_y[FS:-FS]),render_seconds=elapsed),signals={})
    ramp=choose_row(pid,'ramp_1000Hz')
    for row2 in [ramp]+[v for _,v in rows[rows.signal_type=='burst'].iterrows()]:
        name=row2['name'];typ=row2.signal_type
        x=wav(row2.audio_in_path);cv=wav(row2.cv_path);hy=wav(row2.audio_out_path)
        if typ=='burst':
            # Fixed-release captures need 7s; auto retains at least 15s or until
            # measured reference recovery reaches 0.05 dB, whichever is longer.
            base=float(np.median(cv[int(.04*FS):int(.16*FS)]))
            above=np.flatnonzero((base-cv)>.05)
            duration=max(15. if rel=='Auto' else 7., (above[-1]/FS+1 if len(above) else 0))
            n=min(len(x),int(duration*FS));x=x[:n];cv=cv[:n];hy=hy[:n]
        y,elapsed=render(x);y=shift(y,lag);hy=shift(hy,h_lag)
        g,h=gain(x,y,cv)
        pb=baseline(g,x,typ);hb=baseline(h,x,typ)
        p_gr=pb-g;h_gr=hb-h
        # Exclude edge convolution and alignment; measure active region, not
        # mostly-silent 30s tail. Keep raw captured and matched baseline gains.
        valid=np.ones(len(x),bool);valid[:W*2]=False;valid[-W*2:]=False
        mask=valid&((p_gr>.25)|(h_gr>.25))
        summary=dict(plugin_baseline_gain_db=pb,hardware_baseline_cv_db=hb,
            active_error=error(p_gr,h_gr,mask),peak_gr_plugin=float(np.max(p_gr[valid])),
            peak_gr_hardware=float(np.max(h_gr[valid])),render_seconds=elapsed,seconds_analyzed=len(x)/FS)
        file=OUT/(pid+'_'+name+'.csv')
        if typ=='ramp':
            level=ramp_level(x)
            summary.update(plugin_curve=curve_metrics(level,p_gr),hardware_curve=curve_metrics(level,h_gr))
            # Sine ramp harmonic estimates at equal digital peak levels.
            # Hardware includes converter and analog I/O; no claim of isolated VCA THD.
            summary['ramp_harmonics']={}
            for lev in [-36,-30,-24,-18,-12,-8,-4,-1]:
                at=int(np.argmin(abs(level-lev)))-2205
                if at<0 or at+4410>len(x):continue
                summary['ramp_harmonics'][str(lev)]={'plugin':harmonics(y,at),'hardware':harmonics(hy,at)}
            step=441
            np.savetxt(file,np.column_stack([np.arange(0,len(x),step)/FS,level[::step],p_gr[::step],h_gr[::step]]),delimiter=',',header='time_s,input_peak_dbfs,e26_gr_db,g384_gr_db',comments='',fmt='%.6f')
        else:
            # Published burst starts 0.2s; derive from actual waveform.
            on=np.flatnonzero(np.abs(x)>.01);lo=int(on[0]);hi=lo+round(float(row2.feature_length_sec)*FS)
            summary['plugin_timing']=timing(p_gr,lo,hi);summary['hardware_timing']=timing(h_gr,lo,hi)
            summary['attack_error']=error(p_gr,h_gr,(np.arange(len(x))>=lo)&(np.arange(len(x))<hi))
            summary['release_error']=error(p_gr,h_gr,mask&(np.arange(len(x))>=hi))
            step=22
            np.savetxt(file,np.column_stack([np.arange(0,len(x),step)/FS,p_gr[::step],h_gr[::step]]),delimiter=',',header='time_s,e26_gr_db,g384_gr_db',comments='',fmt='%.6f')
        result['signals'][name]=summary
    write(pid+'.json',result)
    print('RESULT',pid,json.dumps({k:v['active_error'] for k,v in result['signals'].items()}),flush=True)
    return result

mode=sys.argv[1]
if mode=='anchor':
    raw=calibrate()
    # First complete measured setting immediately, before 90-setting matrix.
    compare(perm[perm.permutation_id=='p062'].iloc[0],raw)
elif mode=='matrix':
    r=float(sys.argv[2]);a=float(sys.argv[3])/1000;raw=float(os.environ['THRESHOLD_RAW'])
    rows=perm[(perm.ratio==r)&np.isclose(perm.attack_time_nom_sec,a,rtol=0,atol=1e-8)]
    assert len(rows)==5
    for _,row in rows.iterrows():compare(row,raw)
else:raise ValueError(mode)
