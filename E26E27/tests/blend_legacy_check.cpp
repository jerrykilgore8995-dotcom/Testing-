#include "engine.hpp"
#include <cstdio>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <chrono>
using namespace e26e27;
int main(){
 for(int mode:{3,2,4}){
  Engine<2,3> e;Parameters p;p.vcaSpecimen=mode;p.noise=true;p.threshold=-33;p.attack=4;p.makeup=4.;p.sidechainHPF=2;e.reset(44100);e.prime(p);
  uint64_t hash=14695981039346656037ull;
  auto start=std::chrono::steady_clock::now();
  for(int i=0;i<512*120;++i){float l=.35f*std::sin(i*.015)+.03f*std::cos(i*.73),r=.31f*std::cos(i*.021)+.02f*std::sin(i*.91); e.process(l,r,p); for(float f:{l,r}){uint32_t bits; std::memcpy(&bits,&f,4);hash=(hash^bits)*1099511628211ull;}}
  double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/120.;
  std::printf("%d,%016llx,%.8f\n",mode,(unsigned long long)hash,ms);
 }
}
