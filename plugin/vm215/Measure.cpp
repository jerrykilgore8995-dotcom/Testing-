#include "Circuit.h"
#include <chrono>
#include <iostream>
#include <iomanip>
#include <complex>
#include <string>
#include <vector>
using namespace vm;
constexpr double SR=44100;
int main(int argc,char**argv){
 Stereo p;p.prepare(SR);
 Settings s; s.threshold=20;s.ratio=4;
 std::cout<<std::fixed<<std::setprecision(6);
 std::cerr<<"Initial cell: gain "<<p.ch[0].cell.gain<<" V/V, plate supply "<<p.ch[0].cell.bplus<<", common mode "<<p.ch[0].cell.cm()<<", out DC "<<p.ch[0].cell.zero<<"\n";
 if(argc>1&&std::string(argv[1])=="--bench"){
  constexpr double internal=88200; p.prepare(internal);
  s.threshold=-12;s.fastAttack=true;s.autoRelease=true;
  auto t0=std::chrono::steady_clock::now();double checksum=0;
  for(int i=0;i<int(internal);++i){double l=.4*std::sin(2*pi*317*i/internal),r=.3*std::sin(2*pi*701*i/internal);p.tick(l,r,s);checksum+=l*l+r*r;}
  auto dt=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
  std::cout<<"stereo_seconds,elapsed_seconds,ms_per_512,failed_solves,checksum\n1,"<<dt<<","<<dt*512/44.1<<","<<p.failures()<<","<<checksum<<"\n";
  return !std::isfinite(checksum)||checksum<.00001||p.failures()>88;
 }
 std::cout<<"Input_dBFS,threshold_dBu,fundamental_dBFS,gain_dB,THD_dB,THD_percent,K2_dB,K3_dB,K5_dB,failures\n";
 for(double input:{-24.,-18.,-12.,-6.,0.}){
  for(double threshold:{20.,-10.,-20.}){
   p.prepare(SR);s.threshold=threshold;double amp=std::pow(10.,input/20.);
   constexpr int N=4410;std::array<std::complex<double>,21> h{};
   for(int i=0;i<44100/2+N;++i){double l=amp*std::sin(2*pi*1000*i/SR),r=l;p.tick(l,r,s);if(i>=44100/2){int k=i-44100/2;for(int j=1;j<=20;++j)h[j]+=l*std::polar(1.,-2*pi*1000*k*j/SR);}}
   double fund=std::abs(h[1])*2/N,thd=0;for(int j=2;j<=20;++j)thd+=std::norm(h[j]/h[1]);thd=std::sqrt(thd);
   std::cout<<input<<","<<threshold<<","<<db(fund)<<","<<db(fund/amp)<<","<<db(thd)<<","<<100*thd<<","<<db(std::abs(h[2]/h[1]))<<","<<db(std::abs(h[3]/h[1]))<<","<<db(std::abs(h[5]/h[1]))<<","<<p.failures()<<"\n";
  }
 }
}
