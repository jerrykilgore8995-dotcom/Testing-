"""Generate the existing primary architecture's auxiliary device tables for
0% and fixed 1% 202C specimens. The original 1–3% tables remain unchanged.
Requires ngspice 44.2 and the original vendor-equivalent local model deck.
No manufacturer model source is redistributed.
"""
from pathlib import Path
import argparse, re, subprocess, tempfile, shutil
p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--vendor-models',type=Path,required=True)
p.add_argument('--ngspice',default='ngspice')
p.add_argument('--check-original',action='store_true')
a=p.parse_args(); root=Path(__file__).resolve().parents[1]; out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
for variant,net,tag in [(0,'matched','Matched'),(2,'mismatch_1pct','OnePct')]+([(3,'mismatch_1to3pct','Original')] if a.check_original else []):
 dest=out/tag;dest.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);(t/'tests').mkdir();(t/'src').mkdir();(t/'netlists').mkdir()
  shutil.copytree(root/'netlists'/'reference',t/'netlists'/'reference')
  if variant==0:
   (t/'netlists'/net).mkdir()
   for unit in ['audio_left','audio_right','sidechain_left','sidechain_right']:
    shutil.copy(root/'netlists'/'dbx202c.cir',t/'netlists'/net/(unit+'.cir'))
  else:shutil.copytree(root/'netlists'/net,t/'netlists'/net)
  for script in ['generate_primary_loading_noise.py','generate_primary_current.py']:
   text=(root/'tests'/script).read_text().replace('netlists/mismatch_1to3pct/',f'netlists/{net}/')
   (t/'tests'/script).write_text(text)
   subprocess.run(['python3',str(t/'tests'/script),'--out',str(dest),'--vendor-models',str(a.vendor_models.resolve()),'--ngspice',a.ngspice],check=True)
  for name in ['noise_rails','control','current']:
   text=(t/'src'/f'vca_primary_{name}.hpp').read_text()
   for n in ['primaryNoise','primaryRails','primaryControl','primaryCurrent']:
    text=text.replace(n,n+tag)
   (dest/f'vca_primary_{name}_{tag}.hpp').write_text(text)
   if variant!=3:shutil.copy(dest/f'vca_primary_{name}_{tag}.hpp',root/'src'/f'vca_primary_{name}_{tag}.hpp')
