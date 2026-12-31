"""Actual board/supply partition: solve steady-state rail currents, drive regulator,
then replay rail waveforms into nonlinear board. Not a monolithic coupled solve."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np, json, os,sys
os.chdir(Path(__file__).parent)
s=Spice()
base=Path('full_160_die_fit_seeded.cir').read_text()
amp=.775*10**(4/20)*np.sqrt(2)/2
base=base.replace('SIN(0 -.614 1000)',f'SIN(0 {-amp} 1000)').replace('SIN(0 .614 1000)',f'SIN(0 {amp} 1000)')
s.source('full_160_die_fit_seeded.cir');s.cmd('op')
sources=['vregp','vregn','vp24','vn24']; nodes=['vp','vn','vp24','vn24']
currents=[-float(s.vec('i('+x+')')[0]) for x in sources]
print('Measured quiescent load currents',currents,flush=True)
if len(sys.argv)==5:
 currents=list(map(float,sys.argv[1:]))
 print('Using previous settled audio-load means',currents,flush=True)
d=Path('supply_test.cir').read_text().replace('RPL VP 0 750',f'IPL VP 0 {currents[0]}').replace('RNL VN 0 750',f'INL VN 0 {currents[1]}').replace('RRAW VP24 VN24 2400',f'IP24 VP24 0 {currents[2]}\nIN24 VN24 0 {currents[3]}')
Path('supply_loaded_pass3.cir').write_text(d)
s.source('supply_loaded_pass3.cir');s.cmd('op')
dc=[float(s.vec('v('+x+')')[0]) for x in nodes]
s.cmd('tran 50u .2 .1 50u')
t=s.vec('time');assert t[-1]>.199
v=[s.vec('v('+x+')') for x in nodes]
print('DC',dc,'mean',[float(x.mean()) for x in v],'pkpk',[float(np.ptp(x)) for x in v],flush=True)
# use last 3 mains cycles (6 rectified cycles) for replay 
u=np.linspace(0,.05,1001)
rail=np.array([np.interp(.15+u,t,x) for x in v])
inc='\n'.join(f'{n} {node} 0 DC {vv[0]:.12g} PWL('+ ' '.join(f'{a:.9g} {b:.12g}' for a,b in zip(u,vv))+')' for n,node,vv in zip(sources,nodes,rail))
deck=base.replace('.include board_rails_fixture.inc',inc).replace('THPOS=.5 RATIOPOS=.75','THPOS=.999 RATIOPOS=.001')
p=Path('full_160_rail_replay_pass3.cir');p.write_text(deck)
s.source(p);s.cmd('op')
print('Board replay OP',[(x,float(s.vec('v('+x+')')[0])) for x in nodes+['vpv','oa6vp','oa6vn','iv','ctrl']],flush=True)
assert 7.4<float(s.vec('v(vpv)')[0])<7.6 and float(s.vec('v(oa6vp)')[0])>10 and float(s.vec('v(oa6vn)')[0])<-10, 'INVALID REPLAY DC OPERATING POINT; measurements rejected'
s.cmd('tran 10u .05 .035 10u')
try:
 t=s.vec('time'); assert t[-1]>.0499
except:
 print('replay failed',s.log[-25:],flush=True);raise
y=s.vec('v(outplus)')-s.vec('v(outminus)')
sel=t>.04; tt=t[sel]; x=2*np.pi*1000*tt; w=np.sqrt(np.gradient(tt))
a=np.column_stack([np.ones(len(tt))]+[z for h in range(1,21) for z in [np.cos(h*x),np.sin(h*x)]])
b=np.linalg.lstsq(a*w[:,None],y[sel]*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2])
print('Steady replay load mean',[-float(np.mean(s.vec('i('+x+')')[sel])) for x in sources],flush=True)
print(json.dumps(dict(stop=float(t[-1]),THD_pct=float(100*np.linalg.norm(h[1:])/h[0]),K2_K20_pct=(100*h[1:]/h[0]).tolist(),output_dBu=float(20*np.log10(h[0]/np.sqrt(2)/.775)))),flush=True)
