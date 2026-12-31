"""Generate fully wired transient/AC/noise SPICE bench from factory subcircuits.
Measured-constraint control law, physically loaded rails, and component profiles.
"""
from pathlib import Path
import math,re,json
from controls import pad
from passives import cc_model,cap_branches
P=Path(__file__).resolve().parents[1]; SP=P/'spice'
# Component substitutions are explicit. Reference values use equivalent series max
# dissipation specifications, not measured as-built values. Keep ideal mode for comparison.
def cap_value(s):
    units={'u':1e-6,'p':1e-12,'n':1e-9}
    return float(s[:-1])*units[s[-1]] if s[-1] in units else float(s)
def build_library(advanced=True):
    txt=(SP/'circuit.lib').read_text()
    output=[];block=''
    for line in txt.splitlines():
        if line.startswith('.subckt'):block=line.split()[1]
        if advanced and line.startswith('R') and len(line.split())==4 and re.fullmatch(r'R\d+',line.split()[0]):
            name,aa,bb,rv=line.split()
            # Do not treat potentiometer tracks, feedback winding copper or
            # externally imposed matching resistors as carbon composition.
            try:
                rr=float(rv[:-3])*1e6 if rv.lower().endswith('meg') else float(rv[:-1])*1e3 if rv.lower().endswith('k') else float(rv)
            except ValueError:rr=None
            if rr is not None and name!='R80':
                kf,ef,af,vco=cc_model(rr,5 if name=='R80' else .25)
                mn=f'CC_{block}_{name}'
                output.extend([f'.model {mn} R(KF={kf:.12g} AF={af:.12g} EF={ef:.12g} WF=0 LF=0)',
                               f'{name} {aa} {bb} {rr:.12g} {mn}',
                               f'B{name}_VC {aa} {bb} I=v({aa},{bb})/{rr:.12g}*(1/(1-{vco:.12g}*abs(v({aa},{bb})))-1)'])
                continue
        # Physical coupling capacitors: original nominal C, representative CDE/RSC tanδ
        # at 120Hz for aluminum; WIMA PET at 1kHz for film.
        parts=line.split()
        if parts and parts[0][0]=='C' and len(parts)==4:
            name,a,b,sv=parts
            try:C=cap_value(sv)
            except ValueError: C=None
            if C is not None and C>=1e-7:
                # 6.4uF and larger are aluminum; 1uF coupling presumed film,
                # original part technology not verified; independently switchable.
                electrolytic=C>=6e-6
                if advanced:
                    # Electrolytic positive terminal: original circuits mostly p
                    # positive, negative rails and negative detector bias reversed.
                    polarity=-1 if block in ('PSU','DETECTOR') and name in ('C21','C25','C26') else 1
                    # For C21,C25,C26 in source netlist p=ground, which is positive.
                    polarity=1
                    # sidechain coupling C19/C20 source emitters positive.
                    output.extend(cap_branches(block+'_'+name,a,b,C,electrolytic,polarity))
                    continue
                if electrolytic:
                    # Illinois/CDE RSC 25V DF=.14; 50V .10; 10V .22. Use actual
                    # original rated voltage class where legible; 2000u filter .10 @50V.
                    df=.10 if C>1e-3 or 5e-6<C<10e-6 else .14
                    esr=df/(2*math.pi*120*C)
                    leak=1/(.01*C) # IEC data: I_leak(max) = .01*C(uF)*V in uA, R=1/(.01*C)
                    output.append(f'R{block}_{name}_ESR {a} {name}i {esr:.9g}')
                    output.append(f'{name} {name}i {b} {sv}')
                    # Leakage maximum is not a representative typical; retained as separate
                    # spec-limit model only, omitted from nominal default.
                    output.append(f'* max-leakage spec equivalent {leak:.9g} ohm')
                else:
                    esr=.008/(2*math.pi*1000*C)
                    output.append(f'R{block}_{name}_ESR {a} {name}i {esr:.9g}')
                    output.append(f'{name} {name}i {b} {sv}')
                    output.append(f'R{block}_{name}_INS {name}i {b} 10G')
                continue
        # C7/C10 parameterized nominal 1u coupling
        if parts and len(parts)==4 and parts[-1] in ('{C7VAL}','{C10VAL}'):
            name,a,b,val=parts
            if advanced:
                output.extend(cap_branches(block+'_'+name,a,b,1e-6,False))
                continue
            output.extend([f'R{block}_{name}_ESR {a} {name}i 1.2732395',f'{name} {name}i {b} {val}',f'R{block}_{name}_INS {name}i {b} 1.25G'])
            continue
        output.append(line)
    # Q1-only independently fitted alternatives. Preserve the correct topology and
    # actual passive component models in each library, including ideal mode below.
    result='\n'.join(output)+'\n'
    (SP/('stage5_circuit.lib' if advanced else 'stage5_circuit_esr.lib')).write_text(result)
    emit_q1_profiles(result, 'advanced' if advanced else 'esr')
def emit_q1_profiles(lib,mode):
    block=re.search(r'\.subckt GR_CELL SEC CV GR GND.*?\.ends GR_CELL\b',lib,re.S).group()
    (SP/f'stage9_q1_cells_{mode}.lib').write_text('\n'.join(block.replace('GR_CELL','GR_CELL_'+tag).replace('FET_5457_CAND',mdl) for tag,mdl in [('ONSEMI_SYM','FET_5457_ONSEMI_LOW'),('ONSEMI_REGION','FET_5457_NATIVE_REGION'),('ONSEMI_CVREGION','FET_5457_NATIVE_CVREGION')])+'\n')
def netlist(ratio=4,rotation=.5,output=.5,attack=.95,release=.02,bias=None,dbu=-8,frequency=1000,gr=True,psu=False,secondary_rms=32.5,secondary_r=10,step=False,components=True,src='tone',duration=.35,magnetic_loss=False,semiconductor_noise=False,all_buttons=False,native_magnetic=False,ratio_board="factory_125",fet_profile="vendor",meter_null=.5,meter_zero=.5,meter_tracking=1000,meter_load=3900):
    profiles={'vendor':('GR_CELL',None),'measured_match':('GR_CELL_MATCHED','stage7_selected_fets.lib'),'onsemi_sym':('GR_CELL_ONSEMI_SYM','stage9_q1_fit.lib'),'onsemi_region':('GR_CELL_ONSEMI_REGION','stage9_q1_region.lib'),'onsemi_cvregion':('GR_CELL_ONSEMI_CVREGION','stage9_q1_cvregion.lib')}
    if fet_profile not in profiles: raise ValueError('Unknown FET profile')
    gr_subckt,extra_model=profiles[fet_profile]
    ratio_boards={'original':'RATIO_LADDERS','documented_pop_mod':'RATIO_POP_MOD','later_blue_stripe_retrofit':'RATIO_BLUE_STRIPE_LATER','factory_125':'RATIO_125'}
    if ratio_board not in ratio_boards: raise ValueError('Unknown ratio board')
    ratio_subckt=ratio_boards[ratio_board]
    factory_125=ratio_board=="factory_125"
    if bias is None:bias=.13530517879133327 if factory_125 else .2088919537907
    if factory_125:
        gr_subckt="GR_CELL_125";extra_model="stage9_q1_region.lib"
    bridge,shunt=pad(rotation)
    amp=2*.775*math.sqrt(2)*10**(dbu/20)
    a=['Closed loop factory Rev A serial 125-216' if factory_125 else 'Closed loop archival Rev A 101-125, circuit reference bench',
       '.include '+('stage5_jfet_noise_fit.lib' if semiconductor_noise=='jfet' else 'stage5_noise_models.lib' if semiconductor_noise else 'models.lib'),'.include stage5_devices.lib',
       '.include '+('stage5_circuit.lib' if components is True else 'stage5_circuit_esr.lib' if components=='esr' else 'circuit.lib'),
       '.include cj_p12.lib','.include '+(('m6_lossfit' if magnetic_loss else 'm6_nonlinear')+('_native' if native_magnetic else '')+'.lib'),
       '.options reltol=0.0005 abstol=1e-11 vntol=1e-7 method=gear maxord=2',
       '.temp 27']
    if fet_profile=='onsemi_region' and semiconductor_noise and not factory_125:extra_model='stage9_q1_region_noise.lib'
    if extra_model:a.append('.include '+extra_model)
    if fet_profile.startswith('onsemi_'):
        mode='advanced' if components is True else 'esr' if components=='esr' else 'ideal'
        a.append('.include stage9_q1_cells_'+mode+'.lib')
    if step:
        a += [f'VAMP AMP 0 PWL(0 {amp/10} 0.04999 {amp/10} 0.05 {amp} 0.14999 {amp} 0.15 {amp/10} {duration} {amp/10})',
              f'VIN SRC 0 DC 0 AC 2',f'BINPUT SIG 0 V=V(AMP)*sin(2*pi*{frequency}*time)','RGEN SIG INP 600']
    else:
        a+=[f'VIN SRC 0 SIN(0 {amp} {frequency}) AC 2','RGEN SRC INP 600']
    if psu:
        pk=math.sqrt(2)*secondary_rms
        # Center-tapped isolated secondary Thevenin reference; no primary/core
        # characterization claimed. DCR derived from CJ Rev G 336 turns #30
        # and equivalent approximately 86mm mean turn length.
        a+=[f'VAC1 MA1 0 DC {pk} SIN(0 {pk} 60 0 0 90)',f'VAC2 MA2 0 DC {-pk} SIN(0 {pk} 60 0 0 -90)',
            f'RW1 MA1 AC1 {secondary_r}',f'RW2 MA2 AC2 {secondary_r}',
            'XPSU AC1 AC2 V30 VN10 0 PSU']
    else:a+=['VPLUS V30 0 30','VMINUS VN10 0 -10']
    a+=[f'XATT INP 0 PRI ATTENUATOR params: RBRIDGE={bridge:.12g} RSHUNT={shunt:.12g}',
        'XT1 PRI 0 SEC 0 T1_CJ_P12','XGR SEC CV GRN 0 '+gr_subckt,
        'XPRE GRN PAOUT V30 0 '+('PREAMP_125' if factory_125 else 'PREAMP')+' params: R8VAL=10k C7VAL=1u',
        f'R23A PAOUT WIPER {max(.01,250000*(1-output))}',f'R23B WIPER 0 {max(.01,250000*output)}',
        'XAMP WIPER COL EMIT EMITRET SLATE V30 0 '+('LINEAMP_125 params: C10VAL=1u R30VAL=150k' if factory_125 else 'LINEAMP params: C10VAL=1u R30VAL=120k'),
        'XT2 COL V30 BLUE 0 EMITRET EMIT SLATE 0 '+('T2_5002_M6_LOSSFIT' if magnetic_loss else 'T2_5002_M6_CAND')+' params: REDDY=111290',
        'RLOAD BLUE 0 600',
        'XLAD PAOUT A4 A8 A12 A20 B4 B8 B12 B20 QBIAS VN10 0 '+ratio_subckt,
        f'RSW_A{ratio} A{ratio} SCIN 0.01', f'RSW_B{ratio} B{ratio} THRESH 0.01',
        'XCONTROL SCIN RECT1 RECT2 V30 0 '+('CONTROLAMP_125' if factory_125 else 'CONTROLAMP'),
        f'XDET RECT1 RECT2 THRESH QBIAS CV VN10 0 '+('DETECTOR_125' if factory_125 else 'DETECTOR')+f' params: ATT={attack} REL={release} BIAS={bias}']
    if factory_125:a += [f'XMETER CV V30 VN10 0 METER_125 params: NULL={meter_null} ZERO={meter_zero} R44VAL={meter_tracking} RMETVAL={meter_load}']
    # Original contact set, selected ratio shorts both AC and DC taps.
    # All-buttons ties all taps together, avoiding imposed gain laws.
    if all_buttons:
        a=[x for x in a if not x.startswith(('RSW_A','RSW_B'))]
        if gr:a += [f'RSW_A{r} A{r} SCIN .01' for r in (4,8,12,20)]
        a += [f'RSW_B{r} B{r} THRESH .01' for r in (4,8,12,20)]
    if not gr:
        # SPDT GR-off switch grounds control-amp input, disconnects ladder.
        # Gate CV returns through the real release network to QBIAS; do not
        # clamp to an unrelated voltage (Stage 5 error).
        a=[x for x in a if not x.startswith('RSW_A')]
        a+=['RSCINPUT SCIN 0 1m']
    a+=['.end']
    return '\n'.join(a)+'\n'
def write(**kw):
    path=SP/'closed_loop_bench.cir';path.write_text(netlist(**kw));return path
if __name__=='__main__':
    build_library(False);build_library(True);emit_q1_profiles((SP/"circuit.lib").read_text(),"ideal");write()
