"""Factory 125–216: diagnostic, independently Q-biased device and path sensitivity.
Each candidate retains the C1/R6/R7/C22 topology unless explicitly labeled C1-open.
No candidate is automatically applied to production. Existing timing fixture matches
measured 10 dB high GR at -10/-30 dBu, 2 kHz, same actual ratio/attack/release.
"""
import os,sys,json,math,re,multiprocessing as mp
from pathlib import Path
from scipy.optimize import brentq
from build_closed_loop import netlist as original,SP,P
from factory125_timing import job
import factory125_timing as ft
CASES={
 'baseline':{},
 'beta_low':{'beta':.00025}, # selected VTO=-2, ideal IDSS near 1 mA
 'beta_high':{'beta':.00125}, # selected VTO=-2, ideal IDSS near 5 mA
 'c1_open':{'open':True}, # intentional non-factory diagnostic
 'rectifier_max_leak':{'leak':3e-9},
 'beta_high_leak_0p3na':{'beta':.00125,'leak':.3e-9},
 'beta_high_leak_1na':{'beta':.00125,'leak':1e-9},
 'beta_high_leak_3na':{'beta':.00125,'leak':3e-9},
 'selected_5457_no_leak':{'beta':.001071428571,'lambda':.008},
 'selected_5457_leak_0p3na':{'beta':.001071428571,'lambda':.008,'leak':.3e-9},
 'selected_5457_leak_1na':{'beta':.001071428571,'lambda':.008,'leak':1e-9},
 'selected_5457_leak_3na':{'beta':.001071428571,'lambda':.008,'leak':3e-9}, # 3nA per FD333, optimistic constant reverse saturation
 'dielectric_leak_100meg':{'ins':1e8}, # deliberate pessimistic low insulation diagnostic
}
def case(arg):
 name,rel=arg
 os.chdir(SP)
 opts=CASES[name]
 tag=f'{name}_{rel}'
 modelname=f'factory125_discharge_model_{tag}.lib'
 libname=f'factory125_discharge_cell_{tag}.lib'
 dname=f'factory125_discharge_diode_{tag}.lib'
 model=(SP/'stage9_q1_region.lib').read_text()
 if 'beta' in opts:
  model=re.sub(r'(?m)(^\.model FET_5457_125_SELECTED.*? BETA=)\S+',rf'\g<1>{opts["beta"]:.12g}',model)
 if 'lambda' in opts:
  model=re.sub(r'(?m)(^\.model FET_5457_125_SELECTED.*? LAMBDA=)\S+',rf'\g<1>{opts["lambda"]:.12g}',model)
 (SP/modelname).write_text(model)
 lib=(SP/'stage5_circuit_esr.lib').read_text()
 start=lib.index('.subckt GR_CELL_125');end=lib.index('.ends GR_CELL_125',start)
 cell=lib[start:end]
 if opts.get('open'):cell=re.sub(r'(?m)^C1 C1i C1B .+$','C1 C1i C1B 1f',cell)
 if 'ins' in opts:cell=re.sub(r'(?m)^RGR_CELL_125_C1_INS C1i C1B .+$',f'RGR_CELL_125_C1_INS C1i C1B {opts["ins"]}',cell)
 lib=lib[:start]+cell+lib[end:]
 if opts.get('leak'):
  # Reverse current is a separate behavioral leakage term: do not alter diode VF.
  # Smooth transition near 0V; actual room-temp guarantees are at 125V reverse.
  start=lib.index('.subckt DETECTOR_125');end=lib.index('.ends DETECTOR_125',start)
  cell=lib[start:end].replace('D2 A DET FD333_REQUIRED',f'D2 A DET FD333_REQUIRED\nBL2 DET A I={opts["leak"]/2:.12g}*(1+tanh((v(DET,A)-.03)/.01))').replace('D3 B DET FD333_REQUIRED',f'D3 B DET FD333_REQUIRED\nBL3 DET B I={opts["leak"]/2:.12g}*(1+tanh((v(DET,B)-.03)/.01))')
  lib=lib[:start]+cell+lib[end:]
 (SP/libname).write_text(lib)
 def netlist(**kw):
  return original(**kw).replace('stage9_q1_region.lib',modelname).replace('stage5_circuit_esr.lib',libname)
 # Re-run the physical 1dB calibration (0 dBu terminal, 1 kHz, GR off).
 import factory125_calibrate as cal
 cal.netlist=netlist
 cal.p=SP/f'factory125_discharge_qb_{tag}.cir'
 try:
  out=brentq(lambda o:cal.run(1,o)-11,.005,.9)
  out=brentq(lambda o:cal.run(1,o,True)[0]-11,max(.001,out-.05),min(.99,out+.05),xtol=2e-6)
  bias=brentq(lambda b:cal.run(b,out,True)[0]-10,0,1,xtol=2e-6)
  q=cal.run(bias,out,True)
  ft.B=bias;ft.netlist=netlist
  ft.P=P/'results'/'factory125_discharge_candidates'/tag
  (ft.P/'results').mkdir(parents=True,exist_ok=True)
  print(json.dumps(dict(stage='calibrated',case=name,release=rel,qbias=q[2]['qbias'][0],trim=bias,output_dbu=q[0],gate=q[2]['xgr.gate'][0])),flush=True)
  row=job((20,1,rel,-10,-30,10,2000))
  row.update(case=name,calibration_bias=bias,calibration_qbias_voltage=q[2]['qbias'][0],calibration_output_dbu=q[0],modification=opts)
  return row
 except Exception as e:return dict(case=name,release=rel,error=repr(e))
 finally:
  for p in (SP/modelname,SP/libname,cal.p):p.unlink(missing_ok=True)
if __name__=='__main__':
 # Slow end discriminates the underlying effect; fast end for best-grounded variants.
 extended='extended' in sys.argv
 selected='selected' in sys.argv
 jobs=([(name,1) for name in CASES if '_leak_' in name and name.startswith('beta_high')]+[('beta_high_leak_3na',0)]) if extended else [(name,1) for name in CASES if name!='baseline' and not name.startswith('beta_high_leak_')] + [('beta_high',0),('c1_open',0)]
 if selected:
  jobs=[(n,1) for n in CASES if n.startswith('selected_5457')]+[('selected_5457_leak_3na',0)]
 rows=[]
 dest=P/'results'/('factory125_discharge_sweep_selected.json' if selected else 'factory125_discharge_sweep_extended.json' if extended else 'factory125_discharge_sweep.json')
 with mp.Pool(min(5,len(jobs)),maxtasksperchild=1) as pool:
  for row in pool.imap_unordered(case,jobs):
   rows.append(row)
   print(json.dumps(row),flush=True)
   dest.write_text(json.dumps(rows,indent=2)+'\n')
