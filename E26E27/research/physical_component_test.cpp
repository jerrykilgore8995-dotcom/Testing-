#include "physical_components.hpp"
#include <iostream>
#include <complex>
using namespace e26e27::physical;
int main(){
  constexpr double dt=1./176400,pi=3.14159265358979323846;
  // Sensitivity demonstration only: coefficients not identified for original parts.
  for(double a2:{0.,1e-3,1e-2}){
    Dielectric d;d.c=2.2e-6;d.a2=a2;
    std::complex<double> h1{},h2{};
    for(int i=0;i<176400;++i){double x=8.7067*std::sin(2*pi*100*i*dt);
      double y=d.step(x,47,15000,dt)*15000;
      if(i>=88200){h1+=y*std::polar(1.,-2*pi*100*i*dt);h2+=y*std::polar(1.,-2*pi*200*i*dt);}}
    std::cout<<"sensitivity ONLY a2="<<a2<<" K2 "<<20*std::log10(std::max(1e-15,std::abs(h2/h1)))<<" dB\n";
  }
  Rail rail;rail.reset(18,.02);std::cout<<"rail 20mA DC V="<<rail.v<<", 40mA steady V=";
  for(int i=0;i<1000;i++)rail.step(18,.04,dt);
  std::cout<<rail.v<<"\n";
  std::cout<<"15k Johnson density nV/sqrtHz="<<1e9*johnsonVoltageDensity(15000)<<"\n";
}
