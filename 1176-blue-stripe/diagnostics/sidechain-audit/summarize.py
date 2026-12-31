"""Summaries compiled from actual native-solver CSV output; preserve failures."""
import csv, pathlib, math
P=pathlib.Path(__file__).parent
O=P/'report';O.mkdir(exist_ok=True)
def rows(path,kind):
 if not path.exists():return []
 return [r for r in csv.reader(path.open()) if r and r[0]==kind]
def write(name,header,items):
 with (O/name).open('w') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(items)
profiles={
 0:'previous C22=12n, R54=12k, C27 missing; original ladder',
 1:'early A candidate C22=.22u C27=.022u R54=470 R57=270k; R6/R7=560k, C6a absent',
 2:'AB candidate C22=.22u C27=.012u R54=12k R57=270k, R6/R7=2.2M, C6a=6.8p',
 3:'early A user combination C22=.22u C27=.012u R54=470 R57=470k',
 4:'AB user combination C22=.22u C27=.012u R54=470 R57=470k',
 5:'early A user combination C22=.22u C27=.012u R54=12k R57=270k',
 6:'AB 1.2k transcription comparison C22=.22u C27=.012u R54=1.2k R57=270k',
 7:'early A candidate C22=.22u no C27 R54=620 R57=270k',
 8:'Hairball v1.14 clone reference (6.8p, divider, later control amp)',
 9:'early A sensitivity: C22 directly Q1 gate-to-source instead of CV-to-source',
 10:'Hairball sensitivity: C22 directly gate-to-source',
 14:'AB candidate with Hairball-style bias divider, R46=8.2k (experimental)',
}
def path(p,kind):
 b=P/('corrected-ab/results' if p in {2,4,6,14} else 'v2' if p<8 else 'v3')
 return b/f'{kind}{p}.csv'
def timing_summary():
 data=[]
 for p,v in profiles.items():
  for setting in ('fast','slow'):
   run=rows(path(p,setting),'TIMING')
   if not run:continue
   r=run[0]
   if len(r)<18:continue
   attack=rows(path(p,'burst'+setting),'BURST')
   qb=path(p,setting).parent/f'cal{p}.log'
   cal=next(csv.reader(qb.open())) if qb.exists() and qb.stat().st_size else []
   data.append([p,v,setting,*r[1:19],*(attack[0][2:] if attack else ['']*5),*(cal[1:4] if len(cal)>3 else ['']*3),abs(float(r[11])-10)<=.25])
 write('factory_timing.csv',['profile','circuit','release_endpoint','ratio','attack_electrical','release_electrical','frequency_hz','target_high_dBu','target_low_dBu','input_rotation','output_rotation','measured_high_dBu','measured_low_dBu','actual_high_GR_dB','GR_off_reference_dBu','recovered_excursion_dB','release_63pct_final_ms','release_63pct_excursion_ms','release_95pct_excursion_ms','runtime_failed_samples','reference_startup_failures','burst_peak_us','burst_min_us','burst_peak_to_min_us','burst_peak_V','burst_min_V','qbias_rotation','qbias_V','qbias_drop_dB','actual_GR_within_0p25dB'],data)
def nodes():
 data=[];dis=[];burst=[]
 for p,v in profiles.items():
  for setting in ['fast','slow']:
   f=path(p,setting)
   data.extend([p,setting,*r[1:]] for r in rows(f,'NODE'))
   for r in rows(f,'TRACE'):
    t=float(r[1]); # keep transient detail / 100ms overall; original trace is reproducible.
    if 0<=t<=.02 or (t>=0 and abs(t*10-round(t*10))<.011):dis.append([p,setting,*r[1:]])
   for r in rows(path(p,'burst'+setting),'BURST_TRACE'):burst.append([p,setting,*r[1:]])
 write('factory_nodes.csv',['profile','release_endpoint','stage','ratio','node','DC_V','AC_RMS_V'],data)
 write('discharge_path.csv',['profile','release_endpoint','seconds_after_step','output_rms_V','CV_V','Q1_gate_V','R7_current_A','release_pot_current_A','attack_pot_to_cv_current_A','threshold_V','terminal_in_instantaneous_V'],dis)
 write('burst_waveforms.csv',['profile','release_endpoint','time_us','GR_on_raw_V','GR_off_raw_V','CV_V','Q1_gate_V'],burst)
def dc():
 d=[]
 for p in profiles:
  f=(P/'corrected-ab/results' if p in {2,4,6,14} else P/'historical/results')/f'dc{p}.csv'
  d.extend([p,*r[1:]] for r in rows(f,'DC'))
 write('dc_taps.csv',['profile','qbias_rotation','ratio','initialized','V30','VN10','A8','A12','A20','B4','B8','B12','B20','QBIAS','THRESH','CV','Q1_GATE','Q7_B','Q7_C','Q7_E','Q8_E','Q8_EMITTER_TAIL','Q10_EMITTER_TAIL','Q9_C','Q9_INTERNAL_B'],d)
def hair():
 table={4:(.04,-1.54,.62),8:(.10,-2.37,1.20),12:(.16,-3.20,1.78),20:(.38,-5.85,3.65)}
 d=[]
 for p in profiles:
  sources=[('isolated_gain_control',P/'v3'/f'hair{p}.csv')]
  if p in {2,4,6,14}:sources=[('isolated_gain_control',P/'corrected-ab/results'/f'hair{p}.csv')]
  for name in ['isolated','exact']:
   sources.append((f'{name}_long_settle',P/'historical/results'/f'hair-{name}{p}.csv'))
  for mode,f in sources:
   if p in {2,4,6} and mode.endswith('long_settle'):continue # historical 68p exploratory
   for r in rows(f,'HAIR'):
    if len(r)<10:continue
    ratio=int(r[1])
    d.append([p,mode,*r[1:],*table.get(ratio,('','',''))])
 write('hardware_voltage_compare.csv',['profile','test_mode','ratio','TP22_AC_V','TP21_DC_V','CR3_AC_V','actual_input_RMS_V','Q1_drain_AC_V','preamp_out_AC_V','CV_DC_V','failures_including_startup','hardware_TP22_AC_V','hardware_TP21_DC_V','hardware_CR3_AC_V'],d)
def meter():
 d=[]
 for p in [8,11,12,13]:
  for setting in ['fast','slow']:
   f=P/'v4'/f'{setting}{p}.csv'
   r=rows(f,'TIMING')
   if not r:continue
   rn=rows(f,'NODE');m={i[3]:float(i[4]) for i in rn if i[1]=='high'}
   d.append([p,'CV R65 disconnected' if p==8 else f'R65=3.9M, meter load { {11:3900,12:1000,13:10000}[p]} ohm assumed',setting,*r[0][11:18],*[m.get(k,'') for k in ['CV','M.GATE','M.SOURCE','M.DRAIN','M.Q12C','M.Q13C']],(m['CV']-m['M.GATE'])/3.9e6 if p!=8 else 0])
 write('meter_loading.csv',['profile','meter_case','release_endpoint','actual_GR_dB','off_reference_dBu','actual_recovered_excursion_dB','release_63final_ms','release_63excursion_ms','release_95excursion_ms','runtime_failed_samples','CV_V','meter_gate_V','meter_source_V','meter_drain_V','Q12_collector_V','Q13_collector_V','mean_R65_current_A'],d)
def aes():
 d=[]
 for base,p in [(P/'historical/aes',1),(P/'corrected-ab/aes',2)]:
  for f in sorted(base.glob(f'p{p}r*.csv')):
   timing=rows(f,'TIMING')
   if not timing:continue
   r=timing[0]
   trace=rows(f,'TRACE')
   if not trace:continue
   import statistics
   a=[(float(x[1])+4,float(x[2])) for x in trace if -4<=float(x[1])<0]
   steady=statistics.mean([y for t,y in a if t>3.9]) if any(t>3.9 for t,y in a) else float('nan')
   peak=max([y for t,y in a if t<.1],default=float('nan'))
   tp=next((t for t,y in a if t<.1 and y==peak),0)
   def crossing(frac):
    if not math.isfinite(peak) or peak<steady*1.03:return float('nan')
    return next((1000*(t-tp) for t,y in a if t>=tp and y<=peak-frac*(peak-steady)),float('nan'))
   d.append([p,*r[1:18],crossing(.63212056),crossing(.95),abs(float(r[11])-5.8)<=.25])
 write('aes_timing.csv',['profile','ratio','attack_fraction','release_fraction','freq_Hz','high_target_dBu','low_target_dBu','input_rotation','output_rotation','measured_high_dBu','measured_low_dBu','actual_incremental_GR_dB','GR_off_high_reference_dBu','recovered_excursion_dB','release_63final_ms','release_63excursion_ms','release_95excursion_ms','runtime_failed_samples','attack_63excursion_ms','attack_95excursion_ms','depth_within_0p25dB'],d)
timing_summary();nodes();dc();hair();meter();aes()
