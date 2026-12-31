#include "audio_reduced_solver.hpp"
#include <complex>
#include <iomanip>
#include <iostream>
#include <memory>
#include <immintrin.h>
using namespace native1176;
constexpr double pi=3.14159265358979323846;
struct Measurement{double pre=0,out=0,thd=0;int failures=0;};
Measurement measure(int ratio,double in,double out,double amp,double f,double shift,double sr){
 auto core=std::make_unique<AudioSolver>(sr);core->setDriveVoltage(-2.00480433477+shift);
 if(!core->initializeControls(in,out,1,.5,ratio?ratio:4,true,ratio==0))return {0,0,0,1};
 std::complex<double> p{},h[21]{};double norm=0;
 double settle=std::max(.12,12/f),dur=settle+std::max(.06,6/f);
 int start=int(settle*sr),end=int(dur*sr);
 for(int i=0;i<end;++i){double t=i/sr,y=core->process(amp*sin(2*pi*f*t));if(i>=start){double w=.5-.5*cos(2*pi*(i-start)/double(end-start-1));std::complex<double> z{cos(2*pi*f*t),-sin(2*pi*f*t)},c=z;
   p+=w*core->preamp()*z;for(int k=1;k<=20&&k*f<sr*.5;++k){h[k]+=w*y*c;c*=z;}norm+=w;}}
 double harm=0;for(int k=2;k<=20;++k)harm+=std::norm(h[k]);
 return {std::abs(p)*std::sqrt(2.)/norm,std::abs(h[1])*std::sqrt(2.)/norm,100*std::sqrt(harm)/std::max(1e-20,std::abs(h[1])),core->fails()};
}
int main(int argc,char**argv){
 _mm_setcsr(_mm_getcsr()|0x8040);if(argc!=9)return 2;
 int ratio=atoi(argv[1]);double in=atof(argv[2]),out=atof(argv[3]),amp=atof(argv[4]),f=atof(argv[5]),target=atof(argv[6]),raw=atof(argv[7]),sr=atof(argv[8]);
 double lo=0,hi=5.5,s=0,best=1e20,bestShift=0;Measurement b{};
 for(int i=0;i<16;++i){
   s=i==0?std::clamp(raw,lo,hi):(lo+hi)*.5;
   auto y=measure(ratio,in,out,amp,f,s,sr);if(y.failures)return 4;
   double err=std::abs(y.pre-target)/std::max(1e-12,target);
   if(err<best){best=err;b=y;bestShift=s;}
   if(y.pre>target)lo=s;else hi=s;
   if(err<.001)break;
 }
 // Re-measure the final selected shift to report exact fitted result.
 s=bestShift;auto y=measure(ratio,in,out,amp,f,s,sr);
 std::cout<<std::setprecision(12)<<"{\"raw_cv_shift\":"<<raw<<",\"audio_cv_shift\":"<<s<<",\"target_preamp_vrms\":"<<target<<",\"actual_preamp_vrms\":"<<y.pre<<",\"output_fundamental_vrms\":"<<y.out<<",\"thd_pct\":"<<y.thd<<",\"relative_preamp_error\":"<<std::abs(y.pre-target)/std::max(1e-12,target)<<",\"solver_failures\":"<<y.failures<<"}\n";return y.failures?4:0;
}
