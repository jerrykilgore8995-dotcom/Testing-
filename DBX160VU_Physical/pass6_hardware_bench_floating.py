"""Independent physical input and output section test fixtures.
Output includes fitted full 723 regulator; rest of board supply current is constant."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('pass6_hw_scratch.cir')
base=Path('full_160_die_pass5_candidate.cir').read_text()
parts=base[base.index('RSP INP0'):base.index('XC11 A3')]
p.write_text('160 original input stage\n.include tl082.lib\nVP VP 0 15\nVN VN 0 -15\nVTEST INP0 INM0 AC 1\nRBIASP INP0 0 1G\nRBIASM INM0 0 1G\n'+parts.replace('RSP INP0 P34 100','RSP INP0 P34 .001').replace('RSM INM0 P35 100','RSM INM0 P35 .001')+'.end\n')
s.source(p);s.cmd('ac dec 100 10 100k');f=s.vec('frequency').real;z=1/(-s.vec('i(vtest)'));h=s.vec('v(a3)')
print(json.dumps(dict(test='input',points=[dict(hz=float(f[j]),Z_real=float(z[j].real),Z_abs=float(abs(z[j])),equiv_parallel_C_F=float((1/z[j]).imag/(2*np.pi*f[j])),gain_dB=float(20*np.log10(abs(h[j]))),phase_deg=float(np.angle(h[j],deg=True))) for j in [np.argmin(abs(f-hz)) for hz in [20,50,100,1000,1592,10000,20000]]])),flush=True)
base=Path('output_supply_pass6.cir').read_text()
for mode in ['gain','z_hot','z_diff']:
 deck=base.replace('VDRIVER DRIVER_IN 0 DC 0 SIN(0 .8 1000)','VDRIVER DRIVER_IN 0 DC 0 AC '+('1' if mode=='gain' else '0'))
 if mode!='gain':
  deck=deck.replace('LOAD=600','LOAD=1e12').replace('.end\n',('ITEST 0 OUTPLUS AC 1\n' if mode=='z_hot' else 'ITEST OUTMINUS OUTPLUS AC 1\n')+'.end\n')
 p.write_text(deck);s.source(p);s.cmd('op');s.cmd('ac dec 100 10 100k');f=s.vec('frequency').real;hot=s.vec('v(outplus)');diff=hot-s.vec('v(outminus)')
 q=hot if mode=='z_hot' else diff
 print(json.dumps(dict(test=mode,points=[dict(hz=float(f[j]),mag=float(abs(q[j])),db=float(20*np.log10(abs(q[j]))),phase_deg=float(np.angle(q[j],deg=True))) for j in [np.argmin(abs(f-hz)) for hz in [20,50,100,1000,1592,10000,20000]]])),flush=True)
