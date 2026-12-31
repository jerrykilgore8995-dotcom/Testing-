"""Repeatable load, ripple and BC361 current gain diagnostics; no production netlists changed."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json
s=Spice();p=Path('supply_pass5_qualification_scratch.cir')
base=Path('supply_loaded_pass5.cir').read_text()
def report(tag):
 s.cmd('op')
 dc={n:float(s.vec(f'v({n})')[0]) for n in (['vp','vn','vp24','vn24','pbase'] if tag=='prior_static' else ['vp','vn','vp24','vn24','pbase','sense723','out723'])}
 s.cmd('tran 5u .16 .08 5u')
 t=s.vec('time'); assert t[-1]>.1599
 v={n:s.vec(f'v({n})') for n in ['vp','vn','vp24','vn24']}
 q={n:dict(mean=float(np.trapezoid(x,t)/(t[-1]-t[0])),min=float(x.min()),max=float(x.max()),pkpk=float(np.ptp(x))) for n,x in v.items()}
 print(json.dumps(dict(test=tag,op=dc,rails=q,stop=float(t[-1]))),flush=True)
for kind in ['prior_static','new_static','new_step','new_sine']:
 deck=base
 if kind=='prior_static':deck=deck.replace('supply_160_pass5.inc','supply_160.inc').replace('v(err723)=10.5','v(err723)=.12')
 if kind=='new_step':deck=deck.replace('IPL VP 0 0.05005670243317664','IPL VP 0 DC .05005670243317664 PULSE(.05005670243317664 .06505670243317664 .1 1u 1u .02 .1)').replace('INL VN 0 -0.029162531005900997','INL VN 0 DC -.029162531005900997 PULSE(-.029162531005900997 -.039162531005900997 .1 1u 1u .02 .1)')
 if kind=='new_sine':deck=deck.replace('IPL VP 0 0.05005670243317664','IPL VP 0 DC .05005670243317664 SIN(.05005670243317664 .010 1000)').replace('INL VN 0 -0.029162531005900997','INL VN 0 DC -.029162531005900997 SIN(-.029162531005900997 .007 1000)')
 p.write_text(deck);s.source(p);report(kind)
for lib,model in [('BC361.lib','BC361'),('BC361_pass5.lib','BC361_P5')]:
 p.write_text(f'BC361 gain\n.include {lib}\nVE E 0 0\nVC C 0 -5\nVB B 0 -.7\nQ1 C B E {model}\n.end\n')
 s.source(p);s.cmd('dc vb -.45 -.9 -.0005')
 ic=s.vec('i(vc)');ib=s.vec('i(vb)')
 print(json.dumps(dict(test=lib,points=[dict(ic_A=float(ic[j]),hfe=float(abs(ic[j]/ib[j]))) for j in [np.argmin(abs(abs(ic)-target)) for target in [.001,.01,.025,.05,.1]]])),flush=True)
