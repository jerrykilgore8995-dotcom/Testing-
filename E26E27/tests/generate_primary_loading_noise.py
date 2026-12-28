from pathlib import Path
import re,subprocess,os,concurrent.futures
import numpy as np
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--vendor-models',type=Path,required=True)
parser.add_argument('--ngspice',default='ngspice')
args=parser.parse_args()
d=args.out.resolve();d.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1];exe=args.ngspice;env=os.environ.copy()
src=(root/'netlists/reference/e26.cir').read_text()
units=['audio_left','audio_right','sidechain_left','sidechain_right']
ecs=np.arange(-.75,3.001,.25)
def run(tag,body):
 f=d/(tag+'.cir'); f.write_text(body)
 p=subprocess.run([exe,'-b',str(f)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (d/(tag+'.log')).write_text(p.stdout)
 return p.stdout
def base(u,p=15,n=-15):
 side=u.startswith('sidechain')
 trim=re.search(r'^XA'+('2' if side else '1')+r'.*?DBX202C (.*)$',src,re.M).group(1)
 return f'''202C extracted device noise and rail sensitivity
.include "{root}/netlists/mismatch_1to3pct/{u}.cir"
.include "{args.vendor_models.resolve()}"
VP P 0 {p}
VN N 0 {n}
VE EC 0 ECVAL
IIN 0 IN DC 0 AC 1
VO OUT 0 {0 if side else -.00022736}
'''+('XA IN OUT EC 0 P N 0 DBX202C' if side else 'RSYM SYM 0 1.5meg\nXA IN OUT EC SYM P N 0 DBX202C')+' '+trim+'\n'
def unit(u):
 val=[]
 for j,ec in enumerate(ecs):
  tag=f'noise_{u}_{j}'
  log=run(tag,base(u).replace('ECVAL',str(ec))+'''HOUT NOUT 0 VO 15000
.control
noise v(nout) IIN dec 30 20 20000
print onoise_total
quit
.endc
.end
''')
  m=re.search(r'onoise_total\s*=\s*(\S+)',log)
  if not m: raise Exception(tag+log[-300:])
  val.append(float(m[1])/15000/np.sqrt(19980))
 out=[]
 for k,(p,n) in enumerate([(15.1,-15),(14.9,-15),(15,-14.9),(15,-15.1)]):
  tag=f'rail_{u}_{k}'; file=d/(tag+'.dat')
  run(tag,base(u,p,n).replace('ECVAL','0')+f'''.control
set wr_vecnames
set wr_singlescale
dc IIN -.0012 .0012 .00015 VE -.75 3 .25
wrdata {file} v(in) i(vo)
quit
.endc
.end
''')
  out.append(np.loadtxt(file,skiprows=1).reshape(16,17,3)[:,:,1:3])
 rail=np.concatenate([(out[0]-out[1])/.2,(out[2]-out[3])/.2],axis=-1)
 tag=f'ctrl_{u}';file=d/(tag+'.dat')
 run(tag,base(u).replace('ECVAL','0')+f""".control
set wr_vecnames
set wr_singlescale
dc IIN -.0012 .0012 .00001875 VE -.75 3 .05
wrdata {file} v(in) i(vo) i(ve)
quit
.endc
.end
""")
 ctrl=np.loadtxt(file,skiprows=1).reshape(76,129,4)[::5,::2,3]
 ctrl=ctrl-ctrl[:,32:33]
 np.savez(d/(u+'.npz'),noise=val,rail=rail,control=ctrl)
 print(u, val[3], 'rail ranges', rail.min((0,1)),rail.max((0,1)),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 list(pool.map(unit,units))

data=[np.load(d/(u+'.npz')) for u in units]
with (root/'src/vca_primary_noise_rails.hpp').open('w') as w:
 w.write('#pragma once\n// ngspice device noise (20 Hz-20 kHz equivalent current density), and central +/-0.1-V rail derivatives.\n// Unit order: audio L/R, detector L/R. EC -0.75:0.25:3 V; input -1.2:0.15:1.2 mA.\nnamespace e26e27 {\ninline constexpr double primaryNoise[4][16]={\n')
 for z in data:w.write('{'+','.join(f'{a:.9g}' for a in z['noise'])+'},\n')
 w.write('};\ninline constexpr float primaryRails[4][16][17][4]={\n')
 for z in data:
  w.write('{\n')
  for row in z['rail']:
   w.write('{'+','.join('{'+','.join(f'{a:.9e}f' for a in cell)+'}' for cell in row)+'},\n')
  w.write('},\n')
 w.write('};\n}\n')
with (root/'src/vca_primary_control.hpp').open('w') as w:
 w.write('#pragma once\n// Incremental control-pin loading at each Iin relative to zero signal, extracted from SPICE.\n// 16 x 65 (EC -0.75..3 V, input -1.2..1.2 mA). Values in amperes.\nnamespace e26e27 {\ninline constexpr float primaryControl[4][16][65]={\n')
 for z in data:
  w.write('{\n')
  for r in z['control']:w.write('{'+','.join(f'{a:.8e}f' for a in r)+'},\n')
  w.write('},\n')
 w.write('};\n}\n')
