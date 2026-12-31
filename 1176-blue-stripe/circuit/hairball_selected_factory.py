"""Selected physical Hairball VST variant: repeat the independent SPICE
reference with the same components and meter calibration as the native export."""
import json,multiprocessing as mp
import numpy as np
from pathlib import Path
import hairball_revA_factory_test as ft
from hairball_revA_circuit import P,prepare
from scipy.signal import find_peaks
BASE=P/'results'/'hairball_revA_loaded'
OUT=P/'results'/'hairball_vst_selected_spice'
OUT.mkdir(exist_ok=True)
TRIM=dict(selected=True,meter_null=.435188293,meter_zero=.700596749,meter_tracking=441.893846)
def release(r):
 b=ft.Bench();k=json.loads((BASE/f'setup_{r}_1.json').read_text());kw=k['kw']|TRIM
 amp=k['source_high_peak_v']
 off=b.measure(kw|dict(gr=False),amp,dur=.2,nodes=['blue','inp'])
 low=b.measure(kw,amp/10,dur=.3,nodes=['blue','inp'])
 hold=1.;dur=hold+(1.4 if r else .8)
 sig=f'VAMP AMPL 0 PWL(0 {amp} {hold-1e-9} {amp} {hold} {amp/10} {dur} {amp/10})\nBINPUT SRC 0 V=V(AMPL)*sin(2*pi*2000*time)'
 t,y=b.run(kw,amp,dur,sig,dt=25e-6,nodes=['blue','inp','cv','xgr.gate'])
 cycles=int(round(dur*2000));ts=(np.arange(cycles*48)+.5)/(2000*48);tt=(np.arange(cycles)+.5)/2000
 env=np.std(np.interp(ts,t,y['blue']).reshape(-1,48),axis=1)
 il=tt>=hold;ih=(tt>=hold-.05)&(tt<hold)
 cross=np.where(il&(env>=.6321205588*.775*10**(low['out_dbu']/20)))[0]
 d=dict(depth_db=off['out_dbu']-ft.dbu(env[ih].mean()),source_input_dbu=off['in_dbu'],reference=off['out_dbu'],low_reference=low['out_dbu'],release_ms=(tt[cross[0]]-hold)*1000 if len(cross) else None)
 (OUT/f'release_{r}.json').write_text(json.dumps(d,indent=2));print('SPICE',r,d,flush=True)
def attack(a):
 d=json.loads((BASE/'setup_0_1.json').read_text());d['kw']|=TRIM
 p=OUT/'setup.json';p.write_text(json.dumps(d))
 ft.OUT=OUT;ft.attack_burst((a,str(p)))
if __name__=='__main__':
 prepare(True)
 with mp.Pool(4) as pool:
  jobs=[pool.apply_async(release,(r,)) for r in (0,1)]+[pool.apply_async(attack,(a,)) for a in (0,1)]
  for j in jobs:j.get()
