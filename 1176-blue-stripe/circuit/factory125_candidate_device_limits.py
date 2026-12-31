"""Verify device candidates at manufacturer datasheet test points (not a timing fit)."""
import os,json
from pathlib import Path
import numpy as np
from build_closed_loop import SP,P
from ngspice_runner import Spice
os.chdir(SP);s=Spice()
p=SP/'factory125_candidate_device_limits.cir'
cases={'baseline':(.0005138674991,.0151807278311),'diagnostic_beta_high':(.00125,.0151807278311),'datasheet_bounded_selected':(.001071428571,.008)}
rows=[]
for nm,(beta,lam) in cases.items():
 card=f'.model M NJF(LEVEL=1 CGS=3.58p CGD=3.58p PB=3.99 IS=95.6f N=1 FC=.5 VTO=-2.0 BETA={beta} LAMBDA={lam} B=1 RD=1 RS=1)'
 n=['Device limit fixture',card]
 for k,(d,g) in enumerate([(15,0),(15,.0005),(15,-.0005),(15.005,0),(14.995,0)]):
  n+=[f'VD{k} D{k} 0 {d}',f'VG{k} G{k} 0 {g}',f'J{k} D{k} G{k} 0 M']
 n+=['.options reltol=1e-7 abstol=1e-14','.temp 25','.end']
 p.write_text('\n'.join(n)+'\n');s.source(p);s.cmd('op')
 vals=[-s.vec('i(vd'+str(k)+')')[0] for k in range(5)]
 row=dict(case=nm,beta=beta,lambda_=lam,idss_ma=vals[0]*1000,yfs_ms=(vals[1]-vals[2])/.001*1000,yos_us=(vals[3]-vals[4])/.01*1e6)
 row['within_2n5457_datasheet']=bool(1<=row['idss_ma']<=5 and 1<=row['yfs_ms']<=5 and row['yos_us']<=50)
 rows.append(row)
p.unlink(missing_ok=True)
(P/'results'/'factory125_candidate_device_limits.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
