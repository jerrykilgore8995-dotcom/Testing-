from pathlib import Path
import numpy as np, json, re
from scipy.optimize import brentq
src=Path('DBX160VU_Lab/bench_app_200_208.py').read_text()
exec(src.split('def op(')[0])
r=28301.515743961318
p=.5086155107370661
def deck(port='in'):
 a=d200(0,p,r,ac='none')
 a=a.replace('VIN SRC 0 AC 0 SIN(0 0 1000)\nC12 SRC RS .47u\nR26 RS IN 100k',f'IIN 0 IN DC 0 AC {int(port=="in")}')
 a=a.replace('VZERO OUT 0 0',f'VZERO OUT 0 DC 0 AC {int(port=="out")}')
 if port=='cv':a=a.replace('VDRV DRV 0 DC 0 AC 0','VDRV DRV 0 DC 0 AC 1')
 return a
for port in ['in','out','cv']:
 a=go(deck(port),'ac dec 40 20 20000','v(in) i(vzero) v(ctrl) i(vdrv)')
 z=a[:,1::2]+1j*a[:,2::2];f=a[:,0];h=[interp(f,z[:,i],1000) for i in range(4)]
 if port=='in':pr('PORT_INPUT',dict(Zin=abs(h[0]),gain_dB=20*np.log10(abs(h[1])),FR_dB=float(np.max(abs(20*np.log10(abs(z[:,1]/h[1]))))),phase20k=float(np.angle(z[-1,1]/h[1],deg=True))))
 if port=='out':pr('PORT_OUTPUT',dict(Zout=1/abs(h[1])))
 if port=='cv':pr('PORT_CONTROL',dict(feedthrough_A_V=abs(h[1]),driver_Z=1/abs(h[3]),ctrlV_per_driver=abs(h[2])))
# Remove transimpedance resistor thermal noise using noiseless H sensor.
a=deck('in')+'\nHNOISE NN 0 VZERO 100000\n'
log=go(a,'noise v(NN) IIN dec 40 20 20000\nprint onoise_total')
m=re.search(r'onoise_total\s*=\s*([0-9.eE+-]+)',log)
pr('MODULE_NOISE',dict(pA=float(m[1])*1e7))
