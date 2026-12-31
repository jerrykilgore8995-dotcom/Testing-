"""Hairball GR bridge/null trim and output noise check (physical device models).
Noise analysis is linearized about the operating point; deterministic timing
transients do not randomly inject noise into peak crossing measurements.
"""
import sys,json,numpy as np,math
from scipy.optimize import least_squares,brentq
from hairball_revA_circuit import *
from ngspice_runner import Spice
from hairball_revA_factory_test import OUT
def main():
 import os
 os.chdir(SP);s=Spice();p=SP/'hairball_vu_fixture.cir'
 p.write_text('Meter reference\n.include '+MODEL+'\nVIN IN 0 SIN(0 1.736654 1000)\nRREF IN DM 3600\nDMP DM MP HB_GE\nDMN 0 MP HB_GE\nDMPP MN DM HB_GE\nDMNN MN 0 HB_GE\nRMETER MP MN 3900\n.end\n')
 s.source(p);s.cmd('tran 5u .02');t=s.vec('time');i=(s.vec('v(mp)')-s.vec('v(mn)'))/3900
 ref=float(np.trapezoid(i[t>.01],t[t>.01])/(t[-1]-t[t>.01][0]))
 cal=json.loads((OUT/'qbias.json').read_text())
 kw=cal['knobs']|dict(dbu=-100,gr=False)
 def dc(n,z,tr):
  p.write_text(netlist(**kw,meter_null=n,meter_zero=z,meter_tracking=tr));s.source(p);s.cmd('op')
  def v(n):return float(s.vec('v(xmeter.'+n+')')[0])
  return v('cm12')-v('cm13'),(v('mp')-v('mn'))/3900,v('sm'),v('dm')
 def fun(x):
  d,i,_,_=dc(x[0],x[1],.001);return [d,(i-ref)*3900]
 r=least_squares(fun,[.5,.5],bounds=(0,1),xtol=1e-9,gtol=1e-9)
 n,z=map(float,r.x)
 def f(z):return dc(n,z,1000)[1]-ref
 if f(0)*f(1)<0:z=brentq(f,0,1)
 res=dict(null=n,zero=z,tracking_initial_ohm=1000,meter_0VU_current_A=ref,null_residual_V=fun(r.x)[0],zero_residual_A=f(z),dc=dc(n,z,1000))
 (OUT/'meter_dc_calibration.json').write_text(json.dumps(res,indent=2))
 print('METER',res,flush=True)
 p.write_text(netlist(**kw,meter_null=n,meter_zero=z,meter_tracking=1000,relay_load=True));s.source(p);s.cmd('noise v(blue) vin dec 30 20 20000')
 try:
  # ngspice noise analysis generates spectral then integrated plot.
  v=float(s.vec('onoise_total')[0]);d=dict(output_noise_rms_v=v,output_noise_dbu=20*math.log10(v/.775),band_hz=[20,20000],note='Bias-point SPICE noise, not transient stochastic injection; meters/rails calibrated approximations.')
  (OUT/'noise.json').write_text(json.dumps(d,indent=2));print('NOISE',d,flush=True)
 except Exception as e:print('NOISE_ERROR',str(e),flush=True)
if __name__=='__main__':main()
