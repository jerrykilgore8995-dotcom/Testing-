#include "../src/engine.hpp"
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <stdexcept>
#include <iostream>
using namespace e26e27;
int main(int argc,char**argv){
 if(argc!=7)return 2;
 const int mode=std::atoi(argv[1]),ratio=std::atoi(argv[2]),attack=std::atoi(argv[3]),release=std::atoi(argv[4]);
 FILE* in=fopen(argv[5],"rb");FILE* out=fopen(argv[6],"wb");if(!in||!out)return 3;
 std::vector<float>x(30*44100); size_t n=fread(x.data(),sizeof(float),x.size(),in);fclose(in);
 Engine<2,3> e;e.reset(44100);Parameters p;p.threshold=-22.;p.ratio=ratio;p.attack=attack;p.release=release;p.noise=false;p.mix=false;p.vcaSpecimen=mode;e.prime(p);
 for(size_t i=0;i<n+e.latencySamples();++i){
  float l=i<n?x[i]:0.f,r=0.f;e.process(l,r,p);if(i>=e.latencySamples())fwrite(&l,sizeof(float),1,out);
 }
 fclose(out);
}
