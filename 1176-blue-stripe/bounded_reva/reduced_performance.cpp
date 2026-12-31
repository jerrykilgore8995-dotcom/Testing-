#include "reduced_core.hpp"
#include "../realtime/oversampling.hpp"
#include <chrono>
#include <memory>
#include <vector>
#include <iostream>
#include <iomanip>
#include <ctime>
#include <immintrin.h>
int main(int argc,char**argv){
 _mm_setcsr(_mm_getcsr()|0x8040);const int factor=atoi(argv[1]),ratio=atoi(argv[2]),blocks=argc>3?atoi(argv[3]):64,mode=argc>4?atoi(argv[4]):2;
 const double f=argc>5?atof(argv[5]):2000.,scale=argc>6?atof(argv[6]):1.,level=argc>7?atof(argv[7]):-10.;
 const double fs=44100.,amp=.601728618318971*std::pow(10.,(level+10.)/20.);
 constexpr double pi=3.14159265358979323846;
 auto core=std::make_unique<native1176::Solver>(fs*factor);core->setC1Mode(mode);core->setRecoveryScale(scale);if(!core->initializeControls(.69071484375,.08310449306347707,1,.5,ratio?ratio:4,true,ratio==0)){std::cerr<<"init fail\n";return 3;}
 core->setFactorAge(argc>8?atoi(argv[8]):12);core->enableNoise(argc>9?atoi(argv[9]):false);native1176::Oversampler<native1176::Solver> os(*core,factor);std::vector<double> times,cpuTimes;double sum=0,energy=0,cpu=0;int n=0;
 for(int b=-16;b<blocks;++b){
   auto st=std::chrono::steady_clock::now();auto cp=std::clock();double e=0;
   for(int j=0;j<512;++j,++n){double x=amp*std::sin(2*pi*f*n/fs)*(b%16<8?1.:.1);double y=os.process(x);e+=y*y;}
   double dt=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-st).count();
   if(b>=0){times.push_back(dt);sum+=dt;double ct=1000.*(std::clock()-cp)/CLOCKS_PER_SEC;cpu+=ct;cpuTimes.push_back(ct);energy+=e;}
 }
 std::sort(times.begin(),times.end());std::sort(cpuTimes.begin(),cpuTimes.end());int over=0;for(double t:times)over+=t>11.6;
 std::cout<<std::fixed<<std::setprecision(5)<<"{\"ratio\":"<<ratio<<",\"os\":"<<factor<<",\"mode\":"<<mode<<",\"frequency_hz\":"<<f<<",\"terminal_level_target_dbu\":"<<level<<",\"blocks\":"<<blocks<<",\"mean_ms\":"<<sum/blocks<<",\"cpu_ms\":"<<cpu/blocks<<",\"p95_ms\":"<<times[(95*blocks+99)/100-1]<<",\"max_ms\":"<<times.back()<<",\"max_cpu_ms\":"<<cpuTimes.back()<<",\"over_11_6_ms\":"<<over<<",\"solver_failures\":"<<core->fails()<<",\"retries\":"<<core->fallbacks()<<",\"output_rms_v\":"<<std::sqrt(energy/(512*blocks))<<"}\n";return core->fails()?4:0;
}
