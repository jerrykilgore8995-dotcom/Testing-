"""Use physically valid pass-2 board bias as continuation seed for changed devices.
No permanent voltage forcing; reject rail failure and output saturation."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,re,sys,json
s=Spice();base=Path('full_160_die_fit_seeded.cir').read_text().replace('THPOS=.5 RATIOPOS=.75','THPOS=.999 RATIOPOS=.001')
amp=.775*10**(4/20)*np.sqrt(2)/2
base=base.replace('SIN(0 -.614 1000)',f'SIN(0 {-amp} 1000)').replace('SIN(0 .614 1000)',f'SIN(0 {amp} 1000)')
p=Path('full160_pass4_seed_source.cir');p.write_text(base);s.source(p);s.cmd('op')
for v in ['vpv','oa6vp','oa6vn']:print('seed',v,s.vec('v('+v+')')[0],flush=True)
assert 7.4<s.vec('v(vpv)')[0]<7.6 and s.vec('v(oa6vp)')[0]>10 and s.vec('v(oa6vn)')[0]<-10
s.cmd('set filetype=ascii');s.cmd('write pass4_old_bias.raw all')
header,vals=Path('pass4_old_bias.raw').read_text().split('Values:')
names=re.findall(r'(?m)^\s*\d+\s+(\S+)\s+\w+\s*$',header)
zz=[float(x) for x in vals.split()[1:]];d=dict(zip(names,zz));nodes={k:v for k,v in d.items() if k.startswith('v(') and '#' not in k}
print('node count',len(nodes),flush=True)
# No .ic on voltage source nodes; current driven physical network will settle.
seed=' '.join(f'{k}={v:.12g}' for k,v in nodes.items())
deck=base.replace('dbx208_die_candidate.cir','dbx208_die_pass4.cir')
deck=re.sub(r'(?m)^\.nodeset.*\n','',deck)
if len(sys.argv)>1 and sys.argv[1]=='uic':
 deck=deck.replace('.end\n','.ic '+seed+'\n.end\n')
else:
 deck=deck.replace('.end\n','.nodeset '+seed+'\n.end\n')
p=Path('full_160_pass4_continuity_scratch.cir');p.write_text(deck)
s.source(p)
if len(sys.argv)<2 or sys.argv[1]!='uic':
 s.cmd('op')
 for v in ['vpv','oa6vp','oa6vn','iv','rmsout']:print('new OP',v,s.vec('v('+v+')')[0],flush=True)
 assert 7.4<s.vec('v(vpv)')[0]<7.6 and s.vec('v(oa6vp)')[0]>10 and s.vec('v(oa6vn)')[0]<-10
s.cmd('tran 10u .08 .04 10u'+(' uic' if len(sys.argv)>1 and sys.argv[1]=='uic' else ''))
t=s.vec('time');assert t[-1]>.0799
sel=t>.06
for n,lo,hi in [('vpv',7.4,7.6),('oa6vp',10,20),('oa6vn',-20,-10)]:
 v=s.vec('v('+n+')')[sel];print(n,float(v.min()),float(v.max()),flush=True);assert min(v)>lo and max(v)<hi
y=(s.vec('v(outplus)')-s.vec('v(outminus)'))[sel];tt=t[sel];x=2*np.pi*1000*tt;w=np.sqrt(np.gradient(tt));A=np.column_stack([np.ones(len(x))]+[v for k in range(1,21) for v in [np.cos(k*x),np.sin(k*x)]]);a=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0];h=np.hypot(a[1::2],a[2::2]);print(json.dumps(dict(stop=float(t[-1]),output_dBu=float(20*np.log10(h[0]/np.sqrt(2)/.775)),THD_pct=float(100*np.linalg.norm(h[1:])/h[0]),K2_K20_pct=(100*h[1:]/h[0]).tolist(),rmsout_mean=float(np.mean(s.vec('v(rmsout)')[sel])))),flush=True)
