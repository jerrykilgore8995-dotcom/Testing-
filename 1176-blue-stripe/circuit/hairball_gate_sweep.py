"""Independent full-circuit candidate sweep, preserving C1/R6/R7/C6/C22.
Each selected Q1/Q11 model is matched and independently calibrated. The
gate and CV values are carrier-cycle means (not a sample at arbitrary phase).
No change to the production netlist or timing capacitors.
"""
import os, sys, re, itertools, json, multiprocessing as mp
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
import hairball_revA_factory_test as ft
from hairball_revA_circuit import SP,P
OUT=P/'results'/'hairball_gate_sweep'; OUT.mkdir(exist_ok=True)
MODEL=(SP/'hairball_revA_v114_devices.lib').read_text()
TRIM=dict(selected=True,relay_load=True,meter_null=.435188293,meter_zero=.700596749,meter_tracking=441.893846)
class CandidateBench(ft.Bench):
 def __init__(self,card):
  super().__init__()
  self.model=SP/('gate_candidate_'+self.p.stem+'.lib')
  vto,beta,lam,cap,pb,ig=card
  pattern=r'(?m)^\.model FET_5457_125_SELECTED .*'
  line=f'.model FET_5457_125_SELECTED NJF(LEVEL=1 CGS={3.58e-12*cap} CGD={3.58e-12*cap} PB={pb} IS={ig} N=1 FC=.5 VTO={vto} BETA={beta} LAMBDA={lam} B=1 RD=1 RS=1 KF=3.69295965777e-15 AF=1)'
  self.model.write_text(re.sub(pattern,line,MODEL))
 def source(self,kw,signal=None):
  from hairball_revA_circuit import netlist
  n=netlist(**kw).replace('.include hairball_revA_v114_devices.lib','.include '+self.model.name)
  if signal:n=n.replace(next(x for x in n.splitlines() if x.startswith('VIN ')),signal)
  self.p.write_text(n);self.s.source(self.p)
 def cleanup(self):
  self.p.unlink(missing_ok=True);self.model.unlink(missing_ok=True)
def run(card):
 vto,beta,lam,cap,pb,ig=card
 name='_'.join(str(v) for v in card);file=OUT/(name+'.json')
 if file.exists():return json.loads(file.read_text())
 b=CandidateBench(card)
 result=dict(card=card)
 try:
  # Analytical 2N5457 checks at the datasheet conditions; Rds contact drop
  # only makes the current slightly smaller.
  result['idss_ma']=1000*beta*vto*vto*(1+lam*15)
  result['yfs_ms']=1000*2*beta*abs(vto)*(1+lam*15)
  result['yos_us']=1e6*beta*vto*vto*lam
  result['ciss_pf']=3.58*cap*(1+(1+15/pb)**(-.5))
  if not (1<=result['idss_ma']<=5 and 1<=result['yfs_ms']<=5 and result['yos_us']<=50 and 4<=result['ciss_pf']<=6):raise ValueError('outside device limits')
  q=dict(TRIM,frequency=1000,gr=False,rotation=.9,output=.035,bias=1,attack=1,release=0)
  amp=b.amp(q,0)
  def measure(k,amp,dur=.18):
   return b.measure(k,amp,dur,nodes=['blue','inp','cv','xgr.gate'])
  base=measure(q,amp)
  def err(x):return base['out_dbu']-measure(q|dict(bias=x),amp)['out_dbu']-1.
  # Use AC bracket to seed real full signal fixture.
  def acerr(x):
   i,o=b.ac(q|dict(bias=x));i0,o0=b.ac(q);return 20*np.log10((o0/i0)/(o/i))-1.
  seed=brentq(acerr,.001,1,xtol=1e-5)
  lo=max(.001,seed-.09); hi=min(1,seed+.09)
  if err(lo)*err(hi)>0:lo,hi=.001,1.
  bias=brentq(err,lo,hi,xtol=.00025,maxiter=13)
  result['bias']=bias;result['qbias_drop_db']=1+err(bias)
  k=dict(TRIM,frequency=2000,gr=True,rotation=.889,output=.078,bias=bias,attack=1,release=0)
  amp=b.amp(k,-10)
  def trial(rot):
   kk=k|dict(rotation=rot)
   off=measure(kk|dict(gr=False),amp,.16)
   on=measure(kk,amp,.35)
   return off['out_dbu']-on['out_dbu']-10
  # secant near original calibrated control; fall back broad root.
  from scipy.optimize import root_scalar
  try:
   root=root_scalar(trial,x0=.885,x1=.895,method='secant',xtol=.00015,maxiter=7)
   if not root.converged or not .75<=root.root<=1:raise ValueError('root')
   rot=root.root
  except Exception:rot=brentq(trial,.75,1,xtol=.00015)
  k['rotation']=rot
  off=measure(k|dict(gr=False),amp,.18)
  k['output']*=10**((10-off['out_dbu'])/20)
  off=measure(k|dict(gr=False),amp,.18)
  result['knobs']=k;result['amp']=amp;result['input_dbu']=off['in_dbu'];result['ref_dbu']=off['out_dbu']
  # one second high hold, 2 seconds tail. All node values cycle-averaged.
  hold=1.;dur=3.;f=2000
  sig=f'VAMP AMPL 0 PWL(0 {amp} {hold-1e-9} {amp} {hold} {amp/10} {dur} {amp/10})\nBINPUT SRC 0 V=V(AMPL)*sin(2*pi*2000*time)'
  t,y=b.run(k,amp,dur,sig,dt=25e-6,nodes=['blue','inp','cv','xgr.gate','grn'])
  n=int(dur*f);ts=(np.arange(n*32)+.5)/(f*32);tt=(np.arange(n)+.5)/f
  a={x:np.interp(ts,t,y[x]).reshape(n,32) for x in y}
  env=a['blue'].std(axis=1);ih=(tt>=hold-.05)&(tt<hold);il=tt>dur-.1;ir=tt>=hold
  result['gr_db']=off['out_dbu']-ft.dbu(env[ih].mean());result['low_input_dbu']=ft.dbu(a['inp'].std(axis=1)[il].mean())
  ix=np.flatnonzero(ir&(env>=.6321205588*env[il].mean()));result['out_ms']=(tt[ix[0]]-hold)*1000 if len(ix) else None
  for node in ('cv','xgr.gate','grn'):
   ag=a[node].mean(axis=1);h=ag[ih].mean();l=ag[il].mean()
   ix=np.flatnonzero(ir&((ag-h)/(l-h)>=.6321205588));result[node+'_ms']=(tt[ix[0]]-hold)*1000 if len(ix) else None
   result[node+'_high']=float(h);result[node+'_final']=float(l)
  result['tail_drift_db']=20*np.log10(env[il][-20:].mean()/env[il][:20].mean())
  np.savetxt(OUT/(name+'.csv'),np.column_stack([tt[::10],env[::10],a['cv'].mean(axis=1)[::10],a['xgr.gate'].mean(axis=1)[::10]]),delimiter=',',header='t,output_rms,cv_mean,gate_mean',comments='')
 except Exception as e:result['error']=str(e)
 finally:b.cleanup()
 file.write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True);return result
if __name__=='__main__':
 # Select a range of Vp, transconductance, channel modulation and admissible
 # gate capacitances/IS without altering C1 or adding an artificial discharge.
 cards=[(-1.5,.0012,.008,1.,3.99,95.6e-15),
 (-1.2,.0015,.008,1.,3.99,95.6e-15),
 (-1.35,.0010,.008,1.,3.99,95.6e-15),
 (-1.35,.00155,.004,.85,3.99,95.6e-15),
 (-1.5,.00075,.008,.85,3.99,95.6e-15),
 (-1.5,.00155,.005,1.05,3.99,95.6e-15),
 (-1.65,.00065,.008,1.,3.99,95.6e-15),
 (-1.65,.0012,.006,.85,3.99,95.6e-15),
 (-1.75,.0007,.012,1.05,3.99,95.6e-15),
 (-1.5,.0012,.008,.85,3.99,300e-15),
 (-1.5,.0012,.008,1.05,3.99,1e-12),
 (-1.4,.00125,.005,1.0,3.0,300e-15)]
 if len(sys.argv)>1:run(cards[int(sys.argv[1])])
 else:
  with mp.Pool(4) as p:p.map(run,cards)
