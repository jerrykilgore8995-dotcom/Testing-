"""Full-physics separate Hairball 1.14 test using UREI LN service section 14.
The LN procedure is an engineering benchmark; no claim that it was the exact
Rev A production procedure. No timing tweaks; calibrate one dB Q-bias first.
"""
import os,time,json,math,sys,uuid,multiprocessing as mp
import numpy as np
from scipy.optimize import brentq
from hairball_revA_circuit import SP,P,netlist,prepare
from ngspice_runner import Spice
OUT=P/'results'/'hairball_revA_factory'
OUT.mkdir(exist_ok=True)
NODES=['blue','inp','cv','xgr.gate','qbias','thresh','v30','vn10','xdet.det','xdet.atw','xdet.rlw','paout','scin']
def dbu(v):return 20*math.log10(max(1e-20,v)/.775)
class Bench:
 def __init__(self):
  os.chdir(SP);self.s=Spice();self.p=SP/f'hairball_fixture_{uuid.uuid4().hex}.cir'
 def source(self,kw,signal=None):
  n=netlist(**kw)
  if kw.get('burst_solver'):n=n.replace('method=gear maxord=2','method=gear maxord=2 itl4=100 chgtol=1e-14').replace('reltol=.0005 abstol=1e-12 vntol=1e-7','reltol=.001 abstol=1e-10 vntol=1e-6')
  if signal:n=n.replace(next(x for x in n.splitlines() if x.startswith('VIN ')),signal)
  self.p.write_text(n);self.s.source(self.p)
 def ac(self,kw):
  self.source(kw);f=kw.get('frequency',2000);self.s.cmd(f'ac lin 1 {f} {f}')
  return abs(self.s.vec('v(inp)')[0]),abs(self.s.vec('v(blue)')[0])
 def amp(self,kw,level):
  v,_=self.ac(dict(kw,gr=False))
  return 2*.775*math.sqrt(2)*10**(level/20)/v
 def run(self,kw,amp,dur,signal=None,dt=20e-6,nodes=NODES):
  f=kw.get('frequency',2000)
  self.source(kw,signal or f'VIN SRC 0 SIN(0 {amp:.14g} {f}) AC 2')
  self.s.cmd('save '+' '.join(f'v({x})' for x in nodes))
  self.s.cmd(f'tran {dt} {dur} 0 {dt}')
  t=self.s.vec('time')
  if t[-1]<dur-2*dt:raise RuntimeError(str(self.s.log[-20:]))
  return t,{n:self.s.vec('v('+n+')') for n in nodes}
 def rms(self,t,y,start,end,f):
  ts=np.arange(round((end-start)*f*48))/(f*48)+start
  v=np.interp(ts,t,y)
  return float(np.std(v))
 def measure(self,kw,amp,dur=.22,nodes=['blue','inp','cv','v30','vn10','xgr.gate','xmeter.dm','xmeter.cm12','xmeter.cm13','xmeter.sm']):
  t,y=self.run(kw,amp,dur,dt=20e-6,nodes=nodes)
  k=t>dur-.05;f=kw.get('frequency',2000)
  return dict(out_dbu=dbu(self.rms(t,y['blue'],dur-.05,dur,f)),in_dbu=dbu(self.rms(t,y['inp'],dur-.05,dur,f)),dc={n:float(np.mean(v[k])) for n,v in y.items()})
def calibration():
 b=Bench()
 kw=dict(frequency=1000,gr=False,rotation=.9,output=.2,bias=1,attack=1,release=0)
 amp=b.amp(kw,0)
 def acout(out):
  i,o=b.ac(dict(kw,output=out));return 20*np.log10(o/i)
 out=brentq(lambda v:acout(v)-11,.001,1)
 kw['output']=out
 ref=b.measure(kw,amp)
 # Correct output trim using actual measured terminal signal, not small-signal reference.
 for _ in range(3):
  if abs(ref['out_dbu']-11)<.02:break
  kw['output']*=10**((11-ref['out_dbu'])/20)
  ref=b.measure(kw,amp)
 def drop_dc(v):
  i,o=b.ac(dict(kw,bias=v));return acout(kw['output'])-20*np.log10(o/i)
 bias=brentq(lambda x:drop_dc(x)-1,0,1,xtol=1e-6)
 # Actual signal Q-bias trim; criterion is reference minus 1.00dB.
 vals=[]
 def fun(x):
  m=b.measure(dict(kw,bias=x),amp);e=ref['out_dbu']-m['out_dbu']-1
  vals.append((float(x),m,e));print('QBIAS',x,e,flush=True);return e
 e=fun(bias)
 if abs(e)>.02:
  # monotonic bracket around the cutoff knee; use secant/bisection.
  lo=max(0,bias-.06);hi=min(1,bias+.06)
  bias=brentq(fun,lo,hi,xtol=2e-5)
  if abs(vals[-1][0]-bias)>.00001:fun(bias)
 best=min(vals,key=lambda x:abs(x[2]))
 bias,m,e=best
 result=dict(knobs=kw|dict(bias=bias),reference=ref,calibrated=m,drop_db=ref['out_dbu']-m['out_dbu'],source_peak_v=amp,bias=bias)
 (OUT/'qbias.json').write_text(json.dumps(result,indent=2));print('CALIBRATED',json.dumps(result),flush=True)
 return result
def setup(args):
 rel,hold,attack=args
 b=Bench();cal=json.loads((OUT/'qbias.json').read_text());kw=dict(frequency=2000,ratio=20,gr=True,bias=cal['bias'],attack=attack,release=rel,output=.1)
 # Actual 10 dB reduction, measure GR-off and GR-on at exact same knobs and physical input.
 # Fast trial duration 0.22s first for the control position; final hold measured separately.
 # To avoid repeated 4s transients, iterate on 0.4s then evaluate long hold and record actual depth.
 def trial(rot,d=.3):
  k=kw|dict(rotation=rot);amp=b.amp(k,-10)
  off=b.measure(k|dict(gr=False),amp,dur=.17,nodes=['blue','inp'])
  on=b.measure(k,amp,dur=d,nodes=['blue','inp','cv','xgr.gate'])
  err=off['out_dbu']-on['out_dbu']-10
  print('TRIAL',rel,attack,rot,err,flush=True)
  return err,rot,amp,off,on
 # 80dB Tpad scale; full on may be extremely compressed; bracket physically.
 low=.70;high=1.;a=trial(high);c=trial(low)
 if a[0]<0 or c[0]>0:raise RuntimeError(f'10dB GR not bracketed {a} {c}')
 best=min([a,c],key=lambda x:abs(x[0]))
 for _ in range(7):
  # interpolated first; clamp interior to ensure convergence
  x=np.clip(a[1]-a[0]*(a[1]-c[1])/(a[0]-c[0]),c[1]+.1*(a[1]-c[1]),a[1]-.1*(a[1]-c[1]))
  q=trial(float(x))
  if abs(q[0])<abs(best[0]):best=q
  if abs(q[0])<.035:break
  if q[0]>0:a=q
  else:c=q
 err,rot,amp,off,on=best;kw['rotation']=rot
 # +10dBu uncompressed setup reference, same gain reduction knob.
 kw['output']*=10**((10-off['out_dbu'])/20)
 off=b.measure(kw|dict(gr=False),amp,dur=.2,nodes=['blue','inp'])
 if abs(off['out_dbu']-10)>.03:
  kw['output']*=10**((10-off['out_dbu'])/20)
  off=b.measure(kw|dict(gr=False),amp,dur=.2,nodes=['blue','inp'])
 # 2kHz continuous high, then the mandated 20dB down step. The long hold
 # is explicit because archival factory manual does not state the duration.
 # Persist the independently calibrated setup before the long transient.
 setup_record=dict(kw=kw,source_high_peak_v=amp,compressed_high_dbu=off['out_dbu']-10,ref_dbu=off['out_dbu'],trial_error_db=err)
 (OUT/f'setup_{rel}_{attack}.json').write_text(json.dumps(setup_record,indent=2))
 print('SETUP_DONE',json.dumps(setup_record),flush=True)
 tail=4.5 if rel else 3.0;dur=hold+tail
 sig=f'VAMP AMPL 0 PWL(0 {amp} {hold-1e-9} {amp} {hold} {amp/10} {dur} {amp/10})\nBINPUT SRC 0 V=V(AMPL)*sin(2*pi*2000*time)'
 t,y=b.run(kw,amp,dur,sig,dt=20e-6)
 f=2000;cycles=int(round(dur*f));ts=(np.arange(cycles*40)+.5)/(f*40)
 yc=np.interp(ts,t,y['blue']).reshape(-1,40);env=np.std(yc,axis=1);tt=(np.arange(cycles)+.5)/f
 ih=(tt>=hold-.05)&(tt<hold);il=tt>dur-.1;ir=tt>=hold
 final=float(env[il].mean());initial=float(env[ir][1]);vhigh=float(env[ih].mean())
 tr=tt[ir]-hold;ev=env[ir];cross=np.flatnonzero((ev[:-2]>=.6321205588*final)&(ev[1:-1]>=.6321205588*final)&(ev[2:]>=.6321205588*final))
 def cyc(name,mask):
  x=np.interp(ts,t,y[name]).reshape(-1,40);return float(np.std(x,axis=1)[mask].mean())
 def dmean(name,mask):
  return float(np.interp(tt,t,y[name])[mask].mean())
 result=dict(release=rel,attack=attack,hold_s=hold,kw=kw,source_high_peak_v=amp,high_input_dbu=dbu(cyc('inp',ih)),low_input_dbu=dbu(cyc('inp',il)),uncompressed_ref_dbu=off['out_dbu'],compressed_high_dbu=dbu(vhigh),actual_gr_db=off['out_dbu']-dbu(vhigh),release_63_final_ms=float(tr[cross[0]]*1000) if len(cross) else None,final_output_dbu=dbu(final),cv_high=dmean('cv',ih),gate_high=dmean('xgr.gate',ih),cv_final=dmean('cv',il),gate_final=dmean('xgr.gate',il),rails_high=[dmean('v30',ih),dmean('vn10',ih)],depth_matched=abs(off['out_dbu']-dbu(vhigh)-10)<.15)
 np.savetxt(OUT/f'release_{rel}_{attack}_trace.csv',np.column_stack([tt,env,*[np.interp(tt,t,y[n]) for n in NODES[2:]]]),delimiter=',',header='time,output_rms,'+','.join(NODES[2:]),comments='')
 (OUT/f'release_{rel}_{attack}.json').write_text(json.dumps(result,indent=2));print('RELEASE_DONE',json.dumps(result),flush=True)
 return result
def attack_burst(args):
 setting,release_json=args
 d=json.loads(Path(release_json).read_text());b=Bench();kw=d['kw']|dict(attack=setting,frequency=20000,burst_solver=True)
 amp=d['source_high_peak_v'];start=1.5;dur=1.5014
 # First warm up from power-on equilibrium using full physical rails.
 # No input for 1.5s; exactly 1ms gate at 20kHz, same generator amplitude
 # as the independently calibrated 2kHz sine reference.
 sig=f'VAMP AMPL 0 PWL(0 0 {start-1e-10} 0 {start} {amp} {start+.001} {amp} {start+.0010000001} 0 {dur} 0)\nBINPUT SRC 0 V=V(AMPL)*sin(2*pi*20000*(time-{start}))'
 # Avoid wasting .25us maximum step over silence: ngspice transient command
 # saves only gated portion; piecewise source maximum step via two-stage run
 # coarse integration then breakpoints at burst. Fixed step <=.5us required
 # during burst; use adaptive 5us max overall and set fine via gate breakpoints.
 # For exact microsecond resolution, generate explicit time breakpoints with PWL input sine.
 tt=np.arange(0,.00100001,.25e-6);v=amp*np.sin(2*np.pi*20000*tt)
 points=' '.join(f'{start+x:.9f} {y:.10g}' for x,y in zip(tt,v))
 sig=f'VIN SRC 0 PWL(0 0 {start-1e-9} 0 {points} {start+.001000001} 0 {dur} 0)'
 t,y=b.run(kw,amp,dur,sig,dt=25e-6,nodes=['blue','inp','cv','xgr.gate','v30','vn10'])
 mask=(t>=start)&(t<=start+.001);tt=t[mask]-start;vv=y['blue'][mask];ts=np.arange(1,4000)*.25e-6
 v=np.interp(ts,tt,vv)
 # peak positions using absolute value peaks (not envelope 63%).
 from scipy.signal import find_peaks
 ab=np.abs(v);p,_=find_peaks(ab,distance=60)
 p=p[(ts[p]<.001)&(ab[p]>.01)]
 first=p[np.argmax(ab[p[:min(4,len(p))]])] if len(p) else 0
 last=p[p>=first][np.argmin(ab[p[p>=first]])] if len(p) else 0
 ref=.775*10**(d['compressed_high_dbu']/20)*math.sqrt(2)
 result=dict(attack=setting,release=0,burst_reference_2khz_peak_v=ref,peak_first_v=float(ab[first]),minimum_peak_v=float(ab[last]),peak_to_minimum_us=float((ts[last]-ts[first])*1e6),min_vs_ref_db=20*math.log10(max(ab[last],1e-20)/ref),peaks=[(float(ts[i]*1e6),float(ab[i])) for i in p],max_actual_step_us=float(np.max(np.diff(tt))*1e6))
 np.savetxt(OUT/f'attack_{setting}_trace.csv',np.column_stack([tt,*[w[mask] for w in y.values()]]),delimiter=',',header='time,'+','.join(y),comments='')
 (OUT/f'attack_{setting}.json').write_text(json.dumps(result,indent=2));print('ATTACK_DONE',json.dumps(result),flush=True);return result
from pathlib import Path
if __name__=='__main__':
 prepare()
 if sys.argv[1]=='cal':calibration()
 elif sys.argv[1]=='release':
  with mp.Pool(2) as p:p.map(setup,[(0,1.,1),(1,1.,1)])
 elif sys.argv[1]=='attack':
  with mp.Pool(2) as p:p.map(attack_burst,[(x,str(OUT/'setup_0_1.json')) for x in (0,1)])
