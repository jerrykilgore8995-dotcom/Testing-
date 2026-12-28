#include "../src/engine.hpp"
#include <complex>
#include <iostream>
using namespace e26e27;
constexpr double pi=3.141592653589793,fs=44100.;
int main(){
 std::cout<<"channel,Hz,gain_dB,phase_deg\n";
 for(int ch:{0,1})for(double f:{20.,100.,1000.,5000.,10000.,15000.,20000.}){
  Engine<2,3> e;e.reset(fs);Parameters p;p.noise=false;p.threshold=-11;e.prime(p);std::complex<double>sum{},ref{};int n=44100;
  for(int k=0;k<2*n;k++){float x=float(amp(-24)*sin(2*pi*f*k/fs)),l=x,r=x;e.process(l,r,p);if(k>=n){auto z=std::polar(1.,-2*pi*f*k/fs);sum+=double(ch?r:l)*z;ref+=double(x)*z;}}
  auto h=sum/ref;std::cout<<(ch?"R":"L")<<","<<f<<","<<db(abs(h))<<","<<arg(h*std::polar(1.,2*pi*f*e.latencySamples()/fs))*180/pi<<"\n";
 }
}
