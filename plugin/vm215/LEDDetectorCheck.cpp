#include "Circuit.h"
#include <complex>
#include <iostream>
#include <iomanip>
#include <array>
using namespace vm;
constexpr double sr=88200;
struct Result{double fund,thd,k2,k3,cv,ripple,out,rail,tail,ledMean,ledMin,ledMax;uint64_t failures;};
Result run(double threshold,double warm,double forcedCV=-1.){
 Stereo p;p.prepare(sr);Settings s;s.threshold=threshold;s.ratio=4;s.fastAttack=true;s.autoRelease=false;
 const double amp=std::pow(10.,-16./20.); // +2 dBu at +18dBu full-scale
 constexpr int N=8820;
 std::array<std::complex<double>,21> h{};Result x{};double lo=10,hi=-10,led=0,lmin=10,lmax=-10;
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
    led+=(-t->t-led)/(1+.002*sr);
    if(i>=w){
       x.ledMean+=led;lmin=std::min(lmin,led);lmax=std::max(lmax,led);
       for(int k=1;k<=20;++k)h[k]+=a*std::polar(1.,-2*pi*1000*(i-w)*k/sr);
       double cv=-t->t;x.cv+=cv;lo=std::min(lo,cv);hi=std::max(hi,cv);x.out+=t->out;x.rail+=t->rail;x.tail+=t->tailCurrent;
    }
 }
 x.fund=2*std::abs(h[1])/N;double sum=0;for(int k=2;k<=20;++k)sum+=std::norm(h[k]/h[1]);x.thd=db(std::sqrt(sum));x.k2=db(std::abs(h[2]/h[1]));x.k3=db(std::abs(h[3]/h[1]));
 x.ledMean/=N;x.ledMin=lmin;x.ledMax=lmax;x.cv/=N;x.ripple=hi-lo;x.out/=N;x.rail/=N;x.tail=x.tail*1000/N;x.failures=forcedCV<0?p.failures():ch.cell.failures;return x;
}
int main(){
 auto b=run(20,2.);
 std::cout<<std::fixed<<std::setprecision(6)<<"LED,threshold_dBu,actual_GR,THD_dB,THD_percent,filtered_B3_mean,filtered_B3_min,filtered_B3_max\n";
 for(auto q:{std::pair<int,double>{4,.060741543602944495},{15,.3226753375784672}}){
   double lo=-20,hi=20;
   for(int i=0;i<16;++i){double th=(lo+hi)*.5;auto x=run(th,.8);if(-x.ledMean>q.second)lo=th;else hi=th;}
   double th=(lo+hi)*.5;auto x=run(th,2.);
   std::cout<<q.first<<","<<th<<","<<-db(x.fund/b.fund)<<","<<x.thd<<","<<100*std::pow(10,x.thd/20)<<","<<x.ledMean<<","<<x.ledMin<<","<<x.ledMax<<std::endl;
 }
}