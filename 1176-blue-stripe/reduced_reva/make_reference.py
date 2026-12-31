"""Build an independent three-mode instrument from the original Rev A nodal
netlist. Connected and open are references; compensated is experimental.
The series E source is zero volts for reference modes. In hybrid mode it
carries CV-QBIAS while preserving C1's AC feedback and drain loading.
No original file is changed.
"""
from pathlib import Path
import re,json
P=Path(__file__).resolve().parents[1];out=P/'reduced_reva'
s=(out/'original_netlist.hpp').read_text()
names=re.search(r'static const char\* names\[N\]=\{([^}]+)\}',s)[1].replace('"','').split(',')
nnode=int(re.search(r'Nnode=(\d+)',s)[1]);N=int(re.search(r'\bN=(\d+)',s)[1]);new=nnode
dc=list(map(float,re.search(r'dcInitial\[N\]=\{([^}]+)\}',s)[1].split(',')))
lab={x:i for i,x in enumerate(names)}
newname=names[:nnode]+['XGR.C1DRIVE']+names[nnode:]+['VC1FOLLOW']
newdc=dc[:nnode]+[dc[lab['GRN']]]+dc[nnode:]+[0.]
ds=[]
for k,ns,ps in re.findall(r'\{Kind::([A-Z]+),\{([^}]+)\},\{([^}]+)\}\}',s):
 a=list(map(int,ns.split(',')));p=ps.split(',')
 name=[names[i] for i in a]
 a=[i+(i>=nnode) for i in a]
 if k=='R' and name==['GRN','XGR.C1I']:a[0]=new
 ds.append((k,a,p))
ds.append(('E',[new,lab['GRN'],N+1,lab['CV'],lab['QBIAS']],['0']))
# Keep all original branches and all component values exactly.
arr=lambda x:'{'+','.join(str(v) for v in x)+'}'
s=re.sub(r'\bN=\d+',f'N={N+2}',s,count=1)
s=re.sub(r'\bNnode=\d+',f'Nnode={nnode+1}',s,count=1)
s=re.sub(r'\binputBranch=\d+',f'inputBranch={nnode+1}',s,count=1)
s=re.sub(r'dcInitial\[N\]=\{[^}]+\}', 'dcInitial[N]='+arr(newdc),s)
s=re.sub(r'names\[N\]=\{[^}]+\}', 'names[N]='+arr(['"'+x+'"' for x in newname]),s)
s=s[:s.index('static constexpr Device devices[]')]+'static constexpr Device devices[]={\n'+',\n'.join('{Kind::'+k+','+arr(a)+','+arr(p)+'}' for k,a,p in ds)+'\n};\n'
s+='constexpr int c1Top='+str(lab['XGR.C1I'])+',c1Bottom='+str(lab['XGR.C1B'])+',c1Drive='+str(new)+',c1SourceBranch='+str(N+1)+';\n'
(out/'reference_netlist.hpp').write_text(s)
h=(out/'original_solver.hpp').read_text()
h=h.replace('#include "q1_channel.hpp"','#include "../realtime/q1_channel.hpp"')
# Replace original includes entirely with this independent netlist.
i=h.index('#if defined(REVA_HAIRBALL_V114)');j=h.index('constexpr int ND',i)
h=h[:i]+'#include "reference_netlist.hpp"\n'+h[j:]
h=h.replace('int iterations=0,failures=0,retries=0;', 'int iterations=0,failures=0,retries=0;int c1Mode=0;')
h=h.replace('case Kind::R:{const double g=', '''case Kind::R:{const double g=(a==c1Top&&b==c1Bottom&&c1Mode==1)?1e-15:''')
h=h.replace('case Kind::C:case Kind::CQ:{double q=p[0]*', '''case Kind::C:case Kind::CQ:{double cap=(a==c1Top&&b==c1Bottom&&c1Mode==1)?1e-15:p[0];double q=cap*''')
h=h.replace(',g=p[0]*(1+2*p[1]*v+3*p[2]*v*v)',',g=cap*(1+2*p[1]*v+3*p[2]*v*v)')
h=h.replace('if(d.kind==Kind::E){err-=p[0]*V(e,f);mat<U>(c,e,-p[0]);mat<U>(c,f,p[0]);}', '''if(d.kind==Kind::E){double gain=(c==c1SourceBranch)?(pattern?1.:(c1Mode==2?1.:0.)):p[0];err-=gain*V(e,f);mat<U>(c,e,-gain);mat<U>(c,f,gain);}''')
h=h.replace('double cv()const{return x[cvNode];}', '''void setC1Mode(int m){c1Mode=m;age=0;}
 void changeRate(double sr){rate=sr;alpha=2*sr;age=0;prevD=prevD2=cor=pwr=0;last=last2=x;}
 double cv()const{return x[cvNode];}''')
(out/'reference_solver.hpp').write_text(h)
print('exported',N+2,'unknowns',len(ds),'devices; connected / open / compensated')
