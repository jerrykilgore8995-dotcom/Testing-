#include "../src/engine.hpp"
#include <iostream>
using namespace e26e27;
template<int M> void test(){for(int rat=0;rat<4;++rat){
 for(double level:{-24.,-18.,-12.,-6.,0.}){
  Engine<M> e;e.reset(44100);Parameters p;p.ratio=rat;p.threshold=-18;p.release=0;p.attack=3;p.noise=false;
  double gr=0;for(int i=0;i<44100;++i){float a=amp(level)*std::sin(i*2*3.141592653589793*1000/44100.),b=a;e.process(a,b,p);if(i>=40000)gr+=e.reduction();}
  std::cout<<M<<","<<rat<<","<<level<<","<<gr/4100<<"\n";
 }
}}
int main(){std::cout<<"engine,ratio,level_dBFS,GR_dB\n";test<0>();test<1>();test<2>();}
