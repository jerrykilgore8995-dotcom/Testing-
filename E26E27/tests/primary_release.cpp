#include "../src/engine.hpp"
#include <iostream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <iomanip>
using namespace e26e27;
constexpr double fs=44100.,pi=3.14159265358979323846;
constexpr int pre=44100,post=fs*5;
template<int M> double run(double level,int rel,std::vector<double>* trace=nullptr){
  Engine<M,3> e;e.reset(fs);Parameters p;p.threshold=-26;p.ratio=1;p.release=rel;p.attack=4;p.noise=false;e.prime(p);
  double gr=0;int count=0;
  if(trace)trace->clear();
  double a=amp(level),b=a*.01;
  for(int i=-pre;i<(trace?post:0);++i){
    double x=(i<0?a:b)*std::sin(2*pi*1000*i/fs);
    float l=float(x),r=l;e.process(l,r,p);
    if(i>=0 && trace)trace->push_back(e.reduction());
    if(i<0 && i>=-4410){gr+=e.reduction();++count;}
  }
  return gr/count;
}
double cross(const std::vector<double>& t,double target){
 for(size_t i=0;i<t.size();++i)if(t[i]<=target){
  if(i==0)return 0.;
  double f=(t[i-1]-target)/(t[i-1]-t[i]);
  return (double(i-1)+f)*1000/fs;
 }
 return -1;
}
int main(){
 std::cout<<"release_index,input_dBFS,settled_GR_dB,t50_recovery_ms,t63_recovery_ms,t90_recovery_ms,t95_recovery_ms,t99_recovery_ms,input_delay_ms\n";
 for(int rel=0;rel<4;++rel){
   double lo=-35,hi=-2;
   for(int j=0;j<13;++j){double mid=(lo+hi)*.5;if(run<2>(mid,rel)<10)lo=mid;else hi=mid;}
   double level=(lo+hi)*.5;std::vector<double> t;double g=run<2>(level,rel,&t);
   double delay=Engine<2,3>::latencySamples()*.5*1000/fs;
   std::cout<<rel<<","<<std::setprecision(8)<<level<<","<<g;
   for(double frac:{.5,0.3678794411714423,.1,.05,.01})std::cout<<","<<std::max(0.,cross(t,g*frac)-delay);
   std::cout<<","<<delay<<std::endl;
 }
}
