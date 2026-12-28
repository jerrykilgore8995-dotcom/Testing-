#define E26_TEST_COMPONENTS
#include "../src/engine.hpp"
#include <complex>
#include <iostream>
#include <iomanip>
using namespace e26e27;
constexpr double fs=44100.,pi=3.14159265358979323846;
int main(int argc,char**argv){
 double th=argc>1?std::stod(argv[1]):-41;
 std::cout<<std::setprecision(12);
 std::cout<<"threshold_dBFS,input_dBFS,GR_dB,output_gain_dB,C18_L_peak_V,C18_R_peak_V,C18_L_phase_deg,C18_R_phase_deg,C18_L_DC_V,C18_R_DC_V,mean_TIME_magnitude_V,mean_sideEC_V,GR_ripple_dB\n";
 for(double level:{-120.,-74.,-64.,-60.,-57.,-54.,-51.,-48.,-45.,-42.,-40.,-35.,-30.,-25.,-20.,-15.,-10.,-5.,0.}){
  if(th!=-41 && level>-74&&level<th-26)continue;
  Engine<2,3> e;e.reset(fs);Parameters p;p.ratio=3;p.threshold=th;p.attack=3;p.release=3;p.noise=false;e.prime(p);
  double sum=0,cv=0,sc=0,dcl=0,dcr=0,mn=100,mx=-100;
  std::complex<double> x{},y{},r1{},r2{},w(1,0),rot=std::polar(1.,-2*pi*1000/fs);
  constexpr int N=8820;
  for(int i=0;i<44100+N;++i){
    double v=amp(level)*std::sin(2*pi*1000*i/fs);float l=v,r=l;e.process(l,r,p);auto q=e.detectorVoltagesForTest();
    if(i>=44100){sum+=e.reduction();cv+=q[4];sc+=q[5];dcl+=q[0];dcr+=q[1];mn=std::min(mn,e.reduction());mx=std::max(mx,e.reduction());x+=v*w;y+=double(l)*w;r1+=q[0]*w;r2+=q[1]*w;}
    w*=rot;
  }
  std::cout<<th<<","<<level<<","<<sum/N<<","<<db(abs(y/x))<<","<<abs(r1)*2/N<<","<<abs(r2)*2/N<<","<<arg(r1)*180/pi<<","<<arg(r2)*180/pi<<","<<dcl/N<<","<<dcr/N<<","<<cv/N<<","<<sc/N<<","<<mx-mn<<"\n";
 }
}
