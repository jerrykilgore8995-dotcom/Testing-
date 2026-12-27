#include "Circuit.h"
#include <iostream>
#include <iomanip>
#include <complex>
#include <vector>
#include <array>
#include <algorithm>
#include <cmath>
#include <numeric>
using namespace vm;
constexpr double sr=88200;
struct Row{double level,gain,thd;std::array<double,19> harm;uint64_t fail;};
Row run(double f,double input,double threshold,bool attack=true,bool aut=false){
 Stereo p;p.prepare(sr);
 Settings s;s.threshold=threshold;s.fastAttack=attack;s.autoRelease=aut;s.ratio=4;
 double amp=std::pow(10.,input/20.);
 int period=int(sr)/std::gcd(int(sr),int(f));int N=std::max(8820,20*period);N=int(N/period)*period; // exact integer cycles of requested frequency
 double w=2*pi*f/sr; std::array<std::complex<double>,21> ft{};
 for(int i=0;i<int(sr*.4)+N;++i){double a=amp*sin(w*i),b=a;p.tick(a,b,s,1);if(i>=int(sr*.4)){int j=i-int(sr*.4);for(int k=1;k<=20;++k)ft[k]+=a*std::polar(1.,-w*j*k);}}
 double fundamental=std::abs(ft[1])*2/N,thd=0;Row x{};x.level=db(fundamental);x.gain=db(fundamental/amp);
 for(int k=2;k<=20&&f*k<sr/2.;++k){auto h=std::abs(ft[k]/ft[1]);thd+=h*h;x.harm[k-2]=db(h);}
 x.thd=db(sqrt(thd));x.fail=p.failures();return x;
}
int main(){
 std::cout<<std::fixed<<std::setprecision(3);
 std::cout<<"Frequency_Hz,Relative_gain_dB,THD_dB,Failures\n";
 auto ref=run(1000,-30,20);
 for(double f:{5.,8.,10.,20.,40.,80.,100.,500.,1000.,5000.,10000.,20000.}){auto x=run(f,-30,20);std::cout<<f<<","<<x.gain-ref.gain<<","<<(f<=2000?std::to_string(x.thd):"")<<","<<x.fail<<"\n";}
 std::cout<<"Threshold_dBu,Gain_reduction_dB,THD_dB,K2,K3,K4,K5,K6,K7,K8,K9,K10,K11,K12,K13,K14,K15,K16,K17,K18,K19,K20,Failures\n";
 auto baseline=run(1000,-12,20);
 for(double target:{0.,2.,4.,6.,10.,15.}){
 double lo=-20,hi=20;Row x=baseline;double th=20;
 if(target>0){for(int i=0;i<10;++i){th=(lo+hi)*.5;x=run(1000,-12,th);double gr=baseline.gain-x.gain;if(gr>target)lo=th;else hi=th;}}
 std::cout<<th<<","<<baseline.gain-x.gain<<","<<x.thd;for(double h:x.harm)std::cout<<","<<h;std::cout<<","<<x.fail<<"\n";
 }
}
