#include "reduced_core.hpp"
#include <iomanip>
#include <memory>
#include <iostream>
#include <cstring>
#include <chrono>
#include <immintrin.h>
using namespace native1176;
constexpr double pi=3.141592653589793;
struct Stat{double a=0,b=0;int n=0;void add(double v){a+=v;b+=v*v;++n;}double dc()const{return a/n;}double rms()const{return std::sqrt(std::max(0.,b/n-dc()*dc()));}};
int node(const char* n){for(int i=0;i<N;++i)if(!std::strcmp(n,names[i]))return i;return 0;}
int main(int argc,char**argv){
 _mm_setcsr(_mm_getcsr()|0x8040);if(argc<10)return 2;
 int ratio=atoi(argv[1]);double a=atof(argv[2]),r=atof(argv[3]),dbu=atof(argv[4]),sr=atof(argv[5]),in=atof(argv[6]),out=atof(argv[7]);bool gr=atoi(argv[8]);std::string test=argv[9];double f=argc>10?atof(argv[10]):2000,amp=argc>11?atof(argv[11]):.601728618318971*std::pow(10.,(dbu+10)/20),scale=argc>12?atof(argv[12]):1.;
 auto core=std::make_unique<Solver>(sr);core->setRecoveryScale(scale);
 if(!core->initializeControls(in,out,a,r,ratio?ratio:4,gr,ratio==0))return 3;
 int before=core->fails();std::cout<<std::setprecision(12);
 if(test=="tone"||test=="imd"){
   double settle=std::max(.15,12/f),dur=settle+std::max(.1,6/f);if(test=="imd"){settle=.5;dur=.7;}int ni=node("INP"),np=node("PRI"),ng=node("GRN"),nc=node("COL"),ns=node("SLATE");
   std::cout<<"t,input,primary,secondary,grn,preamp,collector,slate,output,cv,gate,audio_cv\n";
   for(int i=0;i<int(dur*sr);i++){double t=i/sr,signal=amp*sin(2*pi*f*t);if(test=="imd"){double q=f==60?4.:1.,f2=f==60?7000.:20000.;signal=amp*(q*sin(2*pi*f*t)+sin(2*pi*f2*t))/sqrt(q*q+1.);}double y=core->process(signal);if(t>=settle)std::cout<<t<<','<<core->nodeVoltage(ni)<<','<<core->nodeVoltage(np)<<','<<core->secondary()<<','<<core->nodeVoltage(ng)<<','<<core->preamp()<<','<<core->nodeVoltage(nc)<<','<<core->nodeVoltage(ns)<<','<<y<<','<<core->cv()<<','<<core->gate()<<','<<core->audioControl()<<'\n';}
 }else if(test=="burst"||test=="burstshort"){
   for(int i=0;i<int(.15*sr);++i)core->process(0);
   double hi=4000000;core->changeRate(hi);
   std::cout<<"t,output,input,cv,gate,audio_cv\n";
   for(int i=0;i<int((test=="burst"?.025:.001)*hi);++i){double t=(i+1)/hi,y=core->process(amp*sin(2*pi*f*t));std::cout<<t<<','<<y<<','<<core->nodeVoltage(node("INP"))<<','<<core->cv()<<','<<core->gate()<<','<<core->audioControl()<<'\n';}
 }else{
   double lead=.3,begin=1.3,tail=.3+9*(.059+1.041*r),dur=begin+tail;int k=1;
   std::cout<<"t,output_rms,input_rms,secondary_rms,paout_rms,cv,gate,audio_cv\n";
   Stat y,x,sec,p,cv,g,ac;
   for(int i=0;i<int(dur*sr);i++){double t=i/sr,h=t>=lead&&t<begin?amp:amp*.1;y.add(core->process(h*sin(2*pi*f*t)));x.add(core->nodeVoltage(node("INP")));sec.add(core->secondary());p.add(core->preamp());cv.add(core->cv());g.add(core->gate());ac.add(core->audioControl());if(i+1>=std::round(k*sr/f)){std::cout<<(k-.5)/f<<','<<y.rms()<<','<<x.rms()<<','<<sec.rms()<<','<<p.rms()<<','<<cv.dc()<<','<<g.dc()<<','<<ac.dc()<<'\n';y=x=sec=p=cv=g=ac={};++k;}}
 }
 std::cerr<<"failures "<<core->fails()-before<<" retries "<<core->fallbacks()<<"\n";
 return core->fails()>before?4:0;
}
