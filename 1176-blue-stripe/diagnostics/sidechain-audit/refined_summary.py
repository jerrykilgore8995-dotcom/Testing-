import csv,glob,math,statistics,pathlib
P=pathlib.Path(__file__).parent
g={}
allruns=[]
for f in sorted((P/'corrected-ab/refined').glob('*.csv')):
 p=int(f.stem[1]);rows=list(csv.reader(f.open()))
 for r in rows:
  if not r or r[0]!='TIMING':continue
  a=[(float(x[1])+4,float(x[2])) for x in rows if x and x[0]=='TRACE' and -4<=float(x[1])<0]
  final=statistics.mean([y for t,y in a if t>3.9]) if any(t>3.9 for t,y in a) else float('nan')
  peak=max([y for t,y in a if t<.1],default=float('nan'))
  tp=next((t for t,y in a if t<.1 and y==peak),0)
  def crossing(frac):return next((1000*(t-tp) for t,y in a if t>=tp and y<=peak-frac*(peak-final)),float('nan')) if peak>final*1.03 else float('nan')
  item=[p,*r[1:19],crossing(.63212056),crossing(.95),abs(float(r[11])-5.8),abs(float(r[11])-5.8)<=.05,f.name]
  key=(p,int(r[1]),int(float(r[4])))
  allruns.append(item)
  if key not in g or item[-3]<g[key][-3]:g[key]=item
header=['profile','ratio','attack_fraction','release_fraction','freq_Hz','high_target_dBu','low_target_dBu','input_rotation','output_rotation','measured_high_dBu','measured_low_dBu','actual_incremental_GR_dB','GR_off_high_reference_dBu','recovered_excursion_dB','release_63final_ms','release_63excursion_ms','release_95excursion_ms','runtime_failed_samples','reference_startup_failures','attack_63excursion_ms','attack_95excursion_ms','depth_error_dB','depth_within_0p05dB','source_run_filename']
for fname,runs in [('aes_matched_best.csv',[g[k] for k in sorted(g)]),('aes_refinement_all_trials.csv',allruns)]:
 with (P/'report'/fname).open('w') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(runs)
print('groups',len(g),'trials',len(allruns),'matched',sum(r[-2] for r in g.values()))
for k,r in sorted(g.items()):
 if k[2]==1000:print(k,'GR',r[11],'attack63',r[19],'release95',r[16])
