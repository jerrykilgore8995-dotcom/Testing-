#include "../src/engine.hpp"
#include <iostream>
#include <chrono>
#include <random>
#include <iomanip>
#include <algorithm>
#include <vector>
#ifdef __linux__
#include <time.h>
#endif
using namespace e26e27;
double threadMilliseconds(){
#ifdef __linux__
    timespec t{};clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return 1000.*t.tv_sec+1.e-6*t.tv_nsec;
#else
    return 0.;
#endif
}
template<int M,int V=0>
void run(int n,int ratio=1,int specimen=3,int hp=0) {
  Engine<M,V> e;e.reset(44100);Parameters p;p.threshold=-18;p.attack=3;p.release=4;p.ratio=ratio;p.vcaSpecimen=specimen;p.sidechainHPF=hp;e.prime(p);
  std::mt19937 rng(123);std::uniform_real_distribution<float> d(-.8f,.8f);
  double total=0.,worst=0.,acc=0.,cpuTotal=0.,cpuWorst=0.;std::vector<double> times;int misses=0;
  for(int b=0;b<600;++b){
    std::array<float,512> l{},r{};for(int i=0;i<n;++i){l[i]=d(rng);r[i]=d(rng);}
    auto t=std::chrono::steady_clock::now();double cpu=threadMilliseconds();
    for(int i=0;i<n;++i){e.process(l[i],r[i],p);acc+=l[i]+r[i];}
    double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();
    cpu=threadMilliseconds()-cpu;cpuTotal+=cpu;cpuWorst=std::max(cpuWorst,cpu);
    total+=ms;worst=std::max(worst,ms);times.push_back(ms);if(ms>1000.*n/44100.)++misses;
  }
  std::sort(times.begin(),times.end());
  std::cout<<(V?2+V:M)<<","<<ratio<<","<<specimen<<","<<hp<<","<<n<<","<<total/600<<","<<worst<<","<<times[593]<<","<<misses<<","<<e.reduction()<<","<<acc<<","<<cpuTotal/600<<","<<cpuWorst<<"\n";
}
int main(){std::cout<<"engine,ratio_index,vca_specimen,sidechain_hpf,block,mean_ms,max_ms,p99_ms,deadline_misses_of_600,final_GR_db,checksum,mean_thread_CPU_ms,max_thread_CPU_ms\n";for(int r:{1,2})for(int n:{256,512}){for(int m:{3,2,4})run<2,3>(n,r,m);}for(int m:{3,2,4})run<2,3>(512,1,m,3);}
