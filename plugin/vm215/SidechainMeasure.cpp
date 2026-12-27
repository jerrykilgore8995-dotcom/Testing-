#include "Circuit.h"
#include <complex>
#include <iostream>
#include <iomanip>
#include <array>
using namespace vm;
constexpr double sr=88200;
struct Result{double fund,thd,k2,k3,cv,ripple,out,rail,tail;uint64_t failures;};
Result run(double threshold,double warm,double forcedCV=-1.){
 Stereo p;p.prepare(sr);Settings s;s.threshold=threshold;s.ratio=4;s.fastAttack=true;s.autoRelease=false;
 const double amp=std::pow(10.,-16./20.); // +2 dBu at +18dBu full-scale
 constexpr int N=8820;
 std::array<std::complex<double>,21> h{};Result x{};double lo=10,hi=-10;
 // Inject B3 only in the diagnostic: keep the audio cell, coupling caps,
 // C21, A5D feedback, Q17 rail and Q15 current law unchanged.
 Timing control;control.reset();Channel ch;ch.prepare(sr);
 int w=int(sr*warm);
 for(int i=0;i<w+N;++i){
    double a=amp*sin(2*pi*1000*i/sr),b=0;Timing* t=&p.link;
    if(forcedCV<0)p.tick(a,b,s,1);
    else{
       double tail=control.tickControlVoltage(forcedCV,sr);
       ch.cell.biasRail=control.rail;
       double v=ch.inputBias.tick(ch.c26.hp(a*volts(18)));
       double y=ch.cell.tick(v,tail);
       double z=ch.c30.hp(ch.c29.hp(y-ch.cell.zero));
       a=ch.c94.hp(ch.c46.hp(ch.c33.hp(z)*ch.scale))/volts(18);
       t=&control;
    }
    if(i>=w){
       for(int k=1;k<=20;++k)h[k]+=a*std::polar(1.,-2*pi*1000*(i-w)*k/sr);
       double cv=-t->t;x.cv+=cv;lo=std::min(lo,cv);hi=std::max(hi,cv);x.out+=t->out;x.rail+=t->rail;x.tail+=t->tailCurrent;
    }
 }
 x.fund=2*std::abs(h[1])/N;double sum=0;for(int k=2;k<=20;++k)sum+=std::norm(h[k]/h[1]);x.thd=db(std::sqrt(sum));x.k2=db(std::abs(h[2]/h[1]));x.k3=db(std::abs(h[3]/h[1]));
 x.cv/=N;x.ripple=hi-lo;x.out/=N;x.rail/=N;x.tail=x.tail*1000/N;x.failures=forcedCV<0?p.failures():ch.cell.failures;return x;
}
int main(){
 std::cout<<std::fixed<<std::setprecision(7);
 auto base=run(20,2.);
 std::cout<<"Test,Threshold_dBu,Gain_Reduction_dB,THD_dB,THD_percent,K2_dB,K3_dB,B3_mean_V,B3_ripple_Vpp,A5D_V,Q17_rail_V,Q15_current_mA,failed_solves\n";
 auto print=[&](const char* name,double th,Result x){
  std::cout<<name<<","<<th<<","<<-db(x.fund/base.fund)<<","<<x.thd<<","<<100*std::pow(10.,x.thd/20.)<<","<<x.k2<<","<<x.k3<<","<<x.cv<<","<<x.ripple<<","<<x.out<<","<<x.rail<<","<<x.tail<<","<<x.failures<<std::endl;
 };
 print("4:1 no GR",20,base);
 double lo=-20,hi=20;for(int j=0;j<16;++j){double m=(lo+hi)*.5;auto x=run(m,.8);if(-db(x.fund/base.fund)>4)lo=m;else hi=m;}
 double th=(lo+hi)*.5;print("4:1 4dB GR",th,run(th,2.));
 print("4:1 minimum threshold",-20,run(-20,2.));
 for(double cv:{0.,.05,.1,.2,.3,.4,.5,.6,.672,.75,1.})print("Injected B3 DC",20,run(20,1.5,cv));
}
