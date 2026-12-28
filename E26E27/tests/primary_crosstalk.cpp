#include "../src/engine.hpp"
#include <complex>
#include <iostream>
using namespace e26e27;
constexpr double fs=44100,pi=3.141592653589793;
int main(){
 std::cout<<"Hz,input_dBu,driven_channel,mode,GR_dB,driven_peak,quiet_peak,crosstalk_dB,phase_deg,quiet_RMS_dBFS\n";
 for(double hz:{20.,100.,1000.,5000.,10000.,20000.})for(int side:{0,1})for(bool compress:{false,true}){
  Engine<2,3> e;e.reset(fs);Parameters p;p.noise=false;p.threshold=compress?-30:-11;p.ratio=1;p.attack=4;p.release=0;e.prime(p);
  double lev=compress?0:-14;std::complex<double>a{},b{};double ss=0,dc=0,gr=0;int m=int(fs*.5);
  for(int i=0;i<4*m;++i){float x=float(amp(lev)*sin(2*pi*hz*i/fs)),l=side?0:x,r=side?x:0;e.process(l,r,p);
   if(i>=3*m){auto z=std::polar(2./m,-2*pi*hz*i/fs);float v=side?r:l,q=side?l:r;a+=double(v)*z;b+=double(q)*z;ss+=q*q/m;dc+=q/m;gr+=e.reduction()/m;}}
  std::cout<<hz<<","<<lev+18<<","<<(side?"R":"L")<<","<<(compress?"GR":"no_GR")<<","<<gr<<","<<abs(a)<<","<<abs(b)<<","<<db(abs(b/a))<<","<<arg(b/a)*180/pi<<","<<db(sqrt(std::max(0.,ss-dc*dc)))<<"\n";
 }
}
