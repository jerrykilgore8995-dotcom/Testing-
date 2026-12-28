#include "../src/engine.hpp"
#include <iostream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <iomanip>
using namespace e26e27;
constexpr double fs=44100.,pi=3.14159265358979323846;
constexpr int pre=4410,post=22050;
template<int M> double run(double level,double hz,int atk,bool crest,std::vector<double>* trace=nullptr){
  Engine<M,3> e;e.reset(fs);Parameters p;p.threshold=-26;p.ratio=1;p.release=3;p.attack=atk;p.noise=false;e.prime(p);
  double gr=0;int count=0;
  if(trace)trace->clear();
  double a=amp(level),b=a*.01;
  for(int i=-pre;i<post;++i){
    double x=(i>=0?a:b)*std::sin(2*pi*hz*i/fs+(crest?pi/2:0));
    float l=float(x),r=l;e.process(l,r,p);
    if(i>=0 && trace)trace->push_back(e.reduction());
    if(i>=post-4410){gr+=e.reduction();++count;}
  }
  return gr/count;
}
double cross(const std::vector<double>& t,double target){
  for(size_t i=0;i<t.size();++i)if(t[i]>=target){
    if(i==0)return 0.;
    double f=(target-t[i-1])/(t[i]-t[i-1]);
    return (double(i-1)+f)*1000/fs;
  }
  return -1;
}
template<int M> void test(double hz,double target){
 for(int atk=0;atk<6;++atk){
   double lo=-35,hi=-4;
   for(int j=0;j<10;++j){
      double mid=(lo+hi)*.5;
      if(run<M>(mid,hz,atk,false)<target)lo=mid;else hi=mid;
   }
   double level=(lo+hi)*.5;
   for(bool crest:{false,true}){
      std::vector<double> t;double steady=run<M>(level,hz,atk,crest,&t);
      double a=cross(t,steady*.1),b=cross(t,steady*.6321205588),c=cross(t,steady*.9);
      // Internal gain reduction follows the interpolation input group delay,
      // half of the complete oversampling round-trip (not 90-sample plugin latency).
      double inputDelay=Engine<M,3>::latencySamples()*.5*1000/fs;
      std::cout<<M<<","<<hz<<","<<atk<<","<<(crest?"crest":"zero")<<","<<level<<","<<steady<<","<<a<<","<<b<<","<<c<<","<<std::max(0.,b-inputDelay)<<","<<c-a<<","<<inputDelay<<std::endl;
   }
 }
}
int main(int argc,char**argv){
 std::cout<<"engine,Hz,attack_index,step_phase,level_dBFS,settled_GR_dB,t10_raw_ms,t63_raw_ms,t90_raw_ms,t63_input_delay_removed_ms,t10_90_ms,input_group_delay_ms\n";
 double hz=argc>1?std::stod(argv[1]):1000;
 double target=argc>2?std::stod(argv[2]):10.;
 test<2>(hz,target);
}
