"""C1-connected original schematic, advanced component models, loading, PSU, noise.
Physical reference is an independently simulated model, not hardware data.
"""
import argparse, json, math, os, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'circuit'))
from build_closed_loop import netlist, SP
from ngspice_runner import Spice
from scipy.optimize import brentq
def db(v):return float(20*np.log10(max(1e-20,v)/.775))
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    os.chdir(SP);s=Spice();path=SP/'reduced_reva_physical_temp.cir'
    meta={'kind':'direct_ngspice_advanced_component_reference','status':{},'load_ohm':600,'source_ohm':600}
    kw=dict(ratio=20,rotation=.5,output=.09897347413350228,bias=.13530517879133327,components=True,magnetic_loss=True,semiconductor_noise=True,gr=False,attack=1.,release=0.,fet_profile='onsemi_region',ratio_board='factory_125',psu=True)
    def setup(load=600,**override):
        opt=kw|override
        deck=netlist(**opt).replace('RLOAD BLUE 0 600',f'RLOAD BLUE 0 {load}')
        if opt.get('semiconductor_noise'):
            # Older noise library omitted selected 125–216 transistor models.
            # Restore their exact original cards, retaining the calibrated
            # noise-model library's existing BJT noise coefficients.
            noise=(SP/'stage5_noise_models.lib').read_text()
            have={line.split()[1].upper() for line in noise.splitlines() if line.lower().startswith('.model ')}
            missing=[line for line in (SP/'models.lib').read_text().splitlines() if line.lower().startswith('.model ') and line.split()[1].upper() not in have]
            deck=deck.replace('.end','\n'.join(missing)+'\n.end')
        path.write_text(deck);s.source(path)
    def ac(load=600,**override):
        setup(load,**override);s.cmd('ac dec 60 20 20000')
        return {k:s.vec(k) for k in ['frequency','v(src)','v(inp)','v(pri)','v(sec)','v(grn)','v(paout)','v(col)','v(slate)','v(blue)']}
    try:
        # Approximate starting trim via small-signal followed by loaded transient factory Q-bias.
        def gain(bias,output):
            setup(bias=bias,output=output);s.cmd('ac lin 1 1000 1000')
            return 20*math.log10(abs(s.vec('v(blue)')[0]/s.vec('v(inp)')[0]))
        o=brentq(lambda o:gain(1,o)-11,.005,.95);b=brentq(lambda b:gain(b,o)-10,0,1)
        kw.update(output=o,bias=b)
        meta['small_signal_trim']={'output_rotation':o,'bias':b,'drop_db':gain(1,o)-gain(b,o),'qualification':'AC trim only; transient factory Q-bias verification below'}
        def actual(bias,output):
            # Loaded terminal 0dBu: determine source correction by AC.
            setup(bias=bias,output=output,frequency=1000,dbu=0);s.cmd('ac lin 1 1000 1000')
            corr=-20*math.log10(abs(s.vec('v(inp)')[0]))
            setup(bias=bias,output=output,frequency=1000,dbu=corr);s.cmd('save v(blue) v(inp) v(v30) v(vn10)');s.cmd('tran 10u .30 0 10u')
            t=s.vec('time')
            if t[-1]<.29999:raise ValueError('incomplete Q-bias transient')
            tt=np.arange(.25,.30,1e-5);rms=lambda k:np.std(np.interp(tt,t,s.vec(k)))
            return db(rms('v(blue)')),db(rms('v(inp)'))
        o=brentq(lambda o:actual(1,o)[0]-11,max(.001,o-.08),min(.99,o+.08),xtol=1e-5)
        b=brentq(lambda b:actual(b,o)[0]-10,0,1,xtol=1e-5)
        f0=actual(1,o);f1=actual(b,o);kw.update(output=o,bias=b)
        meta['factory_transient_trim']={'output_rotation':o,'bias':b,'reference_dbu':f0[0],'calibrated_dbu':f1[0],'drop_db':f0[0]-f1[0],'loaded_terminal_dbu':f1[1],'passes':abs(f0[0]-f1[0]-1)<=.05 and abs(f1[1])<=.05}
        meta['status']['calibration']='measured'
    except Exception as e:meta['status']['calibration']=str(e)
    try:
        a=ac(600);b=ac(1200);f=a['frequency'].real
        # Source held fixed; output impedance from two loaded transfer voltages.
        z=600*a['v(inp)']/(a['v(src)']-a['v(inp)'])
        g=a['v(blue)']/b['v(blue)'];zo=600*1200*(1-g)/(1200*g-600)
        i=a['v(blue)']/600
        cols=[f,abs(z),np.angle(z,deg=True),abs(zo),np.angle(zo,deg=True),abs(i)]
        heads=['frequency_hz','zin_ohm','zin_phase_deg','zout_ohm','zout_phase_deg','output_current_A_per_AC_source']
        for k in ('v(pri)','v(sec)','v(grn)','v(paout)','v(col)','v(slate)','v(blue)'):
            h=a[k]/a['v(inp)'];cols.extend([20*np.log10(abs(h)),np.angle(h,deg=True)]);heads.extend([k+'_gain_db',k+'_phase_deg'])
        np.savetxt(out/'physical_ac_impedance.csv',np.column_stack(cols),delimiter=',',header=','.join(heads),comments='')
        meta['status']['ac_loading']='measured'
    except Exception as e:meta['status']['ac_loading']=str(e)
    try:
        setup();s.cmd('noise v(blue) vin dec 60 20 20000 1')
        total=float(s.vec('onoise_total')[0]);meta['output_noise_20Hz_20kHz_dbu']=db(total);s.cmd('setplot noise1')
        np.savetxt(out/'physical_noise_psd.csv',np.column_stack([s.vec('frequency'),s.vec('onoise_spectrum')]),delimiter=',',header='frequency_hz,output_noise_V_per_sqrt_Hz',comments='')
        meta['status']['noise']='measured; device noise parameters are model estimates'
    except Exception as e:meta['status']['noise']=str(e)
    try:
        setup(dbu=-140);s.cmd('save v(v30) v(vn10) v(blue)');s.cmd('tran 20u .65 0 20u');t=s.vec('time')
        if t[-1]<.6499:raise ValueError('incomplete supply transient')
        m=t>.4;np.savetxt(out/'physical_psu_ripple.csv',np.column_stack([t[m],s.vec('v(v30)')[m],s.vec('v(vn10)')[m],s.vec('v(blue)')[m]]),delimiter=',',header='time_s,positive_rail_v,negative_rail_v,output_v',comments='')
        meta['status']['psu']='measured; transformer secondary Thevenin model'
    except Exception as e:meta['status']['psu']=str(e)
    (out/'physical_reference.json').write_text(json.dumps(meta,indent=2)+'\n');path.unlink(missing_ok=True);print(json.dumps(meta,indent=2))
if __name__=='__main__':main()
