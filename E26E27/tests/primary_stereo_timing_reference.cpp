#include "../src/sidechain_circuit.hpp"
#include <iostream>
#include <iomanip>
using namespace e26e27;
int main(){
 constexpr double dt=1./176400.,pi=3.14159265358979323846;
 DetectorStage l,r;l.setup(dt);r.setup(dt);ReleaseNetwork rel(3);rel.configure(dt*.5,3);ControlStages controls;controls.setup(dt);
 for(int k=0;k<=.22/dt;k++){
  double t=k*dt, a=t>.01&&t<.15?.25*std::sin(2*pi*1000*t):0.,b=t>.01&&t<.15?.22*std::sin(2*pi*1731*t):0.;
  double u=l.tick(a,1,17.88,-17.88,dt),v=r.tick(b,1,17.88,-17.88,dt);
  for(int sub=0;sub<2;++sub){auto port=rel.companion(dt*.5);auto z=detectorBus(sub?u:l.midDriver,sub?v:r.midDriver,port,82000.,controls.inputBias(rel.voltage()));rel.commit(z.current,dt*.5);}
  if(k%4==0)std::cout<<std::setprecision(10)<<t<<","<<rel.voltage()<<"\n";
 }
}
