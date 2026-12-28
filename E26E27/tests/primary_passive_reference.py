"""Generate independent SPICE capacitor fixtures, plus full stereo linear AC
and fixed-control high-headroom audio-only reference from the same documented
component family estimates. Requires primary_reference.py result directory.
The high-overload bench isolates the detector's failed SPICE J175 branch and
terminates T2 with its normal 94k detector input load. This is a conditional
audio-path check, not full compressor overload convergence."""
from pathlib import Path
import argparse,csv,re
p=argparse.ArgumentParser();p.add_argument('--ref',type=Path,required=True);p.add_argument('--params',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
ref=a.ref.resolve();d=a.out.resolve();d.mkdir(exist_ok=True,parents=True)
rows={x['part']:{k:float(v) for k,v in x.items() if k!='part'} for x in csv.DictReader(a.params.open())}
def sub(name,row,scale):
  c=row['C_F']*scale;r=row['ESR_ohm']/scale;rl=row['loss_R_ohm']/scale;t=row['loss_tau_s'];g=row['leak_S']*scale
  s=f'.subckt {name} A B\nRES A S {r}\nRLOSS S X {rl}\nCLOSS S X {t/rl}\nCMAIN X B {c}\nRLEAK X B {1/g}\n'
  for i in range(1,4):
   cd=row[f'DA{i}_C']*scale;t=row[f'DA{i}_tau'];s+=f'RDA{i} X D{i} {t/cd}\nCDA{i} D{i} B {cd}\n'
  return s+f'.ends {name}\n'
lib=sub('PAIR_PART',rows['C3_C4_pair'],2)+sub('CAP9',rows['C9'],1)+sub('CAP18',rows['C18'],1)
(d/'caps.cir').write_text(lib)
# explicit one-port AC impedance check with 1A AC source.
for name,row in rows.items():
 z=sub('DUT',row,1)
 (d/f'cap_{name}.cir').write_text(f'''Passive impedance: {name}
{z}
IIN 0 A DC 0 AC 1
XD A 0 DUT
.control
ac dec 100 10 30000
set wr_singlescale
set wr_vecnames
wrdata {d}/cap_{name}.dat v(a)
quit
.endc
.end
''')
paths=(ref/'mismatched_paths.cir').read_text()
for number in [3,4,5,6,9,11,12,13,14,18]:
 # Only replace coupling elements in the E26PATH subcircuit, not internal VCA C1.
 kind='CAP9' if number==9 else 'CAP18' if number==18 else 'PAIR_PART'
 paths=re.sub(rf'(?m)^C{number} (\S+) (\S+) (?:10u|2\.2u|6\.8u)\s*$',rf'XCAP{number} \1 \2 {kind}',paths)
 paths=re.sub(rf'(?m)^RLC{number} .*\n','',paths)
(d/'passive_paths.cir').write_text(paths)
base=(ref/'noise_m0_1.cir').read_text().split('.control')[0]
base=base.replace(f'.include "{ref}/mismatched_paths.cir"',f'.include "{d}/caps.cir"\n.include "{d}/passive_paths.cir"')
base=base.replace('V2 U2 0 SIN(0 1 1000) AC 1','V2 U2 0 SIN(0 1 1000) AC 0')
(d/'ac_left.cir').write_text(base+f'''.control
ac dec 100 10 22000
set wr_singlescale
set wr_vecnames
wrdata {d}/ac_left.dat v(post1)
quit
.endc
.end
''')
# For overload, separate audio path so the original J175 numerical failure
# cannot contaminate the independent NE5534 clipping comparison.
high=re.sub(r'(?ms)^\* A2 detector J175 off state\..*?(?=^\.ends E26PATH_)','RDET_EQ T2O GND 94k\n',paths)
(d/'audio_only_paths.cir').write_text(high)
for lev in [6,8]:
 s=(ref/'over6.cir').read_text().replace(f'.include "{ref}/mismatched_paths.cir"',f'.include "{d}/caps.cir"\n.include "{d}/audio_only_paths.cir"')
 s=re.sub(r'V=([0-9.]+)\*sin',f'V={8.7067*10**(lev/20):.12g}*sin',s).replace(f'{ref}/over6.dat',f'{d}/over{lev}.dat')
 (d/f'over{lev}.cir').write_text(s)

for name,row in rows.items():
 z=sub('DUT',row,1)
 (d/f'soak_{name}.cir').write_text(f"""Passive soakage fixture: {name}
{z}
VSTIM S 0 PWL(0 10 1 10 1.001 0 62 0)
VSW CTL 0 PWL(0 1 61 1 61.001 0)
S1 S A CTL 0 SW
.model SW SW(Ron=1 Roff=1e13 Vt=.5 Vh=.05)
XD A 0 DUT
.control
tran .5 1061 0 .5
set wr_singlescale
set wr_vecnames
wrdata {d}/soak_{name}.dat v(a)
quit
.endc
.end
""")
