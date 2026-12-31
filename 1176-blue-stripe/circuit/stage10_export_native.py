"""Flatten the actual SPICE circuit into C++ MNA device records (no transfer fitting).
Export fixed-control, nominal-rail stage 10 reference. Output load as circuit.
"""
import os,sys,re,json,math
from pathlib import Path
from build_closed_loop import netlist,SP,P
from ngspice_runner import Spice
from scipy.optimize import brentq
import numpy as np
os.chdir(SP)
board=sys.argv[1] if len(sys.argv)>1 else 'factory_125'
ratio=int(sys.argv[2]) if len(sys.argv)>2 else 4
physical=('physical' in sys.argv[3:]); runtime=('runtime' in sys.argv[3:])
selected='selected-fd333-upper' in sys.argv[3:]
hairball=board=='hairball_v114'
if hairball:
    from hairball_revA_circuit import netlist as hb_netlist, prepare as hb_prepare
    hb_selected='selected-hb' in sys.argv[3:]
    hb_prepare(hb_selected)
    hb_cal=json.loads((P/'results'/'hairball_revA_loaded'/'qbias.json').read_text())
    hb_setup=json.loads((P/'results'/'hairball_revA_loaded'/'setup_0_1.json').read_text())['kw']
    if hb_selected:hb_setup.update(meter_null=.435188293,meter_zero=.700596749,meter_tracking=441.893846)
    assert physical and runtime, 'Hairball export uses complete loaded physical circuit'
if selected:
    if board!='factory_125' or physical or 'esr' not in sys.argv[3:]:
        raise ValueError('Selected diagnostic profile is factory_125 nominal rails ESR only')
    from factory125_candidate_profile import prepare,candidate_netlist
    prepare()
    candidate=next(x for x in json.loads((P/'results'/'factory125_discharge_sweep_selected.json').read_text()) if x.get('case')=='selected_5457_leak_3na')
r=json.loads((P/'results'/f'stage9_full_exact_{ratio}.json').read_text())
if hairball:r.update(rotation=hb_setup['rotation'],output_rotation=hb_setup['output'])
if board=='factory_125':
    cal=json.loads((P/'results'/'factory125_qbias.json').read_text())
    r.update(rotation=cal['input_rotation'],output_rotation=cal['output_rotation'])
components='esr' if 'esr' in sys.argv[3:] else True
def source(b,dbu=-100,gr=True):
    make=candidate_netlist if selected else netlist
    if hairball:
        n=hb_netlist(**(hb_setup|dict(ratio=ratio,gr=gr,bias=b,dbu=dbu,physical=True,relay_load=True,attack=1,release=0,selected=hb_selected)))
    else:n=make(ratio=ratio,rotation=r['rotation'],output=r['output_rotation'],bias=b,dbu=dbu,gr=gr,attack=1,release=0,components=components,psu=physical,native_magnetic=True,fet_profile='onsemi_region',ratio_board=board)
    if runtime and gr:
        contacts=[]
        for k in (4,8,12,20):
            if k!=ratio:contacts += [f'RSW_A{k} A{k} SCIN 1e15',f'RSW_B{k} B{k} THRESH 1e15']
        n=n.replace('.end\n','\n'.join(contacts+['RSCINPUT SCIN 0 1e15','.end'])+'\n')
    return n
s=Spice();bench=SP/'stage10_native_ref.cir'
def gain(b):
    bench.write_text(source(b,gr=False));s.source(bench);s.cmd('ac lin 1 1000 1000');return 20*np.log10(abs(s.vec('v(blue)')[0]))
bias=hb_cal['bias'] if hairball else json.loads((P/'results'/('factory125_qbias.json' if board=='factory_125' else 'reva_qbias.json')).read_text())['bias']
if selected:bias=candidate['calibration_bias']
bench.write_text(source(bias));s.source(bench);s.cmd('op')
def lines(t):return [re.sub(r'\s+',' ',x.strip()) for x in re.sub(r'\n\s*\+\s*',' ',t).splitlines() if x.strip() and not x.lstrip().startswith('*')]
def num(s):
    m=re.fullmatch(r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[-+]?\d+)?)(meg|[fpnumkg])?',s.lower())
    if not m:raise ValueError(s)
    return float(m[1])*{None:1,'f':1e-15,'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'meg':1e6,'g':1e9}[m[2]]
lib={};models={}
def params(s):return {k.upper():num(v) for k,v in re.findall(r'(\w+)\s*=\s*([-+.\d]+(?:e[-+]?\d+)?(?:meg|[fpnumkg])?)',s,re.I)}
for f in re.findall(r'^\.include (\S+)',bench.read_text(),re.M):
    sub=None
    for l in lines((SP/f).read_text()):
        if l.startswith('.subckt'):
            a=l.split(' params:');p=a[0].split();sub=p[1].upper();lib[sub]=(p[2:],params(a[1]) if len(a)>1 else {},[])
        elif l.startswith('.ends'):sub=None
        elif l.startswith('.model'):
            m=re.match(r'\.model (\S+) (\w+)\((.*)\)',l,re.I)
            if m:models[m[1].upper()]=params(m[3])
        elif sub:lib[sub][2].append(l)
nodes={'0':0};branch={};dev=[];pwl=[];internal={};noise_cards={}
def node(s):return nodes.setdefault(s,len(nodes))
def add(kind,ns,v=(),ident=''):
    dev.append((kind,ns,list(v),ident))
def val(s,par):
    if s.startswith('{'):
        q=re.sub(r'(?<![A-Z0-9_])([0-9.]+(?:E[-+]?\d+)?)(MEG|[FPNUMKG])\b',lambda m:str(num(m.group(0))),s[1:-1].upper())
        return float(eval(q,{'__builtins__':{},'MAX':max},par))
    return num(s)
def flatten(seq,prefix='',ports={},par={}):
    def n(x):
        x=x.upper()
        return node(ports.get(x,'0' if x=='0' else prefix+x))
    def intrinsic(name,terminal,z,r):
        if r:
            a=node(name+'#'+z);internal[a]=terminal;add('R',[terminal,a],[r]);return a
        return terminal
    for l in seq:
        if l.startswith('.') or not l:continue
        p=l.split();name=prefix+p[0].upper();kind=name[len(prefix)]
        if kind=='X':
            k=p.index('params:') if 'params:' in p else len(p)
            sub=p[k-1].upper()
            ports2,pa,body=lib[sub]
            flatten(body,name+'.',{k.upper():(n(v),list(nodes.keys()))[1][n(v)] for k,v in zip(ports2,p[1:k-1])},pa|params(' '.join(p[k+1:])))
        elif kind=='R':
            var={'XATT.R1A':1,'XATT.R1B':2,'R23A':3,'R23B':4,'XDET.R55A':5,'XDET.R55B':6,'XDET.R56A':7,'XDET.R56B':8,'RSCINPUT':17}
            if hairball:var.update({'XATT.R1C':18,'XDET.R59':19,'XDET.R54':20})
            if len(p)>4 and p[4].upper() in models:noise_cards[name]=models[p[4].upper()]
            for j,rr in enumerate((4,8,12,20)):
                var[f'RSW_A{rr}']=9+j;var[f'RSW_B{rr}']=13+j
            add('R',[n(p[1]),n(p[2])],[val(p[3],par),var.get(name,0) if runtime else 0],name)
        elif kind=='C':
            if p[3].startswith("Q="):
                match=re.search(r"Q='([^']+)'",l);a=re.findall(r'((?:\d+(?:\.\d*)?|\.\d+)(?:e[-+]?\d+)?)\*',match[1]);assert len(a)==3,(l,a)
                add('CQ',[n(p[1]),n(p[2])],list(map(float,a)),name)
            else:add('C',[n(p[1]),n(p[2])],[val(p[3],par)],name)
        elif kind=='B':
            if name in ('XDET.BL2','XDET.BL3'):
                # Exact smooth reverse leakage term from the candidate SPICE branch.
                m=re.search(r'I=([0-9.e+-]+)\*\(1\+tanh\(\(v\([^)]*\)-([0-9.]+)\)/([0-9.]+)\)\)',l,re.I)
                if not m:raise ValueError(l)
                add('REVLEAK',[n(p[1]),n(p[2])],list(map(float,m.groups())),name)
            elif '_VC' in name:
                m=re.search(r'/([\d.e+-]+)\*\(1/\(1-([\d.e+-]+)\*abs',l)
                add('RV',[n(p[1]),n(p[2])],list(map(float,m.groups())),name)
            elif name.endswith('BMAG'):
                a=n('FLUX')
                if hairball and 'abs(V(FLUX)' in l:
                    base=float(re.search(r'I\s*=\s*([\d.e+-]+)\*V\(FLUX\)',l,re.I)[1])
                    terms=[tuple(map(float,z)) for z in re.findall(r'\(([\d.e+-]+)\)\*\(V\(FLUX\)\+\(abs\(V\(FLUX\)-([\d.e+-]+)\)',l,re.I)]
                    assert len(terms)>100
                    knots=[-terms[-1][1]*2]+[-t[1] for t in reversed(terms)]+[0]+[t[1] for t in terms]+[terms[-1][1]*2]
                    def law(x):return base*x+sum(k*(x+(abs(x-b)-abs(x+b))/2) for k,b in terms)
                    idx=len(pwl);pwl.extend((x,law(x)) for x in knots);add('PWL',[n(p[1]),n(p[2]),a],[idx,len(knots)],name)
                elif 'pwl' in l.lower():
                    xy=list(map(float,re.search(r'pwl\(v\(FLUX\),\s*(.*)\)',l,re.I)[1].split(',')));idx=len(pwl);pwl.extend(zip(xy[::2],xy[1::2]));add('PWL',[n(p[1]),n(p[2]),a],[idx,len(xy)//2],name)
                else:
                    m=re.search(r'V\(FLUX\)/([\d.e+-]+)\+([\d.e+-]+)\*',l,re.I)
                    add('MAG',[n(p[1]),n(p[2]),a],list(map(float,m.groups())),name)
            elif hairball and re.search(r'\.BPLAY\d+$',name):
                r=float(re.search(r'-([\d.e+-]+),0\)',l)[1])
                add('PLAY',[n(p[1]),n(p[2]),n('FLUX'),n(p[2])],[r,1e6],name)
            elif hairball and re.search(r'\.BSTOP\d+$',name):
                k=float(re.search(r'I=([\d.e+-]+)\*',l)[1])
                add('G',[n(p[1]),n(p[2]),n('FLUX'),n('PLAY'+name.split('BSTOP')[-1])],[k],name)
            elif hairball and name.endswith('.BEX'):
                k=float(re.search(r'I=([\d.e+-]+)\*',l)[1]);add('EXLOSS',[n(p[1]),n(p[2])],[k,1e-6],name)
            else:raise ValueError(l)
        elif kind in ('V','L','E'):
            # Branch IDs allocated after nodes for MNA.
            branch[name]=len(branch)
            ns=[n(p[1]),n(p[2]),'@'+name]
            if kind=='E':ns += [n(p[3]),n(p[4])];value=val(p[5],par)
            elif name=='VIN':value=0
            elif name in ('VAC1','VAC2'):value=val(p[4],par);kind='ACV'
            else:value=val(p[3],par)
            add(kind,ns,[value],name)
        elif kind=='F':add('F',[n(p[1]),n(p[2]),'@'+prefix+p[3].upper()],[val(p[4],par)],name)
        elif kind=='G':add('G',[n(p[1]),n(p[2]),n(p[3]),n(p[4])],[val(p[5],par)],name)
        elif kind=='J':
            m=models[p[4].upper()]; noise_cards[name]=m; d,g,ss=map(n,p[1:4]);d=intrinsic(name,d,'D',m.get('RD',0));ss=intrinsic(name,ss,'S',m.get('RS',0))
            add('J',[d,g,ss],[m.get(k,df) for k,df in [('VTO',-2),('BETA',1e-4),('LAMBDA',0),('IS',1e-14),('N',1),('CGS',0),('CGD',0),('PB',1),('M',.5),('FC',.5)]],name)
        elif kind=='Q':
            m=models[p[4].upper()];noise_cards[name]=m;c,b,e=map(n,p[1:4]);c=intrinsic(name,c,'C',m.get('RC',0));b=intrinsic(name,b,'B',m.get('RB',0));e=intrinsic(name,e,'E',m.get('RE',0))
            add('Q',[c,b,e],[((m.get(k,df) or df) if k in ('IKF','IKR','VAF','VAR') else m.get(k,df)) for k,df in [('IS',1e-16),('BF',100),('BR',1),('VAF',1e30),('VAR',1e30),('IKF',1e30),('IKR',1e30),('NF',1),('NR',1),('ISE',0),('ISC',0),('NE',1.5),('NC',2),('CJE',0),('VJE',.75),('MJE',.33),('CJC',0),('VJC',.75),('MJC',.33),('FC',.5),('TF',0),('TR',0),('ITF',0),('VTF',0),('XTF',0)]],name)
        elif kind=='D':
            m=models[p[3].upper()];a,b=map(n,p[1:3]);a=intrinsic(name,a,'A',m.get('RS',0))
            add('D',[a,b],[m.get(k,df) for k,df in [('IS',1e-14),('N',1),('CJO',0),('VJ',1),('M',.5),('FC',.5),('TT',0),('BV',1e30),('IBV',1e-3)]],name)
        else:raise ValueError(l)
flatten(lines(bench.read_text())[1:])
N=len(nodes)+len(branch)
def ix(x):return len(nodes)+branch[x[1:]] if isinstance(x,str) else x
def initial(name):
    if name=='0':return 0
    if '#' in name:name=name.split('#')[0]+{'D':'#drain','S':'#source','C':'#collector','B':'#base','E':'#emitter','A':'#internal'}[name[-1]]
    try:return float(s.vec('v('+name.lower()+')')[0])
    except ValueError:return 0
x=[initial(n) for n in nodes]
for a,terminal in internal.items():x[a]=x[terminal]
for b in branch:
    parts=b.lower().split('.'); key=(parts[-1][0]+'.'+b.lower()) if len(parts)>1 else b.lower()
    try:x.append(float(s.vec(key+'#branch')[0]))
    except ValueError:x.append(0)
def ar(a):return '{'+','.join(f'{v:.17g}' if isinstance(v,(int,float,np.float64)) else str(v) for v in a)+'}'
header=P/'realtime'/('netlist_hairball_v114.hpp' if hairball else 'netlist_factory125_selected_fd333.hpp' if selected else 'netlist_generated.hpp')
header.write_text('// stage 10 generated from '+board+(' selected C22/R54/R56 and meter trims' if hairball and hb_selected else '')+(' selected FD333 upper-bound leakage experimental' if selected else '')+' passive='+str(components)+' ratio '+str(ratio)+(' physical rails' if physical else ' nominal rails')+'\n'+f'constexpr bool runtimeControls={str(runtime).lower()}; constexpr double initialInput={r["rotation"]:.17g},initialOutput={r["output_rotation"]:.17g}; constexpr int initialRatio={ratio}; constexpr int N={N}; constexpr int Nnode={len(nodes)}; constexpr int outNode={nodes["BLUE"]}; constexpr int cvNode={nodes["CV"]}; constexpr int inputBranch={len(nodes)+branch["VIN"]};\n'+
    (f'constexpr int gateNode={nodes["XGR.GATE"]},inputNode={nodes["INP"]},meterPlusNode={nodes["XMETER.MP"]},meterMinusNode={nodes["XMETER.MN"]},detNode={nodes["XDET.DET"]},attackWiperNode={nodes["XDET.ATW"]}; constexpr double calibratedBias={bias:.17g},releaseTrack={4.7e6 if hb_selected else 5e6:.17g},attackShunt={1140. if hb_selected else 1200.:.17g};\n' if hairball else '')+'static const double dcInitial[N]='+ar(x)+';\nstatic const char* names[N]={'+','.join('"'+n+'"' for n in [*nodes,*branch])+'};\nstatic const double curve[][2]={'+','.join(ar(v) for v in pwl)+'};\n'+
    'static constexpr Device devices[]={\n'+',\n'.join('{Kind::'+k+','+ar([ix(a) for a in ns])+','+ar(v)+'}' for k,ns,v,name in dev)+'\n};\n')
if hairball:
    from scipy.optimize import nnls
    fc=np.array([5.,20.,80.,320.,1280.,5120.,20480.])
    f=np.geomspace(20.,20000.,512)
    response=(2*fc[None,:]/np.pi)/(fc[None,:]**2+f[:,None]**2)
    def nc(name):
        m=noise_cards.get(name,{})
        k,a,e=[m.get(key,d) for key,d in [('KF',0),('AF',1),('EF',1)]]
        w=np.sqrt(nnls(response*f[:,None]**e,np.ones(len(f)))[0]) if k else np.zeros(len(fc))
        return [k,a,e,*w]
    with header.open('a') as fd:
        fd.write('static constexpr double noiseCorners[]='+ar(fc.tolist())+';\n')
        fd.write('static constexpr double noiseCards[][10]={'+','.join(ar(nc(name)) for kind,ns,v,name in dev)+'};\n')
print('export',N,'unknowns',len(dev),'devices',len(pwl),'PWL points','bias',bias)
if 'no-reference' in sys.argv[3:]:sys.exit(0)
# Native SPICE steady reference for matching fixed controls.
bench.write_text(source(bias,-18));s.source(bench);s.cmd('tran 2u .2 0 2u')
t=s.vec('time');v=s.vec('v(blue)');c=s.vec('v(cv)');np.savetxt(P/'results'/('stage10_native_spice_physical_r'+str(ratio)+('_runtime' if runtime else '')+'.csv' if physical else 'stage10_native_spice_nominal_r'+str(ratio)+'.csv'),np.column_stack([t[::10],v[::10],c[::10]]),delimiter=',',header='time_s,output_V,cv_V',comments='')
