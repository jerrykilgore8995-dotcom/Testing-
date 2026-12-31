import argparse,json
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 cols=["ratio","level_tenth_dbu","attack_pct","release_pct","actual_high_input_dbu","actual_low_input_dbu","cv_high_v","qbias_high_v","cv_pre_v","qbias_pre_v","cv_final_v","qbias_final_v","cv_release63_ms","gate_release63_ms","attack_gate63_us","attack_cv63_us","attack63_from_uncompressed_us","attack_envelope63_us","high_gr_db","low_gr_db","timing_status","group"]
 for i in range(20):
  d=a.reference/f'split-targets-shard-{i}'
  rows=[]
  for path in [d/'timing_reference_c1_open.jsonl',d/'timing_new_direct.jsonl']:
   rows.extend(json.loads(x) for x in path.read_text().splitlines())
  rows=[x for x in rows if x.get('mode')==1 and 'error' not in x]
  (a.output/f'shard-{i}.json').write_text(json.dumps({'cols':cols,'rows':[[r.get(k) for k in cols] for r in rows]}))
  print(i,len(rows),flush=True)
if __name__=='__main__':main()
