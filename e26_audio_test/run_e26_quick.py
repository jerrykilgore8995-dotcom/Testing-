import os,sys,pathlib,zipfile,hashlib,json,time,math,re,traceback
import numpy as np
import scipy.signal as sig
import soundfile as sf
import pyloudnorm as pyln
from pedalboard import load_plugin
P=pathlib.Path(__file__).resolve().parent
OUT=P/'results';OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def assemble(name,dest):
    parts=sorted((P/'assets'/name).glob('*.part'))
    assert parts, name
    with dest.open('wb') as f:
        for x in parts:
            with x.open('rb') as src:
                while chunk:=src.read(1024*1024):f.write(chunk)
assemble('plugin',P/'plugin.zip');assemble('audio',P/'iron.flac')
with zipfile.ZipFile(P/'plugin.zip') as z:z.extractall(P/'plugin')
vst=next((P/'plugin').glob('*.vst3'))
assert sha(vst)=='aae069d9958708d6f2b1bb3c94e3a138dc31eecbc932431753e531d9e5ceb5f0'
assert sha(P/'iron.flac')==os.environ['EXPECTED_FLAC_SHA']
xx,sr=sf.read(P/'iron.flac',dtype='float32',always_2d=True);assert sr==44100 and xx.shape==(7131593,2)
x=np.ascontiguousarray(xx.T);del xx
print('INPUT VERIFIED',x.shape,sr,sha(vst),flush=True)
if os.environ.get('E26_QUICK'):
    B=lambda n:round((n-1)*4*60/140*sr)
    x=np.ascontiguousarray(np.concatenate([x[:,B(25):B(27)],np.zeros((2,sr//2),np.float32),x[:,B(77):B(79)]],axis=1))
    print('QUICK SOURCE',x.shape,flush=True)
plugin=load_plugin(str(vst))
print('PLUGIN LOADED',repr(plugin),flush=True)
params=plugin.parameters
def txt(p,raw=None):
    if raw is None:raw=p.raw_value
    return str(p.get_text_for_raw_value(float(raw)))
def pname(k,p):
    return str(getattr(p,'name',k))
meta={k:dict(name=pname(k,p),label=str(getattr(p,'label','')),default_raw=float(p.raw_value),default=txt(p),valid_values=[str(a) for a in getattr(p,'valid_values',[])][:40],range=[txt(p,0),txt(p,1)]) for k,p in params.items()}
print('PARAMETERS',json.dumps(meta,indent=2),flush=True)
(OUT/'parameters.json').write_text(json.dumps(meta,indent=2))
def find(token,required=True):
    candidates=[k for k in params if token in k.lower() or token in pname(k,params[k]).lower()]
    if not candidates:
        if required:raise RuntimeError('No parameter '+token)
        return None
    return min(candidates,key=lambda k:(0 if k.lower()==token else 1,len(k)))
threshold=find('threshold');makeup=find('makeup');ratio=find('ratio');attack=find('attack');release=find('release')
def norm(a):return re.sub(r'\s+','',str(a).lower()).replace('×','x')
def num(t):
    m=re.search(r'[-+]?(?:\d+\.?\d*|\.\d+)',str(t).replace('−','-'))
    return float(m.group()) if m else None
def secs(t,kind):
    a=num(t)
    if a is None:return None
    st=norm(t)
    if 'ms' in st:return a/1000
    if 's' in st:return a
    return a/1000 if kind=='attack' else a
def set_choice(k,value,kind):
    p=params[k]; grid=np.linspace(0,1,201); labels=[txt(p,v) for v in grid]
    if value=='Auto':
        indices=[i for i,t in enumerate(labels) if 'auto' in t.lower()]
    else:
        metric=lambda t: num(t) if kind=='ratio' else secs(t,kind)
        vals=[metric(t) for t in labels]
        err=[abs(v-value) if v is not None and 'auto' not in labels[i].lower() else float('inf') for i,v in enumerate(vals)]
        best=min(err); indices=[i for i,e in enumerate(err) if abs(e-best)<1e-10]
        if not indices or best>max(abs(value)*.02,1e-7):raise RuntimeError(f'Choice {k} {value} missing; labels {sorted(set(labels))}')
    assert indices,(k,value,labels)
    p.raw_value=float(grid[indices[len(indices)//2]])
    print('SET',k,txt(p),p.raw_value,flush=True)
def set_number(k,target):
    p=params[k];g=np.linspace(0,1,1001);values=[num(txt(p,a)) for a in g]
    idx=min(range(len(values)),key=lambda i:abs(values[i]-target) if values[i] is not None else np.inf)
    assert values[idx] is not None and abs(values[idx]-target)<.15,(k,target,values[idx])
    p.raw_value=float(g[idx])
    return txt(p)
def set_engaged(enable):
    # "In" is E26's engage parameter; VST3 bypass, when separately exposed, is also set.
    for k,p in params.items():
        nm=norm(pname(k,p));kl=norm(k)
        if kl in ('in','engage','enabled','compressor_in','compressorin') or nm in ('in','engage','enabled','compressorin'):
            p.raw_value=1.0 if enable else 0.0
            print('engage:',k,txt(p),flush=True)
        elif 'bypass'==kl or 'bypass'==nm:
            p.raw_value=0.0 if enable else 1.0
            print('bypass:',k,txt(p),flush=True)
def configure(cfg):
    set_engaged(True)
    set_number(makeup,0)
    set_choice(ratio,cfg['ratio'],'ratio')
    set_choice(attack,cfg['attack'],'attack')
    set_choice(release,cfg['release'],'release')
def snaps():
    return {k:dict(text=txt(p),raw=float(p.raw_value)) for k,p in params.items()}
def render(a):
    start=time.perf_counter()
    y=plugin(np.ascontiguousarray(a,dtype=np.float32),sr,buffer_size=512,reset=True)
    y=np.asarray(y,np.float32)
    assert y.shape==a.shape and np.isfinite(y).all(),(y.shape,a.shape)
    return y,time.perf_counter()-start
def lag_reference(a,y):
    # Estimate alignment from highpassed transients, not an envelope level estimate.
    m=min(a.shape[1],y.shape[1],sr*8)
    v=a[:,:m].mean(axis=0).astype(np.float64)
    u=y[:,:m].mean(axis=0).astype(np.float64)
    if m<500:return 0
    v=np.diff(v);u=np.diff(u)
    cc=sig.correlate(u,v,mode='full',method='fft'); center=len(v)-1
    return int(np.argmax(np.abs(cc[center-2048:center+2049]))-2048)
def align(a,y,lag):
    # Positive lag means plugin output is delayed relative to the input.
    out=np.zeros_like(a)
    if lag>0:out[:,:-lag]=y[:,lag:]
    elif lag<0:out[:,-lag:]=y[:,:lag]
    else:out[:]=y
    return out
def db(v):return 20*np.log10(np.maximum(v,1e-15))
def rms(a):return float(np.sqrt(np.mean(a.astype(np.float64)**2)))
def block_rms(a,win):
    m=a.shape[1]//win*win
    return np.sqrt(np.mean(a[:,:m].reshape(a.shape[0],-1,win).astype(np.float64)**2,axis=(0,2)))
def attenuation(a,y,win=441):
    ax=block_rms(a,win); ay=block_rms(y,win)
    mask=(db(ax)>-39)
    delta=db(ax[mask])-db(ay[mask])
    return dict(active_windows=int(len(delta)),p50=float(np.percentile(delta,50)),p95=float(np.percentile(delta,95)),p99=float(np.percentile(delta,99)),max=float(np.max(delta)),fraction_above_1dB=float(np.mean(delta>1)))
def loud(a):return float(pyln.Meter(sr).integrated_loudness(a.T.astype(np.float64)))
def peak(a):return float(db(np.max(np.abs(a))))
def crest(a):return peak(a)-float(db(rms(a)))
def stats(a):
    return dict(peak_dBFS=peak(a),rms_dBFS=float(db(rms(a))),crest_dB=crest(a),integrated_LUFS=loud(a))
# Input original shape, durations, 512 block, 44.1k. A common calibration excerpt combines two representative 6.86s sections.
bar=lambda b:round((b-1)*4*60/140*sr)
cal=x if os.environ.get('E26_QUICK') else np.concatenate([x[:,bar(25):bar(29)],np.zeros((2,sr),np.float32),x[:,bar(77):bar(81)]],axis=1)
configs=[
 dict(name='01_Gentle_Glue',ratio=1.5,attack=.030,release='Auto',target=2),
 dict(name='02_Classic_Drum_Bus',ratio=4,attack=.010,release='Auto',target=4),
 dict(name='03_Punch',ratio=4,attack=.030,release=.100,target=6),
 dict(name='04_Aggressive',ratio=10,attack=.003,release=.300,target=10)]
if os.environ.get('E26_QUICK'):
    configs=[configs[int(os.environ['E26_QUICK'])-1]]
# Bypass alignment check with actual input.
set_engaged(False)
y,rt=render(cal)
lag0=lag_reference(cal,y)
aligned=align(cal,y,lag0);null=peak(cal-aligned)
print('BYPASS',lag0,'samples',null,'dBFS peak residual',flush=True)
summary=dict(plugin_sha256=sha(vst),input_flac_sha256=sha(P/'iron.flac'),sample_rate=sr,block_size=512,input_stats=stats(x),bypass_alignment_samples=lag0,bypass_null_peak_dBFS=null,tests=[])
# Reference spectra are computed only from loudness aligned signals for later relative comparison.
def band_levels(a):
    f,p=sig.welch(a,fs=sr,nperseg=8192,axis=1,scaling='spectrum')
    bands=[(25,80),(80,200),(200,500),(500,2000),(2000,6000),(6000,16000)]
    return {f'{lo}-{hi}':float(10*np.log10(max(float(np.sum(p[:,(f>=lo)&(f<hi)])),1e-24))) for lo,hi in bands}
def by_section(a,y):
    sects=[('tom_intro',1,9),('main_riff',9,13),('verse_1',13,25),('chorus_1',25,33),('solo',33,41),('verse_2',41,53),('chorus_2',53,61),('breakdown',61,77),('double_kick',77,85),('outro',85,93)]
    result={}
    for name,s,e in sects:
        aa=a[:,bar(s):bar(e)];yy=y[:,bar(s):bar(e)]
        if aa.shape[1]<441:continue
        result[name]={**attenuation(aa,yy),'peak_change_dB':peak(yy)-peak(aa),'rms_change_dB':float(db(rms(yy))-db(rms(aa))),'crest_change_dB':crest(yy)-crest(aa)}
    return result
def write_json():
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
for cfg in configs:
    print('CONFIG',cfg,flush=True)
    configure(cfg)
    # Probe actual endpoints, then bisect normalized threshold, using measured 99th-percentile 10-ms attenuation.
    v0=float(params[threshold].raw_value)
    probes=[]
    def probe(raw):
        params[threshold].raw_value=float(raw)
        y,t=render(cal)
        lag=lag_reference(cal,y)
        a=attenuation(cal,align(cal,y,lag))
        row=dict(raw=float(raw),display=txt(params[threshold]),p99=a['p99'],lag=lag,seconds=t)
        probes.append(row);print('CAL',row,flush=True)
        return row
    p0=probe(0.0);p1=probe(1.0)
    left,right=p0,p1
    if min(p0['p99'],p1['p99'])<=cfg['target']<=max(p0['p99'],p1['p99']):
        for _ in range(3 if os.environ.get('E26_QUICK') else 5):
            mid=probe((left['raw']+right['raw'])/2)
            if abs(mid['p99']-cfg['target'])<=.25:break
            if (left['p99']-cfg['target'])*(mid['p99']-cfg['target'])<=0:right=mid
            else:left=mid
    best=min(probes,key=lambda q:abs(q['p99']-cfg['target']))
    params[threshold].raw_value=best['raw']; settings=snaps()
    print('RENDER',cfg['name'],settings,flush=True)
    y,elapsed=render(x);lag=lag_reference(x,y);y=align(x,y,lag)
    gr=attenuation(x,y);s=stats(y)
    # Match integrated loudness in an external gain stage (no nonlinear limiter).
    gain_db=summary['input_stats']['integrated_LUFS']-s['integrated_LUFS']
    z=y*10**(gain_db/20)
    peak_matched=peak(z)
    # If source loudness matching would clip, preserve float audio and apply a common preview attenuation later.
    sf.write(OUT/(cfg['name']+'_raw.flac'),y.T,sr,subtype='PCM_24')
    # float WAV is intentional: preserve unclipped level-matched peaks.
    sf.write(OUT/(cfg['name']+'_levelmatched.wav'),z.T,sr,subtype='FLOAT')
    bands0=band_levels(x);bands1=band_levels(z)
    test=dict(config=cfg,settings=settings,calibration=probes,best_calibration=best,full_effective_attenuation=gr,output_stats=s,level_match_gain_db=gain_db,matched_peak_dBFS=peak_matched,crest_change_dB=s['crest_dB']-summary['input_stats']['crest_dB'],spectral_delta_db={k:bands1[k]-bands0[k] for k in bands0},section_stats={} if os.environ.get('E26_QUICK') else by_section(x,y),alignment_samples=lag,render_seconds=elapsed,real_time_factor=x.shape[1]/sr/elapsed)
    summary['tests'].append(test);write_json()
    print('RESULT',json.dumps(test),flush=True)
    del y,z
if os.environ.get('E26_QUICK'):
    print('FINAL QUICK SUMMARY',json.dumps(summary),flush=True)
    sys.exit(0)
# For listening keep full matched results as float and build one lossless excerpt montage with common headroom.
clips=[('Dry',x)]
for cfg in configs:
    path=OUT/(cfg['name']+'_levelmatched.wav');a,_=sf.read(path,dtype='float32',always_2d=True);clips.append((cfg['name'],a.T))
# 4 bars each from first chorus and final chorus, same sample positions for every version.
def snippet(a):
    return np.concatenate([a[:,bar(25):bar(29)],np.zeros((2,sr//2),np.float32),a[:,bar(77):bar(81)]],axis=1)
max_peak=max(float(np.max(np.abs(snippet(a)))) for _,a in clips);common=min(1,.89/max_peak)
montage=[]
for name,a in clips:
    s=snippet(a)*common
    # very short fade at edit points avoids clicks, doesn't affect measured files
    s[:,:220]*=np.linspace(0,1,220,dtype=np.float32);s[:,-220:]*=np.linspace(1,0,220,dtype=np.float32)
    sf.write(OUT/(name+'_comparison.flac'),s.T,sr,subtype='PCM_24')
    montage.extend([s,np.zeros((2,sr),np.float32)])
sf.write(OUT/'comparison_montage.flac',np.concatenate(montage,axis=1).T,sr,subtype='PCM_24')
summary['common_preview_gain_db']=float(db(common));write_json()
print('FINAL SUMMARY',json.dumps(summary),flush=True)
