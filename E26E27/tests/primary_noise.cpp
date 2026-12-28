#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <cstdio>
#include <string>
using namespace e26e27;
int main(int argc,char **argv){
 double makeup=argc>1?std::stod(argv[1]):0.;
 Engine<2,3> e;e.reset(44100.);Parameters p;p.noise=true;p.threshold=-11.;p.holdControl=true;p.makeup=makeup;e.prime(p);
 for(int i=0;i<44100*5;++i){float l=0,r=0;e.process(l,r,p);if(i>=44100){fwrite(&l,sizeof(l),1,stdout);fwrite(&r,sizeof(r),1,stdout);}}
}
