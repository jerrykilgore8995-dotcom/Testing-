// Direct native core used by the VST3, paired to SPICE at identical source voltage.
#include "native_mna.hpp"
#include <iostream>
#include <memory>
#include <cmath>
#include <vector>
#include <iomanip>
#include <string>
using namespace native1176;
constexpr double pi=3.141592653589793;
int node(std::string n){for(int i=0;i<Nnode;i++)if(n==names[i])return i;throw std::runtime_error(n);}
double dbu(double v){return 20*std::log10(std::max(1e-20,v)/.775);}
struct Cycle{double t,y,ip,cv,gate,qbias,threshold;};
int main(int argc,char**argv){
 if(argc!=10){std::cerr<<"ratio input output attack release frequency high_peak low_peak sample_rate\n";return 2;}
 int ratio=atoi(argv[1]);double in=atof(argv[2]),out=atof(argv[3]),a=atof(argv[4]),r=atof(argv[5]),f=atof(argv[6]),hi=atof(argv[7]),lo=atof(argv[8]),fs=atof(argv[9]);
 auto ptr=std::make_unique<Solver>(fs);auto&s=*ptr;
 if(!s.initializeControls(in,out,a,r,ratio?ratio:4,true,ratio==0)){std::cerr<<"INIT_FAIL\n";return 3;}
 int before=s.fails();double dur=r>=.5?13.6:4.6;int ip=node("INP"),gate=node("XGR.GATE"),qb=node("QBIAS"),th=node("THRESH");
 std::cout<<std::setprecision(12)<<"t,output_rms,input_rms,cv,gate,qbias,threshold\n";
 double sum=0,sum2=0,si=0,si2=0,cv=0,g=0,q=0,thr=0;int c=0,k=1;
 for(int i=0;i<int(dur*fs);i++){
   double t=i/fs,h=(t>=.6&&t<1.6)?hi:lo;
   double v=s.process(h*std::sin(2*pi*f*t)),iv=s.nodeVoltage(ip);
   sum+=v;sum2+=v*v;si+=iv;si2+=iv*iv;cv+=s.cv();g+=s.nodeVoltage(gate);q+=s.nodeVoltage(qb);thr+=s.nodeVoltage(th);++c;
   if(i+1>=std::round(k*fs/f)){
     std::cout<<(k-.5)/f<<','<<std::sqrt(std::max(0.,sum2/c-(sum/c)*(sum/c)))<<','<<std::sqrt(std::max(0.,si2/c-(si/c)*(si/c)))<<','<<cv/c<<','<<g/c<<','<<q/c<<','<<thr/c<<'\n';
     sum=sum2=si=si2=cv=g=q=thr=0;c=0;++k;
   }
 }
 std::cerr<<"failures="<<s.fails()-before<<" retries="<<s.fallbacks()<<"\n";return s.fails()>before?4:0;
}
