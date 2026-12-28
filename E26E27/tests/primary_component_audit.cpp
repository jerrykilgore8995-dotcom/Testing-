#define E26_TEST_COMPONENTS
#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <iostream>
#include <complex>
#include <array>
using namespace e26e27;
int main(){
 constexpr double fs=44100.,pi=3.14159265358979323846;
 std::cout<<"Hz,input_dBu,component,DC_V,AC_peak_V,peak_abs_V,complete_path_difference_uV_RMS\n";
 for(double hz:{20.,100.,1000.,10000.})for(double level:{-14.,0.}){
  Engine<2,3> e,linear;e.reset(fs);linear.reset(fs);Parameters p;p.noise=false;p.threshold=-11;p.holdControl=true;e.prime(p);linear.prime(p);linear.linearizeSignalCapsForTest();
  std::array<double,10> min{},max{},sum{};min.fill(1e9);max.fill(-1e9);
  double delta=0;
  for(int i=0;i<88200;i++){
   float l=amp(level)*sin(2*pi*hz*i/fs),r=l,ll=l,rr=r;e.process(l,r,p);linear.process(ll,rr,p);
   if(i>=44100){auto a=e.componentVoltages();for(int k=0;k<10;k++){min[k]=std::min(min[k],a[k]);max[k]=std::max(max[k],a[k]);sum[k]+=a[k]/fs;}delta+=std::pow(double(l-ll)*8.7067,2)/fs;}
  }
  const char* names[]={"C3_C4_pair","C9","C18","C11_C12_pair","T2_out","T3_out","T4_out","T5_out","timing_fast","timing_slow"};
  for(int k=0;k<10;k++)std::cout<<hz<<","<<level+18<<","<<names[k]<<","<<sum[k]<<","<<(max[k]-min[k])/2<<","<<std::max(std::abs(min[k]),std::abs(max[k]))<<","<<sqrt(delta)*1e6<<"\n";
 }
}
