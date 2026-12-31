"""Separate Hairball FET/RACK A v1.14 nominal as-drawn circuit.
Model documentation: FET_RACK_A_v1.14 drawing 2017-11-14; .v1.12 official BOM.
Current project passive, semiconductor and transformer physics reused; no timing target fit.
"""
import math,re
from build_closed_loop import SP,P
from passives import cc_model,cap_branches
SRC='hairball_revA_v114_nominal.lib'
LIB='hairball_revA_v114_physical.lib'
MODEL='hairball_revA_v114_devices.lib'
SEL_LIB='hairball_revA_v114_selected_physical.lib'
# Selected-in-tolerance build: C22 10% low, R54 5% low, 5M release track 4% low.
SELECTED_C22=.198e-6
SELECTED_R54=1140.
SELECTED_R56=4.8e6
# Three-deck 600-ohm T-pad; mechanical taper not published. Fraction specifies
# 0..80 dB ideal electrical attenuation, not angular knob calibration.
def pad(u):
    k=10**(80*(1-u)/20)
    return max(.01,600*(k-1)/(k+1)),min(1e12,1200*k/max(k*k-1,1e-12))
def prepare(selected=False):
    source=(SP/'circuit.lib').read_text()
    blocks=[]
    def copy(name,changes=()):
        b=re.search(r'(?ms)^\.subckt '+name+r'\b.*?^\.ends '+name+r'\b',source).group()
        b=b.replace(name,'HB_'+name.replace('_125',''))
        for old,new in changes:
            if old not in b:raise ValueError(old)
            b=b.replace(old,new)
        blocks.append(b)
    copy('GR_CELL_125')
    copy('PREAMP_125',[('FET_5457_CAND','FET_J309_M'),('BJT_3707_CAND','HB_3391A'),('6.4u','6.8u'),('80u','100u')])
    copy('LINEAMP_125',[('FET_5457_CAND','FET_J309_M'),('6.4u','6.8u'),('80u','100u'),('BJT_3707_LOW_SELECTED','HB_3707_NOISE')])
    copy('RATIO_125',[('R18 PAOUT A20 47k','R78 PAOUT A20 47k'),('R58 QBIAS B4 120','R58 QBIAS B4 120\nROPT B4 THRESH 10Meg'),('B20 QBIAS VN10 GND','B20 QBIAS VN10 GND THRESH')])
    copy('CONTROLAMP_125',[('C18 VS GND 50u','C18 VS GND 47u'),('6.4u','6.8u')])
    copy('DETECTOR_125',[('R54 DET ATW 12k','R54 DET ATW 1.2k'),('C21 GND THRESH 80u','C21 GND THRESH 100u'),('R83 QBREF GND 1k','R83 QBREF GND 560')])
    # In GR mode the switch routes meter positive to Q11 drain/R79/R67,
    # negative to Q13 collector. Normal P2/P3 shunt closes tracking trim path.
    # True meter has internal germanium bridge and nominal coil 3.9k.
    copy('METER_125',[('RMETER CM12 CM13 {RMETVAL}','DMP DM MP HB_GE\nDMN CM13 MP HB_GE\nDMPP MN DM HB_GE\nDMNN MN CM13 HB_GE\nRMETER MP MN {RMETVAL}'),('R44VAL=1000','R44VAL=1000')])
    copy('PSU',[('2000u','2200u'),('R80 RAWP V30 250','R80 RAWP V30 75'),('R81 RAWN NMID 1.5k','R81 RAWN NMID 1k')])
    blocks.append(''' .subckt HB_TPAD INP INM PRI params: RSER=1 RSHUNT=1Meg
R1A INP MID {RSER}
R1B MID INM {RSHUNT}
R1C MID PRI {RSER}
.ends HB_TPAD'''.strip())
    raw='\n\n'.join(blocks)+'\n'
    if selected:
        raw=raw.replace('C22 CV GND .22u','C22 CV GND .198u').replace('R54 DET ATW 1.2k','R54 DET ATW 1140').replace('5Meg*REL','4.8Meg*REL').replace('5Meg*(1-REL)','4.8Meg*(1-REL)')
    if not selected:(SP/SRC).write_text(raw)
    # Use existing passive model family with the schematic's exact nominal C/R.
    def val(s):
        units={'u':1e-6,'p':1e-12,'n':1e-9,'k':1e3,'meg':1e6}
        m=re.fullmatch(r'([.\d]+)(meg|[upnk])?',s.lower())
        return float(m[1])*units.get(m[2],1) if m else None
    lst=[]
    for ln in raw.splitlines():
        p=ln.split()
        if ln.startswith('.subckt'):b=p[1]
        if len(p)==4 and p[0][0]=='R' and val(p[-1]) is not None:
            name,a,n,s=p;R=val(s);kf,af,ef,vc=cc_model(R,2 if name=='R80' else .25)
            model=b+'_'+name
            lst += [f'.model {model} R(KF={kf:.12g} AF={af:.12g} EF={ef:.12g} WF=0 LF=0)',f'{name} {a} {n} {R:.12g} {model}',f'B{name}_VC {a} {n} I=v({a},{n})/{R:.12g}*(1/(1-{vc:.12g}*abs(v({a},{n})))-1)']
        elif len(p)==4 and p[0].startswith('C') and (val(p[-1]) is not None or p[-1] in ['{C7VAL}','{C10VAL}']):
            name,a,n,s=p;C=val(s) or 1e-6
            # Keep C0G compensation caps ideal; use full existing passive
            # surrogate charge/loss/insulation model on film and electrolytic.
            if name in ['C6','C11','C16']:lst.append(ln)
            else:lst.extend(cap_branches(b+'_'+name,a,n,C,C>=6e-6 or name=='C17'))
        else:lst.append(ln)
    (SP/(SEL_LIB if selected else LIB)).write_text('\n'.join(lst)+'\n')
    # Real device identity, existing fitted 2N3707 noise family and selected
    # 2N5457. 2N3391A Fairchild model from mirrored manufacturer card.
    sc=(SP/'models.lib').read_text()
    sc=re.sub(r'(?m)^\.model (BJT_3707_SC_SELECTED|BJT_3707_METER_MATCHED) (.*)\)$',r'.model \1 \2 KF=1.45256634019e-14 AF=1)',sc)
    q=(SP/'stage9_q1_region.lib').read_text()
    q=q.replace('VTO=-2.0 BETA=0.0005138674991 LAMBDA=0.0151807278311','VTO=-1.5 BETA=0.0012 LAMBDA=0.008')
    q=re.sub(r'(?m)^\.model FET_5457_125_SELECTED (.*)\)$',r'.model FET_5457_125_SELECTED \1 KF=3.69295965777e-15 AF=1)',q)
    (SP/MODEL).write_text(sc+'\n'+q+'''
.model HB_3391A NPN(IS=12.03f XTI=3 EG=1.11 VAF=37.37 BF=427.8 NE=1.971 ISE=2.953p IKF=.1072 XTB=1.5 BR=4.379 NC=2 RC=1 CJC=5.777p MJC=.3199 VJC=.75 FC=.5 CJE=8.307p MJE=.384 VJE=.75 TR=701.7p TF=385.4p ITF=.17 VTF=3 XTF=8 RB=10)
.model HB_3707_NOISE NPN(IS=5.911f XTI=3 EG=1.11 VAF=62.37 BF=535.1 NE=1.311 ISE=5.911f IKF=13.31m XTB=1.5 BR=1.321 NC=2 RC=1.61 CJC=4.017p MJC=.3174 VJC=.75 FC=.5 CJE=4.973p MJE=.4146 VJE=.75 TR=4.708n TF=819.6p ITF=.35 VTF=4 XTF=7 RB=10 KF=1.45256634019e-14 AF=1)
.model HB_GE D(IS=100n N=1.1 RS=2 CJO=10p BV=50)
''')
def netlist(*,ratio=20,rotation=.5,output=.2,attack=1,release=0,bias=.15,dbu=-10,frequency=2000,gr=True,physical=True,secondary=27.5,rsec=3.,magnetic=True,advanced=True,all_buttons=False,meter_null=.5,meter_zero=.5,meter_tracking=1000,relay_load=False,selected=False,**kw):
    ser,sh=pad(rotation);amp=2*.775*math.sqrt(2)*10**(dbu/20)
    lines=['Hairball FET/RACK A v1.14 independent circuit',
    '.include '+MODEL,'.include stage5_devices.lib','.include '+((SEL_LIB if selected else LIB) if advanced else SRC),'.include cj_p12.lib','.include '+('m6_lossfit.lib' if magnetic else 'm6_nonlinear_native.lib'),
    '.options reltol=.0005 abstol=1e-12 vntol=1e-7 method=gear maxord=2','.temp 27',
    f'VIN SRC 0 SIN(0 {amp} {frequency}) AC 2','RGEN SRC INP 600']
    if physical:
        pk=math.sqrt(2)*secondary
        lines += [f'VAC1 MA1 0 DC {pk} SIN(0 {pk} 60 0 0 90)',f'VAC2 MA2 0 DC {-pk} SIN(0 {pk} 60 0 0 -90)',f'RW1 MA1 AC1 {rsec}',f'RW2 MA2 AC2 {rsec}','XPSU AC1 AC2 V30 VN10 0 HB_PSU']
    else:lines+=['VPLUS V30 0 29.97','VMINUS VN10 0 -10']
    if relay_load:lines+=['RRELAY V30 0 3840','D10 0 V30 D_1N914_CAND'] # powered relay, flyback diode
    lines += [f'XATT INP 0 PRI HB_TPAD params: RSER={ser} RSHUNT={sh}','XT1 PRI 0 SEC 0 T1_CJ_P12','XGR SEC CV GRN 0 HB_GR_CELL','XPRE GRN PAOUT V30 0 HB_PREAMP params: R8VAL=10k C7VAL=1u',
    f'R23A PAOUT WIPER {max(.01,250000*(1-output))}',f'R23B WIPER 0 {max(.01,250000*output)}',
    'XAMP WIPER COL EMIT EMITRET SLATE V30 0 HB_LINEAMP params: C10VAL=1u R30VAL=150k',
    'XT2 COL V30 BLUE 0 EMITRET EMIT SLATE 0 '+('T2_5002_M6_LOSSFIT' if magnetic else 'T2_5002_M6_CAND')+' params: REDDY=111290','RLOAD BLUE 0 600',
    'XLAD PAOUT A4 A8 A12 A20 B4 B8 B12 B20 QBIAS VN10 0 THRESH HB_RATIO',
    'XCONTROL SCIN RECT1 RECT2 V30 0 HB_CONTROLAMP',f'XDET RECT1 RECT2 THRESH QBIAS CV VN10 0 HB_DETECTOR params: ATT={attack} REL={release} BIAS={bias}',
    f'XMETER CV V30 VN10 0 HB_METER params: NULL={meter_null} ZERO={meter_zero} R44VAL={meter_tracking} RMETVAL=3900']
    for r in ([4,8,12,20] if all_buttons else [ratio]):
        lines.append(f'RSW_B{r} B{r} THRESH .01')
        if gr:lines.append(f'RSW_A{r} A{r} SCIN .01')
    if not gr:lines.append('RSCINPUT SCIN 0 .001')
    return '\n'.join(lines+['.end'])+'\n'
if __name__=='__main__':prepare()
