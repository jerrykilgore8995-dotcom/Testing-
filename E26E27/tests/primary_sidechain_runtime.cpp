#include "../src/sidechain_circuit.hpp"
#include <iostream>
#include <iomanip>
#include <complex>
using namespace e26e27;
constexpr double pi=3.14159265358979323846,dt=1./176400.;
int main(){
 std::cout<<std::setprecision(12);
 for(int r=0;r<4;++r)for(double ra:{820.,82000.,270000.})for(double cv:{0.,.5,1.5})
 for(int k=-300;k<=300;++k){
   double x=k*.005;
   auto v=detectorCurve(x,r);
   auto b=detectorBus(v.driver,-100.,{0,cv},ra);
   // Single active diode; compensate the other port's reverse leakage.
   std::cout<<"DC,"<<r<<","<<ra<<","<<cv<<","<<x<<","<<b.diodeSum+detectorIs<<","<<v.driver<<","<<v.inputI<<"\n";
 }
 for(int r=0;r<4;++r)for(int f:{100,1000,5000,10000,20000}){
   DetectorStage d;d.setup(dt);
   // 0.1 seconds coherent at each test frequency; first 0.1s discarded.
   double sum=0,peak=0;std::complex<double> h{};
   for(int k=0;k<35280;++k){
    double a=2*pi*f*k*dt;
    double y=d.tick(.25*std::sin(a),r,17.88,-17.88,dt);
    auto b=detectorBus(y,-100.,{0,.535},82000.);auto mid=detectorBus(d.midDriver,-100.,{0,.535},82000.);
    if(k>=17640){h+=y*std::polar(1.,-2*a);sum+=.5*(b.diodeSum+mid.diodeSum)+detectorIs;peak=std::max({peak,b.diodeSum+detectorIs,mid.diodeSum+detectorIs});}
   }
   h*=2./17640.;
   std::cout<<"AC,"<<r<<","<<f<<","<<h.real()<<","<<h.imag()<<","<<sum/17640<<","<<peak<<"\n";
 }
 // Additional 10:1 amplitudes; .075, .15 and 1 V were NOT fitted.
 for(double amp:{.075,.15,.35,.5,1.})for(int f:{1000,5000,10000,20000}){
   DetectorStage d;d.setup(dt);double sum=0,peak=0;std::complex<double> h{};
   for(int k=0;k<35280;++k){
    double a=2*pi*f*k*dt,y=d.tick(amp*std::sin(a),2,17.88,-17.88,dt);
    auto b=detectorBus(y,-100.,{0,.535},82000.);auto mid=detectorBus(d.midDriver,-100.,{0,.535},82000.);
    if(k>=17640){h+=y*std::polar(1.,-2*a);sum+=.5*(b.diodeSum+mid.diodeSum)+detectorIs;peak=std::max({peak,b.diodeSum+detectorIs,mid.diodeSum+detectorIs});}
   }
   h*=2./17640.;std::cout<<"EXTRA,"<<amp<<","<<f<<","<<h.real()<<","<<h.imag()<<","<<sum/17640<<","<<peak<<"\n";
 }
 for(double th:{-15.,0.,15.})for(double mk:{0.,7.5,15.})for(int j=0;j<=200;++j){
  ControlStages c;c.setup(dt);
  double cv=j*.02,w=mk/15.,mkR=25000.*w*(1-w);
  double z=12.+.05*std::log(std::max(1.e-6,(17.88-.65-12.)/4700.-12.*(1./25000.+w*w/(620000.+mkR)))/.001);
  for(int k=0;k<200;++k)c.tick(cv,th,z*w,mkR,17.88,-17.88);
  std::cout<<"CTRLDC,"<<th<<","<<mk<<","<<cv<<","<<c.buf<<","<<c.mainNode<<","<<c.sideNode<<"\n";
 }
 for(int f:{100,1000,5000,10000,20000,40000,80000}){
  ControlStages c;c.setup(dt);
  std::complex<double> b{},m{},s{};
  for(int k=0;k<35280;++k){
   double a=2*pi*f*k*dt;c.tick(.535+.001*std::cos(a),0,0,0,17.88,-17.88);
   if(k>=17640){auto w=std::polar(1.,-a);b+=c.buf*w;m+=c.mainNode*w;s+=c.sideNode*w;}
  }
  b*=2./17640/.001;m*=2./17640/.001;s*=2./17640/.001;
  std::cout<<"CTRLAC,"<<f<<","<<b.real()<<","<<b.imag()<<","<<m.real()<<","<<m.imag()<<","<<s.real()<<","<<s.imag()<<"\n";
 }
}
