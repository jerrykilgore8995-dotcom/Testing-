"""Independent full stereo AC reference with updated effective capacitor
specimens and stage feedback cap values; no added estimated trace/ground
parasitics in this ideal-rail reference. Supply v0.8 full vendor fixture directory."""
import csv,re,argparse,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--ref',type=Path,required=True);p.add_argument('--params',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--ngspice',required=True);a=p.parse_args()
ref=a.ref.resolve();d=a.out.resolve();d.mkdir(exist_ok=True,parents=True)
rows={(x['channel'],x['part']):{k:float(v) for k,v in x.items() if k not in ['channel','part']} for x in csv.DictReader(a.params.open())}
def sub(name,row):
 c=row['main_C_F'];r=row['ESR_ohm'];rl=row['loss_R_ohm'];t=row['loss_tau_s'];g=row['leak_S']
 # Small-signal incremental Ta capacitance around C18's approx -30mV bias.
 if row['TA']:
  v=-.03069;x=v*v;den=1+x/9
  c*=1+(2*.0012*v+3*.000175*x+.000175*x*x/9)/(den*den)
  xx=-v;g+=2e-7*xx*(xx+.5)/(xx+.25)**2
 z=f'.subckt {name} A B\nRES A S {r}\nRLOSS S X {rl}\nCLOSS S X {t/rl}\nCMAIN X B {c}\nRLEAK X B {1/g}\n'
 for i in range(1,4):
  cd=row[f'DA{i}_C'];t=row[f'DA{i}_tau'];z+=f'RDA{i} X D{i} {t/cd}\nCDA{i} D{i} B {cd}\n'
 return z+f'.ends {name}\n'
lib=''.join(sub(f'CAP_{ch}_{name}',row) for (ch,name),row in rows.items())
(d/'caps.cir').write_text(lib)
paths=(ref/'mismatched_paths.cir').read_text()
for ch,side in [('L','left'),('R','right')]:
 pat=rf'(?ms)(^\.subckt E26PATH_{side}\b.*?^\.ends E26PATH_{side})'
 m=re.search(pat,paths);s=m[1]
 for k1,k2,N1,N2,kind in [(3,4,'PRE','P4','input_pair'),(5,6,'REF','P6','input_pair'),(11,12,'PPOST','P12A','output_pair'),(13,14,'REFG','P14','output_pair')]:
  s=re.sub(rf'(?m)^(?:C{k1}|C{k2}|RLC{k1}|RLC{k2}) .*\n','',s)
  s=s.replace(f'R61 PRE REF 5k',f'XCAP{k1}_{k2} {N1} {N2} CAP_{ch}_{kind}\nR61 PRE REF 5k',1)
 for n in [9,18]:
  s=re.sub(rf'(?m)^C{n} (\S+) (\S+) \S+\s*$',rf'XCAP{n} \1 \2 CAP_{ch}_C{n}',s)
  s=re.sub(rf'(?m)^RLC{n} .*\n','',s)
 scales={7:.975,10:1.025,15:1.025,17:.975}
 for n,v in scales.items():
  if ch=='R':v=2-v
  s=re.sub(rf'(?m)^(C{n} \S+ \S+ )([0-9.]+)p\s*$',lambda m:m[1]+f'{float(m[2])*v}p',s)
 paths=paths[:m.start()]+s+paths[m.end():]
(d/'paths.cir').write_text(paths)
base=(ref/'noise_m0_1.cir').read_text().split('.control')[0]
base=base.replace(f'.include "{ref}/mismatched_paths.cir"',f'.include "{d}/caps.cir"\n.include "{d}/paths.cir"')
for ch,idx in [('L',1),('R',2)]:
 s=base
 for i in [1,2]:s=re.sub(rf'(V{i} U{i} 0 SIN\(0 1 1000\) AC )1',rf'\g<1>{int(i==idx)}',s)
 out=d/f'ac_{ch}.dat';f=d/f'ac_{ch}.cir'
 f.write_text(s+f'''.control
ac dec 100 10 22000
set wr_singlescale
set wr_vecnames
wrdata {out} v(post{idx})
quit
.endc
.end
''')
 r=subprocess.run([a.ngspice,'-b',str(f)],capture_output=True,text=True)
 (d/f'ac_{ch}.log').write_text(r.stdout+r.stderr)
 if not out.exists():raise RuntimeError(ch)
