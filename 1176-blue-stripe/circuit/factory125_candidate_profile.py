"""Explicit experimental component-selection profile, NOT the default Rev A.
Selected 2N5457 service-equivalent card: IDSS≈4.78mA, yfs≈4.77mS at 15V,
yos≈34uS. FD333 independent reverse leakage parameter (per diode).
3nA is the 25C 125V datasheet maximum, NOT measured at actual 4V operation.
The original C1/R6/R7/C6/C22/C27/pot wiring remains unmodified.
"""
import re
from build_closed_loop import netlist,SP
LEAK=3e-9
MODEL='factory125_selected_5457_candidate.lib'
CIRCUIT='factory125_fd333_leak_candidate_esr.lib'
def prepare():
 model=(SP/'stage9_q1_region.lib').read_text()
 model=re.sub(r'(?m)(^\.model FET_5457_125_SELECTED.*? BETA=)\S+',r'\g<1>0.001071428571',model)
 model=re.sub(r'(?m)(^\.model FET_5457_125_SELECTED.*? LAMBDA=)\S+',r'\g<1>0.008',model)
 (SP/MODEL).write_text(model)
 lib=(SP/'stage5_circuit_esr.lib').read_text()
 start=lib.index('.subckt DETECTOR_125');end=lib.index('.ends DETECTOR_125',start)
 cell=lib[start:end]
 # Independent low-current reverse branch, with the same forward diode model.
 # Smooth saturation, parameterized in A per reverse branch.
 cell=cell.replace('D2 A DET FD333_REQUIRED',f'D2 A DET FD333_REQUIRED\nBL2 DET A I={LEAK/2:.12g}*(1+tanh((v(DET,A)-.03)/.01))')
 cell=cell.replace('D3 B DET FD333_REQUIRED',f'D3 B DET FD333_REQUIRED\nBL3 DET B I={LEAK/2:.12g}*(1+tanh((v(DET,B)-.03)/.01))')
 (SP/CIRCUIT).write_text(lib[:start]+cell+lib[end:])
def candidate_netlist(**kw):
 if kw.get('ratio_board','factory_125')!='factory_125' or kw.get('components')!='esr':
  raise ValueError('Candidate only validated for 125–216 nominal ESR circuit')
 return netlist(**kw).replace('stage9_q1_region.lib',MODEL).replace('stage5_circuit_esr.lib',CIRCUIT)
if __name__=='__main__':prepare()
