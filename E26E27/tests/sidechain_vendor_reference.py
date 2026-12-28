"""Isolated exact 82E26 T6/T7 detector and 82E27 control amp fixture.
Independent manufacturer model files supplied via --models; not redistributed.
DC and transient tests actuate the original resistor/diode network. The LINK
terminal sinks negative control current; runtime uses opposite sign convention.
"""
import argparse,subprocess,re
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--models',type=Path,required=True);p.add_argument('--ngspice',required=True);a=p.parse_args()
d=a.out.resolve();d.mkdir(exist_ok=True,parents=True)
model=a.models.resolve()
def run(name,body,commands):
 f=d/(name+'.cir');dat=d/(name+'.dat')
 f.write_text(f'{name}\n'+body+'\n.options reltol=1e-6 abstol=1e-12 vntol=1e-7 method=gear\n.control\n'+commands.replace('@DATA@',str(dat))+'\nquit\n.endc\n.end\n')
 r=subprocess.run([a.ngspice,'-b',str(f)],capture_output=True,text=True)
 (d/(name+'.log')).write_text(r.stdout+r.stderr)
 if not dat.exists():
  print("nonconverged",name);return None
 return np.loadtxt(dat,skiprows=1)
def common():
 return f'''.include "{model}/TL081.301"
.include "{model}/LF351.lib"
.include "{model}/LM324.lib"
V18 P18 0 17.88
VN18 N18 0 -17.88
V12 P12 0 12
VN12 N12 0 -12
.model DSW D(is=2.52n n=1.752 rs=.568 cjo=4p tt=4n)
.model DZ12 D(is=1n n=1.5 bv=12 ibv=1m rs=5 cjo=100p)
.model DZ1V5 D(is=1n n=1.5 bv=1m ibv=1.0m)
'''.replace('bv=1m ibv=1.0m','bv=1.5 ibv=1m')
base=(Path(__file__).resolve().parents[1]/'netlists/reference/e26.cir').read_text()
rect=base.split('* T6 precision rectifier and T7 summing amp; diode orientations verified.')[1].split('.ends E26PATH')[0]
rect=rect.replace('GND','0').replace('D4 BIAS7 T7O DSW','VD4 BIAS7 D4A 0\nD4 D4A T7O DSW').replace('D6 LINK T7O DSW','VD6 LINK D6A 0\nD6 D6A T7O DSW')
# Control stages only, preserving reference stage connectivity.
e27=(Path(__file__).resolve().parents[1]/'netlists/reference/e27.cir').read_text()
ctrl=e27.split('XT1 TIME')[1].split('.ends E27MASTER')[0];ctrl='XT1 TIME'+ctrl
ctrl=ctrl.replace('GND','0').replace('LM324_PROXY','LM324').replace('C12 MAIN 0 100n','C12 MAIN 0 95n').replace('C11 SIDE 0 100n','C11 SIDE 0 105n')
# Model all four control-current inputs as the accepted 1709ohm series
# resistance to local reference. The 2 visible ports and 2 quiet rear
# ports total 427.25 ohms; use the accepted nominal port impedance.
ctrl+='\nRFRONTM MAIN 0 854.5\nRFRONTS SIDE 0 854.5\n'
for ratio in range(4):
 b=common()+f'\n.param RATIO={ratio}\n'+rect
 # At idle, D6 sees a floating output held behind the attack resistor and
 # current sense. Use -17V for reverse biased D6 to measure driver open.
 run(f'rect_dc_{ratio}',b+'\nVIN RECTIN 0 0\nVLINK LINK 0 -17', '''dc VIN -2.5 2.5 .0025
set wr_singlescale
set wr_vecnames
wrdata @DATA@ v(t6o) v(tn6) v(half) v(t7o) v(tn7) v(bias7) i(vd4) i(vin) i(vd6) i(v18) i(vn18)
''')
 # Actual time-node load boundary: fixed time potential in series with
 # actual attack resistor. Allows a real load line, not clamped output.
 for ohms in [820,82000,270000]:
  for cv in [0.,.5,1.5]:
   run(f'loaded_{ratio}_{ohms}_{cv}',b+f'\nVIN RECTIN 0 0\nRATT LINK TIME {ohms}\nVTIME TIME 0 {-cv}', '''dc VIN -1.5 1.5 .005
set wr_singlescale
set wr_vecnames
wrdata @DATA@ v(link) i(vd6) v(t7o) v(bias7) i(vd4) i(vin) v(t6o)
''')
 # Separate transient: actual RA 82k and fixed -0.535V time-node bias.
 for freq in [100,1000,5000,10000,20000]:
  run(f'tran_{ratio}_{freq}',b+f'\nVIN RECTIN 0 SIN(0 .25 {freq})\nRATT LINK TIME 82000\nVTIME TIME 0 -.535',f'''tran {1/freq/300:.12g} {8/freq:.12g} {4/freq:.12g} {1/freq/300:.12g}
set wr_singlescale
set wr_vecnames
wrdata @DATA@ v(rectin) v(t6o) v(half) v(t7o) v(bias7) i(vd6) i(vd4) v(link) i(vin)
''')
for th in [-15.,0.,15.]:
 for mk in [0.,7.5,15.]:
  run(f'control_dc_{th}_{mk}',common()+f'\n.param TH={th} MAKE={mk}\nVTIME TIME 0 0\n'+ctrl,'''dc VTIME -4 0 .02
set wr_singlescale
set wr_vecnames
wrdata @DATA@ v(buf) v(mao) v(main) v(sco) v(side) v(thw) v(mk) v(meter) i(vtime) i(v18) i(vn18)
''')
# Apply small-signal perturbation at timing node with actual control load.
run('control_ac',common()+'\n.param TH=0 MAKE=0\nVTIME TIME 0 DC -.535 AC 1\n'+ctrl,'''ac dec 50 10 1000000
set wr_singlescale
set wr_vecnames
wrdata @DATA@ v(buf) v(mao) v(main) v(sco) v(side) i(vtime)
''')
# Transient step for control path, including static DC offset.
run('control_step',common()+'\n.param TH=0 MAKE=0\nVTIME TIME 0 PWL(0 -.1 100u -.1 100.01u -1.5 400u -1.5 400.01u -.1 700u -.1)\n'+ctrl,'''tran .05u 700u 0 .05u
set wr_singlescale
set wr_vecnames
wrdata @DATA@ v(time) v(buf) v(mao) v(main) v(sco) v(side) i(vtime) i(v18) i(vn18)
''')
ratio=2
b=common()+f'\n.param RATIO={ratio}\n'+rect
for freq in [1000,5000,10000,20000]:
 for amplitude in [.075,.15,.35,.5,1.]:
  run(f'extra_2_{freq}_{amplitude}',b+f'\nVIN RECTIN 0 SIN(0 {amplitude} {freq})\nRATT LINK TIME 82000\nVTIME TIME 0 -.535',f'''tran {1/freq/300:.12g} {8/freq:.12g} {4/freq:.12g} {1/freq/300:.12g}
set wr_singlescale
set wr_vecnames
wrdata @DATA@ v(rectin) v(t6o) v(half) v(t7o) v(bias7) i(vd6) i(vd4) v(link) i(vin)
''')
