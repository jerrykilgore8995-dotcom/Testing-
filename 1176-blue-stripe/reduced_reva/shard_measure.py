#!/usr/bin/env python3
"""Independent direct-measurement shards; full grid and anchor results stay distinct."""
import argparse, csv, io, itertools, json, math, subprocess, time
from pathlib import Path
import numpy as np
from scipy.interpolate import RegularGridInterpolator

RATIOS=[4,8,12,20,0]
LEVEL_GROUPS=np.array_split(np.arange(-200,201),4)
GRID=np.arange(101)
ROT=.69071484375
OUT=.08310449306347707
P=1-1/math.e
SR=88200
STAGES=['input','primary','secondary','grn','preamp','collector','slate','output']

def db(v):return 20*np.log10(np.maximum(1e-20,v)/.775)
def gr(off,on):return 20*np.log10(np.maximum(1e-20,off)/np.maximum(1e-20,on))
def rms(x):return float(np.std(x))
def mean(x):return float(np.mean(x))
def median(x):return float(np.median(x))
def cross(t,y,start,target,inc):
    ids=np.flatnonzero((t>=start)&((y>=target) if inc else (y<=target)))
    if not len(ids):return None
    i=int(ids[0])
    if i and t[i-1]>=start and y[i]!=y[i-1]:
        return float(t[i-1]+(t[i]-t[i-1])*(target-y[i-1])/(y[i]-y[i-1])-start)
    return float(t[i]-start)

class Measure:
    def __init__(self,bench,ratio,output):
        self.bench=str(Path(bench).resolve());self.ratio=ratio;self.output=output
        self.amps={};self.baselines={};self.bursts={};self.rotation=ROT;self.output_rotation=OUT;self.factory=False
    def run(self,mode,a,r,level,test,active=1,f=2000,amp=0,sr=SR):
        cmd=[self.bench,str(mode),str(self.ratio),str(a/100),str(r/100),str(level),str(sr),str(self.rotation),str(self.output_rotation),test,str(active),str(f),str(amp)]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        if p.returncode:
            raise RuntimeError(f'{cmd[1:]}: {p.returncode} {p.stderr[-1000:]}')
        x=np.genfromtxt(io.StringIO(p.stdout),delimiter=',',names=True)
        if not len(x) or not all(np.isfinite(x[k]).all() for k in x.dtype.names):
            raise RuntimeError('incomplete/non-finite direct waveform')
        return x
    def amplitude(self,lev,f):
        key=lev,f,self.rotation,self.output_rotation
        if key not in self.amps:
            amp=.601728618318971*10**((lev+10)/20)
            for _ in range(3):
                x=self.run(1,100,0,lev,'tone',0,f,amp)
                err=lev-float(db(rms(x['input'])))
                if abs(err)<.005:break
                amp*=10**(err/20)
            self.amps[key]=amp
        return self.amps[key]
    def baseline(self,l):
        key=l,self.rotation,self.output_rotation
        if key not in self.baselines:
            amp=self.amplitude(l,2000)
            x=self.run(1,100,0,l,'step',0,2000,amp)
            self.baselines[key]=(median(x['output_rms'][(x['t']>1.15)&(x['t']<1.29)]),median(x['output_rms'][x['t']>x['t'][-1]-.15]))
        return self.baselines[key]
    def burst_baseline(self,l):
        key=l,self.rotation,self.output_rotation
        if key not in self.bursts:
            amp=self.amplitude(l,2000 if self.factory else 20000)
            x=self.run(1,100,0,l,'burst',0,20000,amp)
            self.bursts[key]=x
        return self.bursts[key]
    def timing(self,mode,l,a,r):
        lev=l/10;offhi,offlo=self.baseline(lev);amp=self.amplitude(lev,2000)
        x=self.run(mode,a,r,lev,'step',1,2000,amp)
        t=x['t'];high=(t>1.15)&(t<1.29);pre=(t>.20)&(t<.29);tail=t>t[-1]-.15
        y=x['output_rms'];final=median(y[tail]);v0=float(y[np.flatnonzero(t>=1.3)[0]])
        highgr=float(gr(offhi,median(y[high])));lowgr=float(gr(offlo,final));initialgr=float(gr(offlo,v0))
        row={'kind':'direct_nodal','mode':mode,'ratio':self.ratio or 'ALL','level_tenth_dbu':l,'attack_pct':a,'release_pct':r,
          'input_rotation':self.rotation,'output_rotation':self.output_rotation,'actual_high_input_dbu':float(db(median(x['input_rms'][high]))),'actual_low_input_dbu':float(db(median(x['input_rms'][tail]))),
          'source_peak_v':amp,'high_gr_db':highgr,'low_gr_db':lowgr,'release_initial_gr_db':initialgr,'high_output_dbu':float(db(median(y[high]))),'low_final_output_dbu':float(db(final)),
          'relative_tail_drift_db':float(gr(median(y[tail]),median(y[t>t[-1]-.05]))),'release_factory63_ms':None,'release_audio63_ms':None,'release_db63_ms':None,'attack_peak_min_us':None,'attack63_from_uncompressed_us':None}
        # Distinguish factory 63% of the final voltage, 63% of amplitude recovery and 63% of dB recovery.
        valid=highgr-lowgr>=.3 and initialgr-lowgr>=.3
        if valid:
            for k,v in [('release_factory63_ms',P*final),('release_audio63_ms',v0+P*(final-v0))]:
                dt=cross(t,y,1.3,v,True)
                row[k]=None if dt is None else dt*1000
            gg=20*np.log10(np.maximum(1e-20,y)/offlo)
            dt=cross(t,gg,1.3,-initialgr+P*(initialgr-lowgr),True)
            row['release_db63_ms']=None if dt is None else dt*1000
        for k in ['cv','gate','qbias','det','attack_wiper','release_wiper']:
            yh=median(x[k][high]);yl=median(x[k][tail]);yp=median(x[k][pre])
            row[k+'_high_v']=yh;row[k+'_final_v']=yl;row[k+'_pre_v']=yp
            dt=cross(t,x[k],1.3,yh+P*(yl-yh),yl>yh) if abs(yh-yl)>1e-5 and valid else None
            row[k+'_release63_ms']=None if dt is None else dt*1000
        # 4MHz raw factory 20kHz burst. Extremum locations are not quantized to a 2kHz cycle.
        burst=self.run(mode,a,r,lev,'burst',1,20000,self.amplitude(lev,2000 if self.factory else 20000))
        baseline=self.burst_baseline(lev)
        yy=abs(burst['output']);tt=burst['t'];idx=np.flatnonzero((yy[1:-1]>=yy[0:-2])&(yy[1:-1]>yy[2:]))+1
        idx=idx[(tt[idx]>.000005)&(yy[idx]>.00001)]
        row['burst_actual_input_rms_dbu']=float(db(rms(burst['input'])))
        row['burst_peak_count']=len(idx)
        # Recompute peak times using actual local peaks; minimum after first large extremum.
        if len(idx)>2:
            ip=int(idx[0]);tailidx=idx[idx>ip]
            if len(tailidx) and yy[ip]>1.02*np.min(yy[tailidx]):
                iv=int(tailidx[np.argmin(yy[tailidx])]);row['attack_peak_min_us']=float((tt[iv]-tt[ip])*1e6);row['attack_min_at_capture_boundary']=bool(tt[iv]>.00095)
        # Absolute GR at half-cycle peaks, with GR-off alignment; no invented slow t63 beyond capture.
        n=100;m=len(yy)//n
        onp=np.max(yy[:m*n].reshape(m,n),axis=1);offp=np.max(abs(baseline['output'][:m*n]).reshape(m,n),axis=1)
        good=offp>.25*np.max(offp);g=gr(offp,onp);row['burst_last_gr_db']=median(g[-4:]);row['burst_same_source_peak_as_2k']=self.factory
        if row['burst_last_gr_db']>.3:
            hit=np.flatnonzero(good&(g>=P*row['burst_last_gr_db']))
            if len(hit):row['attack63_from_uncompressed_us']=float((hit[0]+.5)*25)
        row['timing_status']='measurable' if valid else 'no_measurable_gr_step'
        return row
    def audio(self,mode,l,f,active,test='tone'):
        lev=l/10;amp=self.amplitude(lev,f)
        x=self.run(mode,100,100 if f==20 else 50,lev,test,active,f,amp,176400)
        t=x['t'];win=np.hanning(len(t));w=2*win/np.sum(win)
        def comp(k,frequency):return np.sum(w*x[k]*np.exp(-2j*np.pi*frequency*t))
        inp=comp('input',f);out=comp('output',f)
        result={'kind':'direct_nodal','mode':mode,'ratio':self.ratio or 'ALL','test':test,'level_tenth_dbu':l,'frequency_hz':f,'active_gr':active,
          'actual_input_dbu':float(db(rms(x['input']))),'output_dbu':float(db(rms(x['output']))),'input_rotation':self.rotation,'output_rotation':self.output_rotation,'source_peak_v':amp,'release_pct':100 if f==20 else 50,'sample_rate':176400}
        if test=='tone':
            for k in STAGES:
                z=comp(k,f);result[k+'_fundamental_vrms']=float(abs(z)/math.sqrt(2));result[k+'_phase_deg']=float(np.angle(z/inp,deg=True))
            h=[abs(comp('output',i*f))/max(1e-20,abs(out)) for i in range(2,21) if i*f<88200 and i*f<=80000]
            for i,v in enumerate(h,2):result[f'K{i}_dbc']=float(20*np.log10(max(1e-20,v)))
            result['THD_available_harmonics_pct']=float(100*np.linalg.norm(h));result['highest_harmonic']=len(h)+1
        else:
            f2=7000 if f==60 else 20000
            z=abs(comp('output',f2));products=[f2-f,f2+f,f2-2*f,f2+2*f] if f==60 else [1000,18000,21000,2000]
            for fp in products:result[f'IMD_{fp}_Hz_dbc']=float(20*np.log10(max(1e-20,abs(comp('output',fp))/max(z,1e-20))))
            result['IMD_listed_products_pct']=float(100*math.sqrt(sum((abs(comp('output',fp))/max(z,1e-20))**2 for fp in products)))
        return result

    def factory_test(self):
        from scipy.optimize import brentq
        if self.ratio!=20:raise ValueError('Factory timing procedure is 20:1')
        self.factory=True
        rows=[]
        for mode in [0,1,2]:
            for release in [0,100]:
                for attack in [0,100]:
                    self.rotation=ROT;self.output_rotation=OUT
                    def midpoint(rotation,active):
                        self.rotation=rotation
                        amp=self.amplitude(-10,2000)
                        x=self.run(mode,attack,release,-10,'tone',active,2000,amp)
                        return float(db(rms(x['output'])))
                    try:
                        self.rotation=brentq(lambda v:midpoint(v,0)-midpoint(v,1)-10,.25,.99,xtol=.0002)
                        fixed=self.rotation
                        def level(o):
                            self.output_rotation=o
                            return midpoint(fixed,0)-10
                        self.output_rotation=brentq(level,.02,.4,xtol=.00001)
                        row=self.timing(mode,-100,attack,release)
                        row['factory_fixture']=True;row['matched_10db_gr']=abs(row['high_gr_db']-10)<=.1
                        row['factory_release_limit_pass']=bool(row['matched_10db_gr'] and row['release_factory63_ms'] is not None and (row['release_factory63_ms']>=50 if release==0 else row['release_factory63_ms']<=1100))
                        row['factory_attack_peak_limit_pass']=bool(row['matched_10db_gr'] and row['attack_peak_min_us'] is not None and (row['attack_peak_min_us']<20 if attack==100 else row['attack_peak_min_us']>800) and not row.get('attack_min_at_capture_boundary',False))
                    except Exception as e:row={'mode':mode,'attack_pct':attack,'release_pct':release,'factory_fixture':True,'error':str(e)}
                    rows.append(row);write(self.output/'factory_matched_direct.jsonl',row);print(json.dumps(row),flush=True)
        self.factory=False;self.rotation=ROT;self.output_rotation=OUT
        return rows

def write(fp,row):
    with fp.open('a') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
def plan(shard):
    ratio=RATIOS[shard//4];levels=LEVEL_GROUPS[shard%4]
    la=[int(levels[0]),int(levels[len(levels)//2]),int(levels[-1])]
    rot=[0,25,50,75,100]
    train=list(itertools.product(la,rot,rot))
    rng=np.random.default_rng(1176+shard);hold=[]
    while len(hold)<8:
        p=(int(rng.choice(levels)),int(rng.integers(101)),int(rng.integers(101)))
        if p not in train and p not in hold:hold.append(p)
    return ratio,levels,la,rot,train,hold

METRICS=['release_factory63_ms','release_audio63_ms','release_db63_ms','cv_release63_ms','gate_release63_ms','attack_peak_min_us','attack63_from_uncompressed_us','high_gr_db']
def interpolate(shard,output,rows):
    ratio,levels,la,rot,train,hold=plan(shard)
    lookup={(r['level_tenth_dbu'],r['attack_pct'],r['release_pct']):r for r in rows if r.get('mode')==1 and 'error' not in r}
    axes=(np.array(la),np.array(rot),np.array(rot))
    flat=np.array(np.meshgrid(levels,GRID,GRID,indexing='ij')).reshape(3,-1).T
    payload={};errors={};accepted=True
    for metric in METRICS:
        vals=np.array([lookup.get(k,{}).get(metric) if lookup.get(k,{}).get(metric) is not None else np.nan for k in train]).reshape(3,5,5)
        if metric=='high_gr_db':fn=RegularGridInterpolator(axes,vals,bounds_error=False,fill_value=np.nan);pred=fn(flat)
        else:
            vals[vals<=0]=np.nan
            fn=RegularGridInterpolator(axes,np.log(vals),bounds_error=False,fill_value=np.nan);pred=np.exp(fn(flat))
        es=[];miss=0
        for key in hold:
            actual=lookup.get(key,{}).get(metric)
            if actual is None:continue
            v=float(fn(np.array([key]))[0]);v=v if metric=='high_gr_db' else math.exp(v)
            if not math.isfinite(v):miss+=1;continue
            es.append(abs(v-actual)/max(abs(actual),.001))
        ok=bool(es) and not miss and max(es)<=.05
        accepted=accepted and ok
        errors[metric]={'held_out_count':len(es),'unpredictable':miss,'max_relative_error':max(es) if es else None,'passes_5_percent':ok}
        payload[metric]=pred.astype('float32').reshape(len(levels),101,101)
    np.savez_compressed(output/'predicted_unvalidated_grid.npz',level_tenth_dbu=levels,attack_pct=GRID,release_pct=GRID,**payload)
    return {'prediction_kind':'interpolation_not_direct_measurement','predicted_conditions':len(flat),'holdout_metrics':errors,'all_tested_metrics_pass_5_percent':accepted}

def main():
    pa=argparse.ArgumentParser();pa.add_argument('--shard',type=int,required=True,choices=range(20));pa.add_argument('--bench',required=True);pa.add_argument('--output',type=Path,required=True)
    pa.add_argument('--exhaustive',action='store_true');pa.add_argument('--start-offset',type=int,default=0);pa.add_argument('--max-cases',type=int,default=0);pa.add_argument('--pilot',action='store_true');pa.add_argument('--skip-audio',action='store_true')
    a=pa.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    ratio,levels,la,rot,train,hold=plan(a.shard);M=Measure(a.bench,ratio,a.output)
    file=a.output/'timing_direct.jsonl';audio=a.output/'audio_direct.jsonl'
    done={(r['mode'],r['level_tenth_dbu'],r['attack_pct'],r['release_pct']) for r in (json.loads(s) for s in file.read_text().splitlines()) if 'error' not in r} if file.exists() else set()
    if a.exhaustive:
        cases=itertools.islice(itertools.product(map(int,levels),range(101),range(101)),a.start_offset,a.start_offset+a.max_cases if a.max_cases else None)
    else:cases=iter(train+hold)
    if a.pilot:cases=iter([(la[1],100,0)])
    for l,b,c in cases:
        modes=[1] if a.exhaustive else [1,2]
        for mode in modes:
            if (mode,l,b,c) in done:continue
            try:row=M.timing(mode,l,b,c)
            except Exception as e:row={'mode':mode,'ratio':ratio,'level_tenth_dbu':l,'attack_pct':b,'release_pct':c,'error':str(e)}
            write(file,row);print(json.dumps(row),flush=True)
    if a.shard==12 and not a.exhaustive and not a.pilot:M.factory_test()
    if not a.exhaustive and not a.skip_audio:
        for l,f,mode,active in itertools.product(la if not a.pilot else [la[1]],[20,30,50,100,200,1000,2000,5000,10000,15000,20000] if not a.pilot else [1000],[0,2],[0,1]):
            try:row=M.audio(mode,l,f,active)
            except Exception as e:row={'mode':mode,'level_tenth_dbu':l,'frequency_hz':f,'active_gr':active,'error':str(e)}
            write(audio,row)
        if not a.pilot:
            for l,f,mode in itertools.product(la,[60,19000],[0,2]):
                try:row=M.audio(mode,l,f,1,'imd')
                except Exception as e:row={'mode':mode,'level_tenth_dbu':l,'frequency_hz':f,'test':'imd','error':str(e)}
                write(audio,row)
    rows=[json.loads(v) for v in file.read_text().splitlines()] if file.exists() else []
    summary={'shard':a.shard,'ratio':ratio or 'ALL','inclusive_level_range_dbu':[int(levels[0])/10,int(levels[-1])/10],'full_direct_conditions':len(levels)*10201,'completed_direct_timing_rows':sum('error' not in r for r in rows),'failed_timing_rows':sum('error' in r for r in rows),'planned_reference_anchors':len(train),'planned_holdouts':len(hold),'exhaustive':a.exhaustive,'pilot':a.pilot}
    if not a.exhaustive and not a.pilot:summary.update(interpolate(a.shard,a.output,rows))
    (a.output/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
