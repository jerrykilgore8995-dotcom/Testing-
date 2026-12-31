#!/usr/bin/env python3
"""Recover missing individual measurement IDs, saving each result immediately."""
import argparse, itertools, json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reduced_reva'))
import shard_measure as m

class BoundedMeasure(m.Measure):
    def __init__(self,*args,deadline,**kwargs):
        super().__init__(*args,**kwargs);self.deadline=deadline
    def run(self,mode,a,r,level,test,active=1,f=2000,amp=0,sr=m.SR):
        # Preserve precisely the original fixture. Only bound wall time.
        import io
        import numpy as np
        remaining=self.deadline-time.monotonic()
        if remaining<1:raise TimeoutError('recovery job deadline reached')
        cmd=[self.bench,str(mode),str(self.ratio),str(a/100),str(r/100),str(level),str(sr),str(self.rotation),str(self.output_rotation),test,str(active),str(f),str(amp)]
        timeout=min(180.,remaining)
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
        if p.returncode:raise RuntimeError(f'{cmd[1:]}: {p.returncode} {p.stderr[-1000:]}')
        x=np.genfromtxt(io.StringIO(p.stdout),delimiter=',',names=True)
        if not len(x) or not all(np.isfinite(x[k]).all() for k in x.dtype.names):raise RuntimeError('incomplete/non-finite direct waveform')
        return x

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--shard',type=int,choices=range(20),required=True)
    p.add_argument('--phase',choices=['timing','audio','factory'],required=True)
    p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int,default=8)
    p.add_argument('--bench',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--budget-minutes',type=float,default=45)
    args=p.parse_args()
    ratio,levels,la,rot,train,hold=m.plan(args.shard)
    if args.start<0 or args.count<1 or args.count>20:raise ValueError('bounded recovery requires 1–20 IDs')
    args.output.mkdir(parents=True,exist_ok=True)
    start=time.monotonic();deadline=start+args.budget_minutes*60
    M=BoundedMeasure(args.bench,ratio,args.output,deadline=deadline)
    if args.phase=='factory':
        if args.shard!=12:raise ValueError('factory only on shard 12')
        M.factory_test();return
    if args.phase=='timing':
        cases=[(mode,l,a,r) for l,a,r in train+hold for mode in (1,2)]
        measure=lambda case:M.timing(*case)
        filename='timing_direct.jsonl'
    else:
        tone=[(mode,l,f,active,'tone') for l,f,mode,active in itertools.product(la,[20,30,50,100,200,1000,2000,5000,10000,15000,20000],[0,2],[0,1])]
        imd=[(mode,l,f,1,'imd') for l,f,mode in itertools.product(la,[60,19000],[0,2])]
        cases=tone+imd;measure=lambda case:M.audio(*case)
        filename='audio_direct.jsonl'
    file=args.output/filename
    done={r['case_id'] for r in (json.loads(s) for s in file.read_text().splitlines()) if 'error' not in r} if file.exists() else set()
    end=min(len(cases),args.start+args.count)
    for i in range(args.start,end):
        if i in done:continue
        if time.monotonic()>=deadline-1:break
        case=cases[i]
        try:row=measure(case)
        except Exception as e:
            row={'error':str(e)}
            if args.phase=='timing':
                row.update(dict(zip(['mode','level_tenth_dbu','attack_pct','release_pct'],case)))
            else:row.update(dict(zip(['mode','level_tenth_dbu','frequency_hz','active_gr','test'],case)))
        row.update({'case_id':i,'shard':args.shard,'ratio':ratio or 'ALL','phase':args.phase})
        m.write(file,row);print(json.dumps(row),flush=True)
    rows=[json.loads(s) for s in file.read_text().splitlines()] if file.exists() else []
    good={r['case_id'] for r in rows if 'error' not in r}
    summary={'shard':args.shard,'phase':args.phase,'requested_case_ids':list(range(args.start,end)),
             'completed_case_ids':sorted(good),'missing_case_ids':sorted(set(range(args.start,end))-good),
             'elapsed_seconds':time.monotonic()-start,'total_phase_cases':len(cases)}
    (args.output/'recovery_coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
