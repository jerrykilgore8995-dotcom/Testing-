// Whole-engine steady state Fourier analysis. Noise off, coherent 100/1000/5000 Hz.
#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <iostream>
#include <iomanip>
#include <complex>
using namespace e26e27;
template<int V> void test(){
 constexpr int fs=44100,N=4410;
 const double pi=3.14159265358979323846;
 for(int f:{100,1000,5000})for(int dbu:{0,4,12})for(int compression:{0,1}){
   Engine<2,V> e;e.reset(fs);Parameters p;p.noise=false;p.threshold=compression?(-23.+dbu):-11.;p.holdControl=!compression;p.ratio=1;p.attack=3;p.release=3;e.prime(p);
   double A=amp(dbu-18),gr=0;
   std::array<std::array<std::complex<double>,21>,2> h{};
   std::array<double,2>dc{};
   for(int i=0;i<fs/2+N;i++){
     float l=A*std::sin(2*pi*f*i/fs),r=l;e.process(l,r,p);
     if(i>=fs/2){gr+=e.reduction();double y[]={l,r};auto w=std::polar(1.,-2*pi*f*i/fs);auto z=w;
       for(int k=0;k<2;k++)dc[k]+=y[k];
       for(int k=1;k<=std::min(20,(fs/2-1)/f);k++,z*=w){h[0][k]+=double(l)*z;h[1][k]+=double(r)*z;}
     }
   }
   for(int j=0;j<2;j++){
     double fund=std::abs(h[j][1]),thd=0;for(int k=2;k<=std::min(20,(fs/2-1)/f);k++)thd+=std::norm(h[j][k]/fund);
     std::cout<<(V==3?"variance_1to3pct":V==2?"variance_1pct":V==1?"variance_2to5pct":"matched")<<","<<f<<","<<dbu<<","<<compression<<","<<j<<","<<gr/N<<","<<db(fund*2/N/A)<<","<<db(std::abs(h[j][2])/fund)<<","<<db(std::abs(h[j][3])/fund)<<","<<100*std::sqrt(thd)<<","<<dc[j]/N*8.7067<<"\n";
   }
 }
}
int main(){std::cout<<"variant,hz,input_dbu,compression_enabled,channel,mean_meter_gr_db,fund_gain_db,K2_db_relative_fund,K3_db_relative_fund,thd_percent,dc_volts\n";test<3>();}
