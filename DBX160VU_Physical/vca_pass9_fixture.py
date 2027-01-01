"""Actual 200 circuit, factory board I/V/trim networks. Detector replaced only by its load in this isolated test."""
from pathlib import Path
from ngspice_runner import Spice
import numpy as np,json,re,sys
s=Spice();base=Path('front_end.cir').read_text()
base=base.replace('R38 RMSAC RMSIN 23.2k','R38 RMSAC 0 23.2k');base=re.sub(r'^X208 .*$', '',base,flags=re.M)
mode=sys.argv[1];p=Path('vca_pass9_'+mode+'_scratch.cir')
if mode=='law':
 # DC external drive followed by original control summing resistors. AC small signal, zero audio DC.
 for u in [-.24,-.12,-.06,-.03,0,.03,.06,.12,.24]:
  deck=base.replace('VDRV DRIVE 0 0',f'VDRV DRIVE 0 {u}')
  p.write_text(deck);s.source(p);s.cmd('op')
  ctrl=float(s.vec('v(ctrl)')[0]);out=float(s.vec('v(iv)')[0])
  s.cmd('ac lin 1 1000 1000');a=abs(s.vec('v(iv)')[0])
  print(json.dumps(dict(drive_V=u,ctrl_V=ctrl,out_DC_V=out,ac_gain_dB=20*np.log10(a))),flush=True)
elif mode=='feedthrough':
 # zero input; control line 10Hz 20mVpk (roughly 3dB peak gain modulation).
 d=base.replace('VDRV DRIVE 0 0','VDRV DRIVE 0 SIN(0 .02 10)').replace('SIN(0 -.614 1000)','0').replace('SIN(0 .614 1000)','0')
 for trim in [.475,.49,.5086,.53]:
  p.write_text(d.replace('VCASYM=.5086',f'VCASYM={trim}'));s.source(p);s.cmd('tran 100u .4 .3 100u');t=s.vec('time');assert t[-1]>.399
  y=s.vec('v(iv)');x=t*2*np.pi*10;A=np.column_stack([np.ones(len(x)),np.cos(x),np.sin(x)]);w=np.sqrt(np.gradient(t));b=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0]
  print(json.dumps(dict(trim=trim,control_peak_V=.02,output_dc_V=b[0],feedthrough_uVrms=float(np.hypot(b[1],b[2])*1e6/np.sqrt(2)))),flush=True)
else:
 f=float(sys.argv[2]);db=float(sys.argv[3]);trim=float(sys.argv[4]);drive=float(sys.argv[5]) if len(sys.argv)>5 else 0.
 a=.775*10**(db/20)*2**.5/2
 d=base.replace('VCASYM=.5086',f'VCASYM={trim}').replace('VDRV DRIVE 0 0',f'VDRV DRIVE 0 {drive}').replace('SIN(0 -.614 1000)',f'SIN(0 {-a} {f})').replace('SIN(0 .614 1000)',f'SIN(0 {a} {f})')
 p=Path(f'vca_pass9_{f:g}_{db:g}_{trim:g}_{drive:g}_scratch.cir');p.write_text(d);s.source(p);duration=max(.06,20/f);s.cmd(f'tran {1/f/150} {duration} {duration-10/f} {1/f/150}');t=s.vec('time');assert t[-1]>.999*duration
 y=s.vec('v(iv)');x=t*2*np.pi*f;A=np.column_stack([np.ones(len(x))]+[v for k in range(1,21) for v in [np.cos(k*x),np.sin(k*x)]]);w=np.sqrt(np.gradient(t));b=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2]);print(json.dumps(dict(hz=f,db=db,trim=trim,drive=drive,gain_dB=20*np.log10(h[0]/(2*a)),THD_pct=100*np.linalg.norm(h[1:])/h[0],K2_K20_pct=(100*h[1:]/h[0]).tolist())),flush=True)
