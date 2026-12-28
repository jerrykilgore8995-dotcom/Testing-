#include "../src/engine.hpp"
#include <complex>
#include <iostream>
using namespace e26e27;
constexpr double fs=44100.,pi=3.14159265358979323846;
template<int V>void run(){
 for(int rat=0;rat<4;rat++)for(int level:{-54,-40,-30,-20,-10,0}) {
  Engine<2,V> e;e.reset(fs);Parameters p;p.ratio=rat;p.threshold=-41;p.attack=3;p.release=3;p.noise=false;e.prime(p);
  double g=0;std::complex<double> y{},x{},rot=std::polar(1.,-2*pi*1000/fs),w(1,0);
  for(int i=0;i<26460;++i){double v=amp(level)*sin(i*2*pi*1000/fs);float l=v,r=l;e.process(l,r,p);if(i>=22050){g+=e.reduction();y+=double(l)*w;x+=v*w;}w*=rot;}
  double gain=db(std::abs(y/x));std::cout<<(V==3?"variance_1to3pct":V==2?"variance_1pct":V==1?"variance_2to5pct":"matched")<<","<<rat<<","<<p.threshold<<","<<level<<","<<g/4410<<","<<gain<<"\n";
 }
}
int main(){std::cout<<"variant,ratio_index,threshold,level_dbfs,meter_gr_db,fund_gain_db\n";run<3>();}
