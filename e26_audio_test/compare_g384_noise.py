"""Supplementary noise and THD+N benchmark of exact uploaded E26 VST3."""
import pathlib,os,zipfile,hashlib,json,urllib.request
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt
from pedalboard import load_plugin
P=pathlib.Path(__file__).resolve().parent; OUT=P/'noise_results';OUT.mkdir(exist_ok=True)
FS=44100; SHA='aae069d9958708d6f2b1bb3c94e3a138dc31eecbc932431753e531d9e5ceb5f0'
z=P/'noise_vst.zip'
with z.open('wb') as f:
    for file in sorted((P/'assets'/'plugin').glob('*.part')):f.write(file.read_bytes())
with zipfile.ZipFile(z) as a:a.extractall(P/'noise_vst')
vst=next((P/'noise_vst').glob('*.vst3'))
assert hashlib.sha256(vst.read_bytes()).hexdigest()==SHA
plugin=load_plugin(str(vst));params=plugin.parameters
def get(key):
    k=min([k for k in params if key in k.lower()],key=len);return params[k]
def configure(noise,threshold):
    for name,val in [('ratio',.3325),('attack',.8),('release',.0625),('threshold',threshold),('makeup',0),('mix',0),('noise',noise),('bypass',0)]:
        get(name).raw_value=val
    return {k:str(v.get_text_for_raw_value(float(v.raw_value))) for k,v in params.items()}
def process(x):
    a=np.zeros((2,len(x)),np.float32);a[0]=x
    y=np.array(plugin(a,FS,buffer_size=512,reset=True),dtype=np.float64)
    assert y.shape==a.shape and np.isfinite(y).all()
    return y
sos=butter(4,[20,20000],btype='bandpass',fs=FS,output='sos')
def rms(a):
    return float(np.sqrt(np.mean(a*a)))
def db(a):return float(20*np.log10(max(a,1e-15)))
def noise(y,pilot=False):
    t=np.arange(len(y))/FS
    M=np.column_stack([np.ones(len(y)),np.sin(2*np.pi*1000*t),np.cos(2*np.pi*1000*t)]) if pilot else np.ones((len(y),1))
    c=np.linalg.lstsq(M,y,rcond=None)[0];res=y-M@c
    return dict(residual_RMS_dBFS=db(rms(sosfilt(sos,res)[FS:])),unfiltered_RMS_dBFS=db(rms(res)),pilot_peak_dBFS=db(np.hypot(c[1],c[2])) if pilot else None,dc=float(c[0]))
def tone(y):
    t=np.arange(len(y))/FS
    M=np.column_stack([np.ones(len(y)),np.sin(2*np.pi*1000*t),np.cos(2*np.pi*1000*t)])
    c=np.linalg.lstsq(M,y,rcond=None)[0];res=y-M@c
    fund=np.hypot(c[1],c[2])/np.sqrt(2)
    a=sosfilt(sos,res)[FS:]; h=[]
    for k in range(2,21):
        i=np.dot(y,np.cos(2*np.pi*1000*k*t))*2/len(y);q=np.dot(y,np.sin(2*np.pi*1000*k*t))*2/len(y);h.append(np.hypot(i,q)/np.sqrt(2))
    return dict(fundamental_peak_dBFS=db(fund*np.sqrt(2)),THD_percent=float(100*np.linalg.norm(h)/fund),THDN_percent=float(100*rms(a)/fund),harmonics_normalized_dB=[db(x/fund) for x in h])
ROOT='https://huggingface.co/datasets/bthomp23/SSL_bus_compressor_control_voltage_dataset/resolve/64f1aebb431da651fa0792956eade9516fb35ef3/calibration_signals/'
def read(path):
    p=P/path.split('/')[-1]
    if not p.exists():
        for n in range(3):
            try:
                with urllib.request.urlopen(ROOT+path,timeout=90) as f:p.write_bytes(f.read())
                break
            except Exception:
                if n==2:raise
    a,fs=sf.read(p,dtype='float64',always_2d=True);assert fs==FS
    return a[:,0]
x=read('audio_in/burst_1000Hz_1sec.wav')
hardware=read('audio_out/p062/burst_1000Hz_1sec_p062.wav')
summary={'digital_RMS_reference':'unity sample amplitude = 0 dBFS; full-scale sine RMS -3.0103 dBFS','band':'20 Hz to 20 kHz fourth-order Butterworth, first second discarded','sha256':SHA,'source':'p062 4:1, 10ms, 100ms captured G384 after burst, 10–25 seconds (residual after removing -80 dBFS pilot and DC)', 'hardware_capture_residual':noise(hardware[10*FS:25*FS],True),'variants':{}}
for n in (0,1):
    settings=configure(n,.6328125)
    y=process(x[:25*FS]); measured=noise(y[0,10*FS:25*FS],True)
    silence=process(np.zeros(12*FS,np.float32))
    silent=[noise(silence[k,2*FS:]) for k in (0,1)]
    # Turn threshold to least compression; verify fundamental level relative to input.
    tone_settings=configure(n,1)
    t=np.arange(4*FS)/FS
    z={}
    for lev in (-30,-24,-18,-12):
        yy=process(np.sin(2*np.pi*1000*t)*10**(lev/20))
        z[str(lev)]=tone(yy[0,FS:])
    result=dict(burst_settings=settings,matching_pilot_residual=measured,silent_input_noise=silent,
                tone_settings=tone_settings,tone_results=z)
    print('NOISE RESULT',n,json.dumps(result),flush=True)
    summary['variants'][str(n)]=result
(OUT/'noise_thdn.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print('COMPLETE',json.dumps(summary),flush=True)
