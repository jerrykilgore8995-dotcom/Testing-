"""Split the original 125–216 model at CV and SCIN. The physical nonlinear
audio subcircuit, load, transformers and C1 are retained. Replace only the
control amplifier by its measured port load and C1-open timing law."""
from pathlib import Path
import re
P=Path(__file__).resolve().parents[1];O=P/'bounded_reva'
s=(P/'reduced_reva/original_netlist.hpp').read_text()
names=re.search(r'names\[N\]=\{([^}]+)\}',s)[1].replace('"','').split(',')
dc=list(map(float,re.search(r'dcInitial\[N\]=\{([^}]+)\}',s)[1].split(',')))
nnode=int(re.search(r'Nnode=(\d+)',s)[1]);lab={x:i for i,x in enumerate(names)}
keepnodes=[i for i in range(83) if i!=20]+[lab[x] for x in ['SCIN','XCONTROL.C17I','XCONTROL.B7','QBIAS']]
keepbranches=list(range(nnode,len(names)))
keeps=set(keepnodes+keepbranches);mapn={i:j for j,i in enumerate(keepnodes)}
c1drive=len(keepnodes);nn=c1drive+1
mapn.update({i:j+nn for j,i in enumerate(keepbranches)})
newnames=[names[i] for i in keepnodes]+['XGR.C1DRIVE']+[names[i] for i in keepbranches]+['VC1FOLLOW','VCVDSP','VQBIAS']
newdc=[dc[i] for i in keepnodes]+[dc[lab['GRN']]]+[dc[i] for i in keepbranches]+[0,0,0]
N=len(newnames);srcC1=N-3;srcCV=N-2;srcQB=N-1
ds=[]
for k,a,p in re.findall(r'\{Kind::([A-Z]+),\{([^}]+)\},\{([^}]+)\}\}',s):
 ns=list(map(int,a.split(',')));nms=[names[i] for i in ns]
 if not all(i in keeps for i in ns):continue
 if 'XCONTROL.B7' in nms and not ('XCONTROL.C17I' in nms):continue
 nn2=[mapn[i] for i in ns]
 if k=='R' and nms==['GRN','XGR.C1I']:nn2[0]=c1drive
 ds.append((k,nn2,p))
# Actual measured SCIN AC load: 78.25k in parallel with 20.3 pF,
# with original physical coupling C17 and its ESR preserved.
ds.extend([('R',[mapn[lab['XCONTROL.B7']],0],'78250.3,0'),('C',[mapn[lab['XCONTROL.B7']],0],'20.3e-12'),
 ('V',[mapn[lab['CV']],0,srcCV],str(dc[lab['QBIAS']])),
 ('V',[mapn[lab['QBIAS']],0,srcQB],str(dc[lab['QBIAS']])),
 ('E',[c1drive,mapn[lab['GRN']],srcC1,mapn[lab['CV']],mapn[lab['QBIAS']]],'1')])
arr=lambda x:'{'+','.join(map(str,x))+'}'
s=re.sub(r'\bN=\d+',f'N={N}',s,count=1);s=re.sub(r'Nnode=\d+',f'Nnode={nn}',s,count=1)
for k,i in [('outNode',lab['BLUE']),('cvNode',lab['CV']),('inputBranch',lab['VIN'])]:s=re.sub(r'\b'+k+r'=\d+',f'{k}={mapn[i]}',s,count=1)
s=re.sub(r'dcInitial\[N\]=\{[^}]+\}', 'dcInitial[N]='+arr(newdc),s)
s=re.sub(r'names\[N\]=\{[^}]+\}', 'names[N]='+arr(['"'+x+'"' for x in newnames]),s)
s=s[:s.index('static constexpr Device devices[]')]+'static constexpr Device devices[]={\n'+',\n'.join('{Kind::'+k+','+arr(a)+',{'+p+'}}' for k,a,p in ds)+'\n};\n'
s+=f'constexpr int cvSourceBranch={srcCV},qbiasNode={mapn[lab["QBIAS"]]},gateNode={mapn[lab["XGR.GATE"]]},secondaryNode={mapn[lab["SEC"]]},preampNode={mapn[lab["PAOUT"]]},inputNode={mapn[lab["INP"]]};\n'
(O/'audio_reduced_netlist.hpp').write_text(s)
h=(O/'optimized_solver_source.hpp').read_text()
i=h.index('#if defined(REVA_HAIRBALL_V114)');j=h.index('constexpr int ND',i)
h=h[:i]+'#include "audio_reduced_netlist.hpp"\n'+h[j:]
h=h.replace('#include "q1_channel.hpp"','#include "../realtime/q1_channel.hpp"')
h=h.replace('class Solver {','class AudioSolver {').replace('explicit Solver(double sr)','explicit AudioSolver(double sr)')
h=h.replace('int factorAge=4;','int factorAge=12;double controlVoltage=-2.00480433477;')
h=h.replace('if(d.kind==Kind::V)err-=(c==inputBranch?input:p[0]);','if(d.kind==Kind::V)err-=(c==inputBranch?input:c==cvSourceBranch?controlVoltage:p[0]);')
# Bias fixed in DC source, no nonphysical output waveshaping. Timing supplied by
# a separate state, so changing control voltage never triggers a refactor.
h=h.replace(' double cv()const{return x[cvNode];}',''' void setAudioFactorAge(int n){factorAge=std::max(1,n);age=0;}
 void setDriveVoltage(double v){controlVoltage=std::clamp(v,-3.,4.);}
 void changeRate(double sr){rate=sr;alpha=2*sr;age=0;staticValid=false;prevD=prevD2=cor=pwr=0;last=last2=x;}
 double cv()const{return x[cvNode];}
 double gate()const{return x[gateNode];}
 double preamp()const{return x[preampNode];}
 double secondary()const{return x[secondaryNode];}''')
start=h.index('   if(!solve(input,20)){',h.index(' double process(double input)'))
end=h.index('   last2=last;last=prev;commit();return x[outNode];',start)
h=h[:start]+'''   if(!solve(input,6)){
     ++retries;x=prev;age=0;
     if(!solve(input,20,true)){x=prev;age=0;++failures;last2=last;last=x;return x[outNode];}
   }
'''+h[end:]
h=h.replace('if(robust?maxv<5e-7:', 'if((robust&&dc)?maxv<5e-7:')
(O/'audio_reduced_solver.hpp').write_text(h)
print('Reduced from 158 unknowns, 226 devices to',N,'unknowns,',len(ds),'devices.')
