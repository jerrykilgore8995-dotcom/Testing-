#ifdef HAIRBALL_REFERENCE_BENCH
#include "native_mna_hairball_reference.hpp"
#else
#include "native_mna.hpp"
#endif
#include "oversampling.hpp"
#include <chrono>
#include <iostream>
#include <iomanip>
#include <memory>
#include <vector>
#include <algorithm>
#include <ctime>
#include <atomic>
#include <fstream>
#include <immintrin.h>
using Core=native1176::Solver;using OS=native1176::Oversampler<Core>;
int main(int argc,char**argv){
  const int factor=atoi(argv[1]), noise=atoi(argv[2]), N=argc>4?atoi(argv[4]):160, B=512;
  _mm_setcsr(_mm_getcsr()|0x8040);constexpr double sr=44100., pi=3.14159265358979323846;
  const int ratio=argc>5?atoi(argv[5]):20;const double freq=argc>6?atof(argv[6]):2000;
  auto core=std::make_unique<Core>(sr*factor);
  if(!core->initializeControls(.8893860075214736,.077957412858481706,1,0,ratio?ratio:4,true,ratio==0))return 2;
  core->enableNoise(noise);
#ifndef HAIRBALL_REFERENCE_BENCH
  core->setFactorAge(argc>3?atoi(argv[3]):4);
#endif
  OS dsp(*core,factor);
  double meter=0,coeff=1.-std::exp(-1./(.065*sr));int n=0;
  std::vector<double> ms;float samples[B];double energy=0;
  std::ofstream trace;if(argc>7){trace.open(argv[7]);trace<<std::setprecision(10);}
  std::atomic<float> vu{0},gr{0};std::atomic<int> unresolved{0};double cpuTotal=0;
  for(int b=-32;b<N;b++){
    for(int j=0;j<B;j++,n++)samples[j]=float(.6836719367*sin(2*pi*freq*n/sr)*((b/16)%2==1?.1:1));
    auto start=std::chrono::steady_clock::now();auto cpu=std::clock();energy=0;
    for(int j=0;j<B;j++){
      double y=dsp.process(samples[j]);energy+=y*y;samples[j]=float(y/13.797);
      meter+=coeff*(core->meterVolts()-meter);
    }
    unresolved.store(core->fails());vu.store(float(20*std::log10(std::max(std::sqrt(energy/B)/.775,1e-12))));
    gr.store(float(20*std::log10(std::max(1.e-6,meter/(3900.*9.927236447904545e-5)))));
    double elapsed=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
    if(b>=0&&trace){for(int j=0;j<B;j++)trace<<samples[j]<<"\n";}
    if(b>=0){ms.push_back(elapsed);cpuTotal+=1000.*(std::clock()-cpu)/CLOCKS_PER_SEC;}
  }
  double sum=0;int over=0;for(double v:ms){sum+=v;over+=v>1000.*B/sr;}
  std::sort(ms.begin(),ms.end());
  std::cout<<std::fixed<<std::setprecision(3)<<"Ratio "<<ratio<<" Frequency "<<freq<<" OS "<<factor<<" Noise "<<noise<<" Blocks "<<N<<" avg_ms "<<sum/N<<" CPU_ms "<<cpuTotal/N<<" p95_ms "<<ms[int(.95*N)-1]<<" worst_ms "<<ms.back()<<" over_budget "<<over<<" failures "<<core->fails()<<" iterations "<<core->iters()<<" retries "<<core->fallbacks()<<" latency_samples "<<OS::latency(factor)<<"\n";
}
