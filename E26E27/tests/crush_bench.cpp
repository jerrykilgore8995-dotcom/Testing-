#define E26_TEST_COMPONENTS
#include "../src/engine.hpp"
#include <iostream>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <vector>
#include <algorithm>
#ifdef __linux__
#include <time.h>
#endif
using namespace e26e27;
double cpu(){
#ifdef __linux__
    timespec t{};clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return 1000.*t.tv_sec+1.e-6*t.tv_nsec;
#else
    return 0.;
#endif
}
int main(int argc,char** argv){
    const int onlyRate=argc>1?std::atoi(argv[1]):0;const int B=argc>2?std::max(100,std::atoi(argv[2])):160;const int ratio=argc>3?std::clamp(std::atoi(argv[3]),0,3):2;
    std::cout<<"rate,specimen,mode,ratio,block,mean_ms,p99_ms,max_ms,mean_thread_ms,max_thread_ms,deadline_misses,blocks,solver_failures\n";
    for(int rate:{44100,48000,96000})if(!onlyRate||rate==onlyRate)for(int spec:{3,2,4})for(int m:{0,1,2,3}){
        constexpr int N=512;Engine<2,3> e;Parameters p;p.vcaSpecimen=spec;p.crushMode=m;p.threshold=-18;p.ratio=ratio;p.attack=3;p.release=4;p.sidechainHPF=3;p.noise=true;e.reset(rate);e.prime(p);
        uint32_t state=123;double acc=0,cpuTotal=0,cpuMax=0,wall=0;int misses=0;std::vector<double> times;times.reserve(B);
        auto rand=[&](){state^=state<<13;state^=state>>17;state^=state<<5;return (double(state)*2.3283064365386963e-10-.5)*1.6;};
        for(int b=0;b<B;++b){float l[N],r[N];for(int i=0;i<N;++i){l[i]=float(rand());r[i]=float(rand());}
            auto start=std::chrono::steady_clock::now();double c=cpu();
            for(int i=0;i<N;++i){e.process(l[i],r[i],p);acc+=l[i]+r[i];}
            c=cpu()-c;cpuTotal+=c;cpuMax=std::max(cpuMax,c);
            double t=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();wall+=t;times.push_back(t);misses+=t>1000.*N/rate;
        }
        std::sort(times.begin(),times.end());const auto& q=e.crushForTest();
        std::cout<<rate<<','<<spec<<','<<m<<","<<std::array<const char*,4>{"2:1","4:1","10:1","1.5:1"}[ratio]<<",512,"<<wall/B<<','<<times[B*99/100]<<','<<times.back()<<','<<cpuTotal/B<<','<<cpuMax<<','<<misses<<','<<B<<','<<q.ch[0].fet.failures+q.ch[1].fet.failures<<std::endl;
        if(!std::isfinite(acc))return 1;
    }
}
