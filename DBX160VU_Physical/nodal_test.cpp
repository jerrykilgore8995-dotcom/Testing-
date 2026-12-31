#include "charge_stamp.hpp"
#include <iostream>
#include <cassert>
#include <iomanip>
int main(){
 constexpr double dt=1./176400, rs=1000, esr=.05, cap=330e-9;
 mkii::Mna m(2);e26e27::physical::Dielectric d;d.c=cap;d.esr=esr;d.leak=1e-12;
 double ref=0,err=0;
 for(int i=0;i<17640;++i){
  double src=std::sin(2*3.141592653589793*1000*i*dt);
  bool ok=m.step([&](mkii::Mna &x){x.branch(0,-1,(x.v(0)-src)/rs,1/rs);x.resistor(0,1,esr);dbx160::charge(x,1,-1,d,dt);});
  if(!ok)return 2;
  ref=(ref+dt/cap*src/(rs+esr))/(1+dt/cap*(1/(rs+esr)+d.leak));
  err=std::max(err,std::abs(ref-m.v(1)));
 }
 std::cout<<std::setprecision(12)<<"max nodal RC error V="<<err<<"\n100k Johnson nV/sqrtHz="<<e26e27::physical::johnsonVoltageDensity(100000)*1e9<<"\n";
 assert(err<1e-7);
}
