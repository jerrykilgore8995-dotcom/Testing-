"""Develop the original 125-216 nominal nodal model using exact linear Schur
elimination plus bounded iteration and a separate gain-control recovery state.
Never changes the original audio source files or physical reference netlist.
"""
from pathlib import Path
import re
P=Path(__file__).resolve().parents[1];out=P/'bounded_reva'
s=(P/'reduced_reva/reference_netlist.hpp').read_text()
names=re.search(r'\bnames\[N\]=\{([^}]+)\}',s)[1].replace('"','').split(',')
N=int(re.search(r'\bN=(\d+)',s)[1]);nn=int(re.search(r'\bNnode=(\d+)',s)[1])
dc=list(map(float,re.search(r'dcInitial\[N\]=\{([^}]+)\}',s)[1].split(',')))
lab={x:i for i,x in enumerate(names)};new=nn
newnames=names[:nn]+['XGR.CVAUDIO']+names[nn:]+['VAUDIOCV']
newdc=dc[:nn]+[dc[lab['CV']]]+dc[nn:]+[0.]
ds=[]
for k,a,p in re.findall(r'\{Kind::([A-Z]+),\{([^}]+)\},\{([^}]+)\}\}',s):
 ns=list(map(int,a.split(',')));label=[names[n] for n in ns];ns=[n+(n>=nn) for n in ns]
 if k in ('C','R') and label==['XGR.GATE','CV']:ns[1]=new
 if k=='E' and label[2]=='VC1FOLLOW':ns[3]=new
 ds.append((k,ns,p))
ds.append(('V',[new,lab['CV'],N+1],'0'))
arr=lambda vals:'{'+','.join(map(str,vals))+'}'
s=re.sub(r'\bN=\d+',f'N={N+2}',s,count=1)
s=re.sub(r'\bNnode=\d+',f'Nnode={nn+1}',s,count=1)
s=re.sub(r'\binputBranch=\d+',f'inputBranch={nn+1}',s,count=1)
s=re.sub(r'dcInitial\[N\]=\{[^}]+\}', 'dcInitial[N]='+arr(newdc),s)
s=re.sub(r'names\[N\]=\{[^}]+\}', 'names[N]='+arr(['"'+x+'"' for x in newnames]),s)
s=s[:s.index('static constexpr Device devices[]')]+'static constexpr Device devices[]={\n'+',\n'.join('{Kind::'+k+','+arr(a)+',{'+p+'}}' for k,a,p in ds)+'\n};\n'
s+=f'constexpr int c1Top={lab["XGR.C1I"]},c1Bottom={lab["XGR.C1B"]},c1SourceBranch={lab["VC1FOLLOW"]+1},audioCVBranch={N+1},audioCVNode={new},qbiasNode={lab["QBIAS"]},gateNode={lab["XGR.GATE"]};\n'
(out/'bounded_netlist.hpp').write_text(s)
h=(out/'optimized_solver_source.hpp').read_text()
i=h.index('#if defined(REVA_HAIRBALL_V114)');j=h.index('constexpr int ND',i)
h=h[:i]+'#include "bounded_netlist.hpp"\n'+h[j:]
h=h.replace('#include "q1_channel.hpp"','#include "../realtime/q1_channel.hpp"')
h=h.replace('int factorAge=4;', '''int factorAge=8;
 int c1Mode=2;
 double releaseFraction=0,releaseTau=.0563567,recoveryScale=1.,audioOffset=0,cvMean=0.;
 bool offsetReady=false;''')
# C1 on for mode 0/2/3, effective open in reference-only mode 1.
h=h.replace('const double g=p[1]>0?(pattern?1:ctrlG[int(p[1])]):1/p[0];scalar<U>(a,b,v*g,g);break;', 'const double g=(a==c1Top&&b==c1Bottom&&c1Mode==1)?1e-15:(p[1]>0?(pattern?1:ctrlG[int(p[1])]):1/p[0]);scalar<U>(a,b,v*g,g);break;')
h=h.replace('double q=p[0]*(v+p[1]*v*v+p[2]*v*v*v),g=p[0]*(1+2*p[1]*v+3*p[2]*v*v);','double cap=(a==c1Top&&b==c1Bottom&&c1Mode==1)?1e-15:p[0];double q=cap*(v+p[1]*v*v+p[2]*v*v*v),g=cap*(1+2*p[1]*v+3*p[2]*v*v);')
h=h.replace('if(d.kind==Kind::V)err-=(c==inputBranch?input:p[0]);','if(d.kind==Kind::V)err-=(c==inputBranch?input:(c==audioCVBranch?audioOffset:p[0]));')
h=h.replace('if(d.kind==Kind::E){err-=p[0]*V(e,f);mat<U>(c,e,-p[0]);mat<U>(c,f,p[0]);}', 'if(d.kind==Kind::E){double gain=c==c1SourceBranch?(pattern||c1Mode>=2?1.:0.):p[0];err-=gain*V(e,f);mat<U>(c,e,-gain);mat<U>(c,f,gain);}')
h=h.replace('ctrlG[7]=1/std::max(.001,5e6*release);ctrlG[8]=1/std::max(.001,5e6*(1-release));','ctrlG[7]=1/std::max(.001,5e6*release);ctrlG[8]=1/std::max(.001,5e6*(1-release));\n   releaseFraction=release;const double rem=5e6*(1-release);releaseTau=.22e-6*(5e6*release+rem*270000/(rem+270000));')
# Reset independent recovery state off the audio thread after control initializations.
h=h.replace('q1=qNow;iPrev={};last=last2=x;dc=false;age=0;', 'q1=qNow;iPrev={};last=last2=x;dc=false;age=0;audioOffset=0;cvMean=x[cvNode]-x[qbiasNode];offsetReady=true;')
# Bounded realtime solve, no adaptive substep loops. Retain explicit failure count.
start=h.index('   if(!solve(input,20)){',h.index(' double process(double input)'))
end=h.index('   last2=last;last=prev;commit();return x[outNode];',start)
h=h[:start]+'''   if(!solve(input,6)){
      ++retries;x=prev;age=0;
      if(!solve(input,8,false)){
         x=prev;age=0;++failures;last2=last;last=x;return x[outNode];
      }
   }
'''+h[end:]
# Apply optional independent audio CV offset only in experimental mode 3.
# The physical state remains raw CV, offset derives from the low-passed control
# decline and vanishes when the state settles. Calibrate scale only in test.
h=h.replace('   const double oldInput=prevInput,oldPhase=mainsPhase;', '''   const double oldInput=prevInput,oldPhase=mainsPhase;
   if(c1Mode==3&&recoveryScale<1.){
      const double raw=x[cvNode]-x[qbiasNode];
      if(!offsetReady){cvMean=raw;offsetReady=true;}
      const double old=cvMean;
      cvMean+=(raw-cvMean)*std::min(1.,1./(.0025*rate));
      const double change=cvMean-old;
      const double decay=std::min(1.,1./(rate*releaseTau*recoveryScale));
      audioOffset+=-decay*audioOffset+(1./recoveryScale-1.)*change;
      if(change>1e-8)audioOffset+=std::min(-audioOffset,change);
      audioOffset=std::clamp(audioOffset,-std::max(0.,raw),0.);
   }else audioOffset=0.;
''')
h=h.replace(' double cv()const{return x[cvNode];}', ''' void setC1Mode(int m){c1Mode=m;audioOffset=0;offsetReady=false;age=0;staticValid=false;}
 void setRecoveryScale(double s){recoveryScale=std::clamp(s,.4,1.);}
 void changeRate(double sr){rate=sr;alpha=2*sr;age=0;staticValid=false;prevD=prevD2=cor=pwr=0;last=last2=x;}
 double cv()const{return x[cvNode];}
 double gate()const{return x[gateNode];}
 double audioControl()const{return x[audioCVNode];}
 double controlOffset()const{return audioOffset;}''')
(out/'bounded_solver.hpp').write_text(h)
print('bounded original circuit',N+2,'unknowns',len(ds),'devices; static elimination retained; 14 iteration maximum')
