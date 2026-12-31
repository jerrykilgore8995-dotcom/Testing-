"""Repeat the independent circuit fixtures with the powered relay coil and
null/zero-corrected meter. The previous circuit is left as a diagnostic.
"""
import os,json,multiprocessing as mp,math
import numpy as np
from scipy.optimize import brentq
import hairball_revA_factory_test as ft
from hairball_revA_circuit import P
SRC=ft.OUT
DEST=P/'results'/'hairball_revA_loaded'
DEST.mkdir(exist_ok=True)
ft.OUT=DEST
def cal():
 b=ft.Bench();c=json.loads((SRC/'qbias.json').read_text());m=json.loads((SRC/'meter_dc_calibration.json').read_text())
 k=c['knobs']|dict(bias=1,relay_load=True,meter_null=m['null'],meter_zero=m['zero'])
 amp=b.amp(k,0);ref=b.measure(k,amp,dur=.22)
 k['output']*=10**((11-ref['out_dbu'])/20);ref=b.measure(k,amp,dur=.22)
 bias=c['bias']
 on=b.measure(k|dict(bias=bias),amp,dur=.22)
 err=ref['out_dbu']-on['out_dbu']-1
 if abs(err)>.02:
  # locally measured Q-bias slope ~40dB/electrical trim rotation
  for _ in range(4):
   bias+=err/40.
   on=b.measure(k|dict(bias=bias),amp,dur=.22)
   err=ref['out_dbu']-on['out_dbu']-1
   if abs(err)<.02:break
 d=dict(knobs=k|dict(bias=bias),reference=ref,calibrated=on,drop_db=ref['out_dbu']-on['out_dbu'],bias=bias)
 (DEST/'qbias.json').write_text(json.dumps(d,indent=2));print('LOADED_CAL',json.dumps(d),flush=True)
 return d
def release(rel):
 b=ft.Bench();c=json.loads((DEST/'qbias.json').read_text());prev=json.loads((SRC/f'setup_{rel}_1.json').read_text())
 k=prev['kw']|{key:c['knobs'][key] for key in ('bias','relay_load','meter_null','meter_zero')}
 amp=b.amp(k,-10)
 off=b.measure(k|dict(gr=False),amp,dur=.2,nodes=['blue','inp'])
 k['output']*=10**((10-off['out_dbu'])/20)
 off=b.measure(k|dict(gr=False),amp,dur=.2,nodes=['blue','inp'])
 # Matched-depth short setup before the release waveform, full physical circuit.
 on=b.measure(k,amp,dur=.3,nodes=['blue','inp','cv','xgr.gate'])
 er=off['out_dbu']-on['out_dbu']-10
 if abs(er)>.08:
  for _ in range(3):
   k['rotation']-=er/70
   amp=b.amp(k,-10)
   off=b.measure(k|dict(gr=False),amp,dur=.18,nodes=['blue','inp'])
   on=b.measure(k,amp,dur=.3,nodes=['blue','inp','cv','xgr.gate'])
   er=off['out_dbu']-on['out_dbu']-10
   if abs(er)<.08:break
 setup=dict(kw=k,source_high_peak_v=amp,compressed_high_dbu=off['out_dbu']-10,ref_dbu=off['out_dbu'],trial_error_db=er)
 (DEST/f'setup_{rel}_1.json').write_text(json.dumps(setup,indent=2));print('LOADED_SETUP',rel,json.dumps(setup),flush=True)
 hold=1.;dur=hold+(5.5 if rel else 3.)
 sig=f'VAMP AMPL 0 PWL(0 {amp} {hold-1e-9} {amp} {hold} {amp/10} {dur} {amp/10})\nBINPUT SRC 0 V=V(AMPL)*sin(2*pi*2000*time)'
 t,y=b.run(k,amp,dur,sig,dt=20e-6)
 f=2000;cycles=int(round(dur*f));ts=(np.arange(cycles*40)+.5)/(f*40);tt=(np.arange(cycles)+.5)/f
 env=np.std(np.interp(ts,t,y['blue']).reshape(-1,40),axis=1);ih=(tt>=hold-.05)&(tt<hold);il=tt>dur-.1;ir=tt>=hold
 fin=float(env[il].mean());vhigh=float(env[ih].mean());tr=tt[ir]-hold;ev=env[ir]
 cross=np.flatnonzero((ev[:-2]>=.6321205588*fin)&(ev[1:-1]>=.6321205588*fin)&(ev[2:]>=.6321205588*fin))
 def cyc(name,mask):return float(np.std(np.interp(ts,t,y[name]).reshape(-1,40),axis=1)[mask].mean())
 def dc(name,mask):return float(np.interp(tt,t,y[name])[mask].mean())
 d=dict(release=rel,hold_s=hold,kw=k,source_high_peak_v=amp,high_input_dbu=ft.dbu(cyc('inp',ih)),low_input_dbu=ft.dbu(cyc('inp',il)),uncompressed_ref_dbu=off['out_dbu'],actual_gr_db=off['out_dbu']-ft.dbu(vhigh),compressed_high_dbu=ft.dbu(vhigh),release_63_final_ms=float(tr[cross[0]]*1000) if len(cross) else None,final_output_dbu=ft.dbu(fin),cv_high=dc('cv',ih),gate_high=dc('xgr.gate',ih),cv_final=dc('cv',il),gate_final=dc('xgr.gate',il),rails_high=[dc('v30',ih),dc('vn10',ih)],tail_change_db=ft.dbu(fin)-ft.dbu(float(env[(tt>dur-.6)&(tt<dur-.5)].mean())))
 (DEST/f'release_{rel}_1.json').write_text(json.dumps(d,indent=2));print('LOADED_RELEASE',json.dumps(d),flush=True)
 np.savetxt(DEST/f'release_{rel}_trace.csv',np.column_stack([tt,env,*[np.interp(tt,t,y[n]) for n in ft.NODES[2:]]]),delimiter=',',header='time,output_rms,'+','.join(ft.NODES[2:]),comments='')
 return d
if __name__=='__main__':
 if __import__('sys').argv[1]=='cal':cal()
 elif __import__('sys').argv[1]=='release':
  with mp.Pool(2) as p:p.map(release,[0,1])
 elif __import__('sys').argv[1]=='attack':
  with mp.Pool(2) as p:p.map(ft.attack_burst,[(x,str(DEST/'setup_0_1.json')) for x in (0,1)])
