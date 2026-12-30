#include "native_mna.hpp"
#include <iostream>
#include <iomanip>
#include <cmath>
#include <memory>
#include <array>
#include <algorithm>
#include <cstdlib>
using namespace std;
using native1176::Solver;
constexpr double sr=88200., pi=3.14159265358979323846;
double peak(double db){return .775*sqrt(2.)*pow(10.,db/20);}
double db(double amp){return 20*log10(max(1e-15,amp)/peak(0));}
struct IQ{double s=0,c=0;int n=0;void add(double v,double ph){s+=v*sin(ph);c+=v*cos(ph);n++;}double amp()const{return n?2*hypot(s,c)/n:0;}};
struct C{int r; double rel,i,o,g=2*peak(-10);};
struct M{double in,out,cell,thd,drift,cvpp;int fail;double sec;};
M measure(C c,bool gr,double source,double minsec){
 Solver m(sr);if(!m.initializeControls(c.i,c.o,1,c.rel,c.r,gr,false))throw runtime_error("DC init");
 const int block=sr*.5;double prevout=-1e6,prevcell=-1e6;int good=0;
 M result{};
 for(int n=0;n<50;n++){
 IQ x,y,s,g;array<IQ,21> h{};double cvmin=1e6,cvmax=-1e6;
 for(int k=0;k<block;k++){double ph=2*pi*20*(k/sr);double v=m.process(source*sin(ph));x.add(m.nodeVoltage(2),ph);y.add(v,ph);s.add(m.nodeVoltage(24),ph);g.add(m.nodeVoltage(33),ph);for(int j=2;j<=20;j++)h[j].add(v,j*ph);cvmin=min(cvmin,m.cv());cvmax=max(cvmax,m.cv());}
 double th=0;for(int j=2;j<=20;j++)th+=pow(h[j].amp(),2);
 double cv=db(g.amp())-db(s.amp()),o=db(y.amp());
 result={db(x.amp()),o,cv,100*sqrt(th)/max(1e-15,y.amp()),o-prevout,cvmax-cvmin,m.fails(),(n+1)*.5};
 if(abs(o-prevout)<.015&&abs(cv-prevcell)<.015)good++;else good=0;
 if(result.sec>=minsec&&good>=2)break;
 prevout=o;prevcell=cv;
 }
 return result;
}
double genfit(C &c){auto m=measure(c,false,c.g,1.);c.g*=pow(10.,(-10-m.in)/20);return c.g;}
struct P{double gr;M on,off;};
P probe(C& c){genfit(c);auto a=measure(c,true,c.g,c.rel>.5?10.:2.);if(abs(a.in+10)>.04){c.g*=pow(10.,(-10-a.in)/20);a=measure(c,true,c.g,c.rel>.5?10.:2.);}auto b=measure(c,false,c.g,1.);return {b.cell-a.cell,a,b};}
int main(int argc,char**argv){
 int r=atoi(argv[1]);double rel=atof(argv[2]);double target=r==4?3:1;
 double start=r==4?.56:r==8?.565:r==12?.575:.606;C c{r,rel,start,.22};
 double lo=.40,hi=.76,prev_i=0,prev_gr=0;int fail=0;
 P p{};
 for(int j=0;j<9;j++){
 p=probe(c);fail+=p.on.fail+p.off.fail;
 cerr<<"CAL,"<<r<<","<<rel<<","<<c.i<<",GR="<<p.gr<<",sec="<<p.on.sec<<",in="<<p.on.in<<",failed="<<p.on.fail+p.off.fail<<endl;
 if(abs(p.gr-target)<.035)break;
 if(p.gr<target)lo=c.i;else hi=c.i;
 double slope=j?(p.gr-prev_gr)/(c.i-prev_i):50.;
 double n=c.i+(target-p.gr)/max(15.,slope);
 if(!(n>lo&&n<hi))n=(lo+hi)/2;
 prev_i=c.i;prev_gr=p.gr;c.i=n;
 }
 // Output correction from measured reference. Adjust monitor output only.
 for(int j=0;j<4;j++){p=probe(c);fail+=p.on.fail+p.off.fail;if(abs(p.on.out-10)<.05)break;c.o=clamp(c.o*pow(10.,(10-p.on.out)/20),.01,.99);}
 auto a=p.on;auto b=measure(c,true,10*c.g,c.rel>.5?10.:2.);double d=b.out-a.out,e=r==12?1.66:20./r;
 bool valid=abs(p.gr-target)<.12&&abs(a.in+10)<.1&&abs(b.in-10)<.15&&abs(a.out-10)<.15&&abs(a.drift)<.03&&abs(b.drift)<.03&&!fail&&!b.fail;
 cout<<setprecision(8)<<"LOWFREQ,"<<r<<",rel_ccw="<<rel<<",input="<<c.i<<",output="<<c.o<<",GR="<<p.gr<<",base_in="<<a.in<<",base_out="<<a.out<<",high_in="<<b.in<<",high_out="<<b.out<<",rise="<<d<<",expected="<<e<<",ratio="<<20/d<<",THD_base_pct="<<a.thd<<",THD_high_pct="<<b.thd<<",CV_pp_base_V="<<a.cvpp<<",CV_pp_high_V="<<b.cvpp<<",settle="<<a.sec<<"/"<<b.sec<<",drift="<<a.drift<<"/"<<b.drift<<",failed="<<fail+b.fail<<",result="<<(valid?(abs(d-e)<=.2*e?"PASS":"FAIL"):"INVALID")<<endl;
}
