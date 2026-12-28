#include "../src/engine.hpp"
#include <iostream>
#include <iomanip>
#include <cmath>
#include <complex>
#include <random>
using namespace e26e27;
constexpr double pi=3.14159265358979323846,fs=44100.;
template<int M>void tests(){
   Engine<M,3> e;e.reset(fs);Parameters p;p.noise=true;p.threshold=-11.;e.prime(p);
   double ss=0,h60c=0,h60s=0,h120c=0,h120s=0;int n=44100*2;
   for(int i=0;i<n*2;i++){float l=0,r=0;e.process(l,r,p);if(i>=n){ss+=l*l;h60c+=l*cos(i*2*pi*60/fs);h60s+=l*sin(i*2*pi*60/fs);h120c+=l*cos(i*2*pi*120/fs);h120s+=l*sin(i*2*pi*120/fs);}}
   std::cout<<M<<",noise_RMS_dBFS,"<<db(sqrt(ss/n))<<"\n";
   std::cout<<M<<",hum60_peak_dBFS,"<<db(2*hypot(h60c,h60s)/n)<<"\n";
   std::cout<<M<<",hum120_peak_dBFS,"<<db(2*hypot(h120c,h120s)/n)<<"\n";
   // Check all detents with a 1k sine step and peak post-step GR.
   p.noise=false;p.threshold=-26;p.ratio=1;p.release=0;
   for(int atk=0;atk<6;atk++){e.reset(fs);p.attack=atk;e.prime(p);double settled=0;double gr[44100]{};
       for(int i=0;i<44100;i++){float l=float(amp(-10.)*sin(i*2*pi*1000/fs)),r=l;e.process(l,r,p);gr[i]=e.reduction();if(i>40000)settled+=gr[i]/4099.;}
       int t=0;while(t<44100 && gr[t]<settled*.6321205588)t++;
       std::cout<<M<<",attack_"<<atk<<"_63percent_ms,"<<t/fs*1000<<"\n";}
   p.attack=3;
   for(int rel=0;rel<5;rel++){e.reset(fs);p.release=rel;e.prime(p);double gr0=0;for(int i=0;i<44100;i++){float l=float(amp(-10.)*sin(i*2*pi*1000/fs)),r=l;e.process(l,r,p);gr0=e.reduction();}
       int i=0;for(;i<441000;i++){float l=0,r=0;e.process(l,r,p);if(e.reduction()<gr0*.3678794412)break;}
       std::cout<<M<<",release_"<<rel<<"_37percent_ms,"<<i/fs*1000<<"\n";}
}
int main(){std::cout<<"engine,metric,value\n";tests<2>();}
