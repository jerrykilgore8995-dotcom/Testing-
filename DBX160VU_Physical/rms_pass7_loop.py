"""Local return-ratio diagnostic for each LM301 loop at low-current DC bias."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,sys
s=Spice();base=Path('rms_pass7_fixture.cir').read_text()
orig=Path('dbx208_die_pass5.cir').read_text()
for k in [1,2]:
 name=f'dbx208_pass7_loop{k}_scratch.cir'
 mod=orig.replace('XIC1 GND IN LOG VP VN COMP1 COMP8 LM301','XIC1 GND IN LOGDRV VP VN COMP1 COMP8 LM301\nVLOOP LOGDRV LOG DC 0 AC 1') if k==1 else orig.replace('XIC2 REF SYM LOG2 VP VN COMP2 COMP28 LM301','XIC2 REF SYM LOGDRV VP VN COMP2 COMP28 LM301\nVLOOP LOGDRV LOG2 DC 0 AC 1')
 Path(name).write_text(mod)
 p=Path(f'rms7_loop{k}_scratch.cir');p.write_text(base.replace('dbx208_die_pass5.cir',name))
 s.source(p);s.cmd('op');s.cmd('ac dec 100 10 100meg')
 f=s.vec('frequency').real;v=s.vec('v(x208.logdrv)');q=s.vec('v(x208.log' + ('2' if k==2 else '')+')');L=-v/q;g=20*np.log10(abs(L));ph=np.unwrap(np.angle(L))*180/np.pi
 j=np.where(np.diff(np.sign(g))!=0)[0]
 print(json.dumps(dict(loop=k,points=[dict(f=float(f[i]),gain=float(g[i]),phase=float(ph[i])) for i in j],peak_gain=float(g.max()),phase_low=float(ph[0]))),flush=True)
