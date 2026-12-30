"""Physics-based equivalent passive models fitted to published test fixtures.
No assertion that these are original-vintage part numbers or measured unit values.
"""
import numpy as np
from pathlib import Path
import json,math
P=Path(__file__).resolve().parents[1]
# Barry (2014) Table 4-1 measured 100k NOS carbon composition PSD:
# S_v=alpha abs(Vdc)^gamma / f^beta. For ngspice resistor Norton source
# KF=alpha R^(gamma-2) when width/length exponents disabled.
CC_HALF=(4.2889e-12,.9884,1.3766)
CC_ONE=(1.5086e-13,.9979,1.8582)
CC_TWO=(1.6224e-14,.9956,1.9761)
# OHMITE case volumes (OD vs OF) used for same-material candidate 1/4W scaling.
volume_ratio=(.406*.150**2)/(.276*.098**2)
def cc_model(R,watts=.25):
    a,b,g=CC_HALF if watts<=.5 else CC_ONE if watts<=1 else CC_TWO
    if watts<=.25:a*=volume_ratio
    kf=a*R**(g-2)
    # Allen-Bradley EB maximum voltage coefficient; interpolated log R.
    vco=np.interp(np.log10(R),[3,4,5,6,7],[.005,.007,.014,.020,.030])*.01
    return kf,b,g,vco
# First-order harmonic perturbation of series R driving charge polynomial.
# q=C(v+a*v^2+b*v^3); dQ/dV is physically integrated by SPICE.
def cap_fit(C,R,f,source_rms,dc,h20,h2dc):
    omega=2*np.pi*f
    peak=np.sqrt(2)*source_rms/abs(1+1j*omega*R*C)
    factor=abs(2j*omega*C/(1/R+2j*omega*C))*peak/2
    a=10**(h20/20)/factor
    b=(10**(h2dc/20)/factor-a)/(3*dc)
    return a,b
# 63V Philips/BC 470 PET from Bateman Fig 9: 1uF, 100R, 1k, 4V source,
# THD k2 -124.9 unbiased and -112.43 with 18V. Approx single tone fit
# to two-tone measurement, harmonic magnitudes only; charge proxy not a
# physical claim about material's specific absorption dynamics.
PET=cap_fit(1e-6,100,1000,4,18,-124.9,-112.43)
# 100uF Rubycon YXF, 100Hz 10R, 0.1V source, K2 -102.8 and -90.0 at 18V.
EL=cap_fit(100e-6,10,100,.1,18,-102.8,-90)
# WIMA PET data sheet tanδ maxima .008@1k, .015@10k. Passive
# two-element relaxation+ESR fit at two frequencies, loss pole chosen at 1k.
# Cmain reduced to keep total low-frequency nominal capacitance.
tau=1/(2*np.pi*1000)
x,cfrac=np.linalg.solve([[1,.5],[10,10/101]],[.008,.015])
def cap_branches(name,p,n,C,electrolytic=False,polarity=1):
    av,bv=EL if electrolytic else PET
    # Use polynomial only in nominal operating region; all coefficients
    # are magnitude fits from surrogate specimens, not original measurements.
    av*=polarity
    if electrolytic:
        df=.1 if C>1e-3 or 5e-6<C<10e-6 else .14
        esr=df/(2*np.pi*120*C)
        return [f'R{name}_ESR {p} {name}i {esr:.12g}',
                f'C{name} {name}i {n} Q=\'{C:.12g}*(v({name}i,{n})+{av:.12g}*v({name}i,{n})^2+{bv:.12g}*v({name}i,{n})^3)\'']
    esr=x/(2*np.pi*1000*C)
    cm=C*(1-cfrac);cl=C*cfrac
    return [f'R{name}_ESR {p} {name}i {esr:.12g}',
            f'C{name} {name}i {n} Q=\'{cm:.12g}*(v({name}i,{n})+{av:.12g}*v({name}i,{n})^2+{bv:.12g}*v({name}i,{n})^3)\'',
            f'R{name}_LOSS {name}i {name}d {tau/cl:.12g}',
            f'C{name}_LOSS {name}d {n} {cl:.12g}',
            f'R{name}_INS {name}i {n} {min(1e10,1250/C):.12g}']
if __name__=='__main__':
    data=dict(carbon_half_watt_100k=CC_HALF,carbon_one_watt_100k=CC_ONE,carbon_two_watt_100k=CC_TWO,quarter_watt_volume_scaling=volume_ratio,
              PET_charge_coefficients=list(PET),electrolytic_charge_coefficients=list(EL),fit_PET_dispersion_fraction=cfrac,fit_PET_relaxation_s=tau,fit_PET_esr_normalized=x,
              notes='Alpha extrapolated across resistor values; 1/4W size scaling derived from package volume, not separately measured construction. Charge proxy fitted to magnitude only, fixture assumed measurement across capacitor; phase sign not recovered. Film dispersion uses max loss ratings and a selected 1kHz relaxation pole, not separately measured DA. Electrolytic ESR from CDE RSC, nonlinear coefficients from YXF 100uF. No claim these are original parts.')
    (P/'results'/'passive_model_fits.json').write_text(json.dumps(data,indent=2))
    print(data)
