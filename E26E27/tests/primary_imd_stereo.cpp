#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <complex>
#include <iostream>
#include <cmath>
using namespace e26e27;
int main(){
 constexpr double fs=44100.,pi=3.14159265358979323846;
 std::cout<<"level_dBFS,channel,IMD_pct,Kminus1_dB,Kplus1_dB\n";
 for(double level:{-14.,0.,4.}){
  Engine<2,3> e;e.reset(fs);Parameters p;p.noise=false;p.threshold=-11;p.holdControl=true;e.prime(p);
  std::array<std::complex<double>,9> h[2]{},rot{},w{};
  for(int k=0;k<9;k++){rot[k]=std::polar(1.,-2*pi*(7000.+(k-4)*60)/fs);w[k]=1.;}
  for(int i=0;i<88200;i++){
   float l=amp(level)*(.8*sin(2*pi*60*i/fs)+.2*sin(2*pi*7000*i/fs)),r=l;e.process(l,r,p);
   if(i>=44100)for(int k=0;k<9;k++){h[0][k]+=double(l)*w[k];h[1][k]+=double(r)*w[k];w[k]*=rot[k];}
  }
  for(int j=0;j<2;j++){double ss=0.;for(int k=0;k<9;k++)if(k!=4)ss+=std::norm(h[j][k]/h[j][4]);
    std::cout<<level<<","<<j+1<<","<<100*sqrt(ss)<<","<<db(abs(h[j][3]/h[j][4]))<<","<<db(abs(h[j][5]/h[j][4]))<<"\n";}
 }
}
