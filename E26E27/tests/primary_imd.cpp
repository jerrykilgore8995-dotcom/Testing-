#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <complex>
#include <iostream>
#include <cmath>
using namespace e26e27;
constexpr double fs=44100.,pi=3.14159265358979323846;
void measure(double level,double hz,bool imd=false){
 Engine<2,3> e;e.reset(fs);Parameters p;p.noise=false;p.threshold=-11;p.attack=3;p.release=0;p.holdControl=true;e.prime(p);
 double a=amp(level),sum=0;
 // use 1s coherent DFT of output with constant VCA voltage for comparison only
 std::array<std::complex<double>,25> h{},w{},rot{};
 std::array<double,25> freq{};
 if(!imd){for(int k=1;k<21;k++)freq[k]=k*hz;}
 else{
   freq[1]=7000; int j=2;
   for(int k=1;k<=4;++k){freq[j++]=7000-60*k;freq[j++]=7000+60*k;}
 }
 for(int k=1;k<25;k++){w[k]=1.;rot[k]=std::polar(1.,-2*pi*freq[k]/fs);}
 for(int i=0;i<88200;i++){double t=i/fs;double v=imd?a*(.8*sin(2*pi*60*t)+.2*sin(2*pi*7000*t)):a*sin(2*pi*hz*t);float l=v,r=l;e.process(l,r,p);if(i>=44100){for(int k=1;k<25;k++)if(freq[k]>0 && freq[k]<22050){h[k]+=double(l)*w[k];w[k]*=rot[k];}}}
 double s=0;for(int k=2;k<25;k++)if(freq[k]>0 && freq[k]<22050)s+=std::norm(h[k]/h[1]);
 std::cout<<level<<","<<hz<<","<<100*sqrt(s)<<","<<db(std::abs(h[1])*2/44100/(a*(imd?.2:1)))<<","<<db(abs(h[2]/h[1]))<<","<<db(abs(h[3]/h[1]))<<"\n";
}
int main(){
 std::cout<<"input_dBFS,Hz,THD_or_IMD_pct,gain_dB,K2_or_lower_sideband,K3_or_upper_sideband\n";
 for(double level:{-24.,-18.,-14.,-10.,-6.,0.,2.,4.,6.,8.,10.})measure(level,1000.);
 for(double level:{-14.,0.,4.,6.,8.})measure(level,100.,false);
 for(double level:{-14.,0.,4.})measure(level,7000.,true);
}
