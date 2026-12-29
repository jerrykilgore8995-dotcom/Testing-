"""Coherent-tone analysis. Native C++ executable emits stereo physical volts.
Run from repo: python tests/crush_measure.py /path/to/crush_measure documentation
The first 250ms settle; next 400ms is an integer-cycle FFT. No window.
dBFS references full-scale peak sine (8.7067 V). Harmonics through 20k.
"""
import csv,sys,subprocess,math
from pathlib import Path
import numpy as np
exe=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
def get(stage,rate,m,s,f,d,b=-999,r=0,noise=0):
    a=subprocess.run([exe,stage,str(rate),str(m),str(s),str(f),str(d),str(b),str(r),str(noise)],capture_output=True,check=True)
    z=np.frombuffer(a.stdout,np.float32).reshape(-1,2).astype(float)
    assert np.isfinite(z).all()
    fft=np.fft.rfft(z-z.mean(axis=0),axis=0)*2/len(z)
    return z,fft,int(a.stderr.decode().split('failures=')[1].split(',')[0])
def db(x):return 20*np.log10(np.maximum(np.abs(x),1e-15))
def save(name,rows):
    with (out/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def tone(stage,rate,m,s,f,d,base=None,b=-999,r=0,noise=0):
    z,sp,fail=get(stage,rate,m,s,f,d,b,r,noise)
    k=round(f*.4);amp=.775*np.sqrt(2)*10**(d/20);fund=sp[k,0]
    h=np.zeros(19)
    for j in range(2,21):
        if j*f<=20000 and k*j<len(sp):h[j-2]=abs(sp[k*j,0]/fund)
    row=dict(stage=stage,rate=rate,mode=m,specimen_or_tolerance=s,hz=f,dbu=d,bass_dbu=b,right_db=r,
        gain_db=float(db(fund/amp)),thd_pct=100*np.linalg.norm(h),even_pct=100*np.linalg.norm(h[::2]),odd_pct=100*np.linalg.norm(h[1::2]),
        lr_gain_error_db=float(db(sp[k,1]/fund)-r),lr_phase_error_deg=float(np.angle(sp[k,1]/fund,deg=True)),solver_failures=fail)
    if base is not None:
        bf=base[k,0];row.update(relative_gain_db=float(db(fund/bf)),relative_phase_deg=float(np.angle(fund/bf,deg=True)))
    else:row.update(relative_gain_db='',relative_phase_deg='')
    if b>-100:
        kb=24;row.update(bass_gain_db=float(db(sp[kb,0]/(.775*np.sqrt(2)*10**(b/20)))),
          imd60_pct=float(100*np.hypot(abs(sp[k-kb,0]),abs(sp[k+kb,0]))/abs(fund)),imd120_pct=float(100*np.hypot(abs(sp[k-2*kb,0]),abs(sp[k+2*kb,0]))/abs(fund)))
    else:row.update(bass_gain_db='',imd60_pct='',imd120_pct='')
    for j in range(2,21): row[f'K{j}_db']=float(db(h[j-2])) if j*f<=20000 else ''
    return row
rows=[]
for rate in (176400,192000,384000):
    for f,d in ([(50,18),(100,18),(200,18)]+[(f,d) for f in (1000,5000) for d in (4,12,18)] if rate==176400 else [(1000,18),(5000,18)]):
        for m in (1,2,3):rows.append(tone('stage',rate,m,0,f,d))
save('crush_physical_tones_v18.csv',rows)
print('standalone tonal results',len(rows),flush=True)
rows=[]
for spec in (3,2,4):
    for f,d in [(50,18),(100,18),(200,18),(1000,4),(1000,12),(1000,18),(5000,4),(5000,18),(10000,18),(15000,18),(19000,18)]:
        z,base,fail=get('engine',44100,0,spec,f,d)
        for m in (1,2,3):rows.append(tone('engine',44100,m,spec,f,d,base))
save('crush_full_engine_tones_v18.csv',rows)
print('full engine tonal results',len(rows),flush=True)
rows=[]
for tol in (0,1,3):
    for f in (100,1000,5000,10000):
        for m in (1,2,3):rows.append(tone('stage',176400,m,tol,f,18))
for spec in (3,2,4):
    for m in (1,2,3):
        for r in (0,-12):
            z,base,_=get('engine',44100,0,spec,1000,4,12,r)
            rows.append(tone('engine',44100,m,spec,1000,4,base,12,r))
save('crush_stereo_imd_v18.csv',rows)
print('stereo and IMD results',len(rows),flush=True)
# Pure-tone alias: in-band non-harmonic output. At a coherent frequency
# all expected harmonics occupy exact bins. Compare 44.1 vs 88.2 host
# (8x base internal rate) at the same frequency, exclude DC and known
# harmonics. Report maximum non-harmonic in-band spur and residual RMS.
rows=[]
for f in (7000,10000,13000,15000,17000,19000):
    for d in (4,18):
        for rate in (44100,88200):
            for m in (0,1,2,3):
                z,sp,fail=get('engine',rate,m,3,f,d);k=round(f*.4)
                a=np.abs(sp[:8001,0]);a[0]=0
                for h in range(k,len(a),k):a[h]=0
                index=int(np.argmax(a))
                rows.append(dict(hz=f,dbu=d,rate=rate,mode=m,spur_hz=index/.4,spur_dbfs=float(db(a[index]/8.7067)),
                  spur_dbc=float(db(a[index]/abs(sp[k,0]))),nonharmonic_rms_dbfs=float(db(np.linalg.norm(a)/8.7067)),solver_failures=fail))
save('crush_alias_v18.csv',rows)
print('alias results',len(rows),flush=True)
rows=[]
for spec in (3,2,4):
    for m in (0,1,2,3):
        z,sp,fail=get('engine',44100,m,spec,1000,-240,noise=1)
        rows.append(dict(specimen=spec,mode=m,l_noise_dbfs=float(db(np.std(z[:,0])*np.sqrt(2)/8.7067)),
                         r_noise_dbfs=float(db(np.std(z[:,1])*np.sqrt(2)/8.7067)),solver_failures=fail))
save('crush_noise_v18.csv',rows)
print('noise results',len(rows),flush=True)
