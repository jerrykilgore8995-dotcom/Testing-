#include "../src/engine.hpp"
#include <iostream>
#include <chrono>
#include <random>
#include <iomanip>
using namespace e26e27;
template<int M,int V=0>
void run(int n) {
  Engine<M,V> e;e.reset(44100);Parameters p;p.threshold=-18;p.attack=3;p.release=4;e.prime(p);
  std::mt19937 rng(123);std::uniform_real_distribution<float> d(-.8f,.8f);
  double total=0.,worst=0.,acc=0.;
  for(int b=0;b<600;++b){
    std::array<float,512> l{},r{};for(int i=0;i<n;++i){l[i]=d(rng);r[i]=d(rng);}
    auto t=std::chrono::steady_clock::now();
    for(int i=0;i<n;++i){e.process(l[i],r[i],p);acc+=l[i]+r[i];}
    double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();
    total+=ms;worst=std::max(worst,ms);
  }
  std::cout<<(V?2+V:M)<<","<<n<<","<<total/600<<","<<worst<<","<<e.reduction()<<","<<acc<<"\n";
}
int main(){std::cout<<"engine,block,mean_ms,max_ms,final_GR_db,checksum\n";for(int n:{256,512}){run<0>(n);run<1>(n);run<2>(n);run<2,1>(n);run<2,2>(n);}}
