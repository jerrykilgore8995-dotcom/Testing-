"""Build full stereo reference decks for noise/IMD/headroom using frozen primary specimens.
Supply the vendor equivalent model file and a directory with the four named opamp files.
Run each emitted .cir with ngspice -b; output files are in --out.
"""
from pathlib import Path
import argparse,re
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--vendor-models',required=True,type=Path);p.add_argument('--opamps',required=True,type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[1];d=a.out.resolve();d.mkdir(parents=True,exist_ok=True)
e26=(root/'netlists/reference/e26.cir').read_text()
path=re.search(r'\.subckt E26PATH\b.*?\.ends E26PATH',e26,re.S|re.I).group(0)
out=[]
for side in ['left','right']:
 for kind in ['audio','sidechain']:
  unit=f'{kind}_{side}'
  out.append(re.sub(r'(?i)\bDBX202C\b',f'DBX202C_{unit}',(root/f'netlists/mismatch_1to3pct/{unit}.cir').read_text()))
 s=path.replace('E26PATH',f'E26PATH_{side}')
 s=re.sub(r'(?m)^(XA1 .*?)DBX202C\b',rf'\g<1>DBX202C_audio_{side}',s)
 s=re.sub(r'(?m)^(XA2 .*?)DBX202C\b',rf'\g<1>DBX202C_sidechain_{side}',s)
 out.append(s)
(d/'mismatched_paths.cir').write_text('\n'.join(out)+'\n')
inc='\n'.join(f'.include "{v}"' for v in [root/'netlists/dbx202c.cir',a.vendor_models.resolve(),root/'netlists/reference/e26.cir',root/'netlists/reference/e27.cir',d/'mismatched_paths.cir',*(a.opamps.resolve()/x for x in ['NE5534.301','TL081.301','LM324_national.lib','LF351_national.lib'])])
base=f'''Full stereo independent SPICE reference
{inc}
.subckt LM324_PROXY P N VP VN OUT
XU P N VP VN OUT LM324
.ends
V18 P18 0 18
VN18 N18 0 -18
V15 P15 0 15
VN15 N15 0 -15
V12 P12 0 12
VN12 N12 0 -12
RS1 U1 PRE1 47
RS2 U2 PRE2 47
X1 PRE1 0 POST1 P18 N18 P15 N15 P12 N12 MAIN SIDE LINK 0 E26PATH_left RATIO=1
X2 PRE2 0 POST2 P18 N18 P15 N15 P12 N12 MAIN SIDE LINK 0 E26PATH_right RATIO=1
RL1 POST1 0 10000
RL2 POST2 0 10000
.options gmin=1e-11 reltol=0.001 method=gear
'''
for ch in [1,2]:
 for m in [0,5,10,15]:
  s=base+f'''V1 U1 0 SIN(0 1 1000) AC 1
V2 U2 0 SIN(0 1 1000) AC 1
X3 LINK MAIN SIDE P18 N18 P12 N12 0 E27MASTER ATK=27000 REL=4 TH=0 MAKE={m}
.control
op
noise v(post{ch}) V{ch} dec 50 20 20000 1
print onoise_total inoise_total
set filetype=ascii
write {d}/noise_m{m}_{ch}_integrated.raw all
setplot noise1
write {d}/noise_m{m}_{ch}_spectral.raw all
quit
.endc
.end
'''
  (d/f'noise_m{m}_{ch}.cir').write_text(s)
for mode,levels in [('imd',[-14,0,4]),('over',[0,2,4,6])]:
 for level in levels:
  v=8.7067*10**(level/20)
  shape='(.8*sin(2*pi*60*time)+.2*sin(2*pi*7000*time))' if mode=='imd' else 'sin(2*pi*1000*time)'
  stop,start=(.20,.15) if mode=='imd' else (.10,.08)
  s=base+f'''B1 U1 0 V={v:.12g}*{shape}
B2 U2 0 V={v:.12g}*{shape}
VMAIN MAIN 0 -1.44711m
VSIDE SIDE 0 2.469586m
RLINK LINK 0 1meg
.control
op
tran 1u {stop} {start}
set wr_singlescale
set wr_vecnames
wrdata {d}/{mode}{level}.dat v(u1) v(post1) v(post2)
quit
.endc
.end
'''
  (d/f'{mode}{level}.cir').write_text(s)
