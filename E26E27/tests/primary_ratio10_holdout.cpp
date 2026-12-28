#include "../src/sidechain_circuit.hpp"
#include <iostream>
#include <iomanip>
using namespace e26e27;
int main(){
 constexpr double dt=1./176400.,pi=3.14159265358979323846;
 std::cout<<std::setprecision(12)<<"case,t_s,driver_V,mean_step_diode_A\n";
 for(int mode:{0,1}){
  DetectorStage d;d.setup(dt);
  for(int i=0;i<=.012/dt;++i){
   double t=i*dt;
   double x=mode?.31*std::sin(2*pi*16000*t)*(t>.001&&t<.009)+.08*std::sin(2*pi*1000*t):.20*std::sin(2*pi*1000*t)+.11*std::sin(2*pi*7000*t+.6)+.055*std::sin(2*pi*17000*t+1.1);
   double y=d.tick(x,2,17.88,-17.88,dt);
   auto b=detectorBus(y,-100.,{0,.535},82000.),m=detectorBus(d.midDriver,-100.,{0,.535},82000.);
   if(t>=.004)std::cout<<mode<<","<<t<<","<<y<<","<<.5*(b.diodeSum+m.diodeSum)+detectorIs<<"\n";
  }
 }
}
