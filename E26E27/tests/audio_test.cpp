#include "../src/engine.hpp"
#include <iostream>
#include <complex>
#include <array>
using namespace e26e27;
constexpr double pi=3.14159265358979323846;
template<int M>void freq(double hz,double level){
  Engine<M> e;e.reset(44100);
  Parameters p;p.threshold=-11;p.noise=false;p.attack=3;p.release=0;
  std::array<std::complex<double>,21> h{};
  std::complex<double> ref{};
  for(int i=0;i<88200;i++){
    double x=amp(level)*std::sin(2*pi*hz*i/44100);
    float l=float(x),r=l;e.process(l,r,p);
    if(i<44100)continue;
    for(int k=1;k<=20 && k*hz<22050;++k){
      auto w=std::polar(1.,-2*pi*k*hz*i/44100);h[k]+=double(l)*w;if(k==1)ref+=x*w;
    }
  }
  double g=db(std::abs(h[1]/ref)),phase=std::arg(h[1]/ref*std::polar(1.,2*pi*hz*e.latencySamples()/44100))*180/pi;
  double thd=0.;for(int k=2;k<=20&&k*hz<22050;++k)thd+=std::norm(h[k]/h[1]);
  std::cout<<M<<","<<hz<<","<<level<<","<<g<<","<<phase<<","<<100*sqrt(thd)<<","<<e.reduction();
  for(int k=2;k<=20;++k){std::cout<<",";if(k*hz<22050)std::cout<<db(std::abs(h[k]/h[1]));}
  std::cout<<"\n";
}
template<int M>void all(){for(double hz:{20.,100.,1000.,5000.,10000.,15000.,20000.})freq<M>(hz,-24.);for(double hz:{100.,1000.,5000.,10000.})freq<M>(hz,-6.);}
int main(){
 std::cout<<"engine,Hz,level_dBFS,gain_dB,phase_deg,observable_THD_pct,GR_dB";
 for(int k=2;k<=20;++k)std::cout<<",K"<<k<<"_relative_db";
 std::cout<<"\n";all<0>();all<1>();all<2>();
}
