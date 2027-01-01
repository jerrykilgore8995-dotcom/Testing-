#include "Circuit_pass3.hpp"
#include <chrono>
#include <cmath>
#include <iostream>
#include <cstdlib>
int main(int argc,char**argv){
  auto rate=argc>1?std::atof(argv[1]):44100.;
  auto n=argc>2?std::atoi(argv[2]):512;
  auto gain=argc>3?std::atof(argv[3]):.01;
  mkii::native::Solver s;
  if(!s.prepare(rate)){std::cerr<<"Native prepare failed\n";return 2;}
  auto t0=std::chrono::steady_clock::now();
  double energy=0;
  for(int i=0;i<n;++i){double u=gain*std::sin(2*3.141592653589793*1000*i/rate);double y=s.step(u,1.228,1,0);if(!std::isfinite(y))return 3;energy+=y*y;std::cerr<<i<<","<<y<<"\n";}
  auto dur=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
  std::cout<<"{\"rate\":"<<rate<<",\"samples\":"<<n<<",\"input_pk\":"<<gain<<",\"failures\":"<<s.failures()<<",\"fallbacks\":"<<s.fallbackCount()<<",\"refinements\":"<<s.refinedSamples()<<",\"RMS\":"<<std::sqrt(energy/n)<<",\"runtime_ms\":"<<1000*dur<<",\"realtime_factor\":"<<dur*rate/n<<"}\n";
  return s.failures()?1:0;
}
