"""Windowed factory check at the matched 300ms high-tone setup.
A separately stabilized low-tone reference supplies the final amplitude so a
1.2s observation is sufficient to decide the UREI 1.1s limit. Full physical circuit."""
import json,multiprocessing as mp,numpy as np
import hairball_revA_factory_test as ft
from hairball_revA_circuit import P
D=P/'results'/'hairball_revA_loaded'
def run(rel):
 b=ft.Bench();d=json.loads((D/f'setup_{rel}_1.json').read_text())
 k=d['kw']|dict(burst_solver=True);amp=d['source_high_peak_v']
 # Separately settle the same circuit at the final, -30dBu tone.
 t,y=b.run(k,amp/10,.3,dt=25e-6,nodes=['blue','inp','cv','xgr.gate'])
 f=2000
 final=b.rms(t,y['blue'],.25,.3,f);lowinput=b.rms(t,y['inp'],.25,.3,f)
 hold=.3;dur=hold+(1.3 if rel else .7)
 sig=f'VAMP AMPL 0 PWL(0 {amp} {hold-1e-8} {amp} {hold} {amp/10} {dur} {amp/10})\nBINPUT SRC 0 V=V(AMPL)*sin(2*pi*2000*time)'
 t,y=b.run(k,amp,dur,sig,dt=25e-6,nodes=['blue','inp','cv','xgr.gate','v30','vn10'])
 cycles=int(round(dur*f));ts=(np.arange(cycles*48)+.5)/(f*48);tt=(np.arange(cycles)+.5)/f
 env=np.std(np.interp(ts,t,y['blue']).reshape(-1,48),axis=1);ih=(tt>=hold-.04)&(tt<hold);ir=tt>=hold
 tr=tt[ir]-hold;ev=env[ir];cross=np.flatnonzero((ev[:-2]>=.6321205588*final)&(ev[1:-1]>=.6321205588*final)&(ev[2:]>=.6321205588*final))
 high=b.rms(t,y['blue'],hold-.04,hold,f)
 res=dict(release=rel,high_hold_s=hold,loaded_high_input_dbu=ft.dbu(b.rms(t,y['inp'],hold-.04,hold,f)),loaded_low_input_dbu=ft.dbu(lowinput),uncompressed_reference_dbu=d['ref_dbu'],actual_high_gr_db=d['ref_dbu']-ft.dbu(high),low_steady_reference_dbu=ft.dbu(final),release_63_final_ms=float(tr[cross[0]]*1000) if len(cross) else None,observation_ms=float(tr[-1]*1000),within_factory_limit=bool(len(cross) and ((tr[cross[0]]>=.05) if rel==0 else (tr[cross[0]]<=1.1))),high_cv=float(np.interp(tt[ih],t,y['cv']).mean()),high_gate=float(np.interp(tt[ih],t,y['xgr.gate']).mean()))
 (D/f'release_windowed_{rel}.json').write_text(json.dumps(res,indent=2,default=lambda o:o.item()));print('WINDOWED',json.dumps(res,default=lambda o:o.item()),flush=True)
 np.savetxt(D/f'release_windowed_{rel}_trace.csv',np.column_stack([tt,env,np.interp(tt,t,y['cv']),np.interp(tt,t,y['xgr.gate'])]),delimiter=',',header='time,output_rms,cv,gate',comments='')
 return res
if __name__=='__main__':
 with mp.Pool(2) as p:p.map(run,[0,1])
