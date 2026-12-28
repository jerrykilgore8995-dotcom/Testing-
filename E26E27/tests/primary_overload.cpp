#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <complex>
#include <iostream>
#include <cmath>
using namespace e26e27;
int main(){
 constexpr double fs=44100.,pi=3.14159265358979323846;
 std::cout<<"input_dBFS,channel,THD_pct,peak_V\n";
 for(double level:{-14.,0.,2.,4.,6.,8.}){
  Engine<2,3> e;e.reset(fs);Parameters p;p.noise=false;p.threshold=-11;p.holdControl=true;e.prime(p);
  std::array<std::complex<double>,21> h[2]{},w{},rot{};
  double peak[2]{};
  for(int k=1;k<=20;k++){rot[k]=std::polar(1.,-2*pi*k*1000/fs);w[k]=1.;}
  for(int i=0;i<88200;i++){float l=amp(level)*sin(2*pi*1000*i/fs),r=l;e.process(l,r,p);if(i>=44100){
    peak[0]=std::max(peak[0],std::abs(double(l))*8.7067);peak[1]=std::max(peak[1],std::abs(double(r))*8.7067);
    for(int k=1;k<=20;k++){h[0][k]+=double(l)*w[k];h[1][k]+=double(r)*w[k];w[k]*=rot[k];}
  }}
  for(int j=0;j<2;j++){double ss=0;for(int k=2;k<=20;k++)ss+=std::norm(h[j][k]/h[j][1]);std::cout<<level<<","<<j+1<<","<<100*sqrt(ss)<<","<<peak[j]<<"\n";}
 }
}
