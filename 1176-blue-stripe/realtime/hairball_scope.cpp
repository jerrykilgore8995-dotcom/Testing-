// UREI burst test, high-resolution scope at the circuit terminals, not
// the 44.1kHz anti-alias filter output (which cannot resolve an impulse <23us).
#include "native_mna.hpp"
#include <iostream>
#include <iomanip>
#include <memory>
using Core=native1176::Solver;
int main(int argc,char**argv){
 double at=argc>1?atof(argv[1]):1.,phase=argc>2?atof(argv[2]):0.;
 auto core=std::make_unique<Core>(88200.);
 if(!core->initializeControls(.88938600752147356,.077957412858481706,at,0,20,true))return 2;
 if(argc>3)core->setAttackShunt(atof(argv[3]));
 for(int i=0;i<132300;i++)core->process(0.);
 core->instrumentRate(4000000.);
 std::cout<<std::setprecision(12)<<"time,output,input,cv,gate\n";
 for(int i=0;i<4000;i++){double t=(i+1)/4000000.;double a=.6836719366982085*sin(2*3.141592653589793*20000*t+phase);
  std::cout<<t<<','<<core->process(a)<<','<<core->inputVolts()<<','<<core->cv()<<','<<core->gate()<<'\n';
 }
 std::cerr<<"failures "<<core->fails()<<" fallbacks "<<core->fallbacks()<<"\n";
 return core->fails()?1:0;
}
