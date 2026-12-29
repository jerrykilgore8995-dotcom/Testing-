#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <cmath>
using namespace e26e27;
int main(int argc,char**argv){
 if(argc<7){std::cerr<<"usage: specimen(3=E,2=G,0=matched,4=X) Hz dBu GR_or_threshold makeup_dB noise [render_seconds]\n";return 1;}
 int specimen=atoi(argv[1]);if(specimen!=0&&specimen!=2&&specimen!=3&&specimen!=4)return 1;double hz=atof(argv[2]),level=atof(argv[3]),gr=atof(argv[4]),mk=atof(argv[5]);bool noise=atoi(argv[6]);
 const double fs=44100.;Engine<2,3> e;e.reset(fs);
 Parameters p;p.attack=4;p.release=4;p.ratio=1;p.noise=noise;p.mix=false;p.vcaSpecimen=specimen;
 p.threshold=gr?(gr<0?gr:-30):-11;p.holdControl=!gr&&hz>0;p.makeup=mk;e.prime(p);
 const double peak=std::pow(10.,(level-18.)/20.);
 const int n=hz==0?220500:(argc>7?int(44100*atof(argv[7])):132300);
 double sumGR=0;
 for(int i=0;i<n;++i){
  float l=hz==0?0.f:float(peak*std::sin(2*3.14159265358979323846*hz*i/fs)),r=l;
  e.process(l,r,p);
  if(i>=n-44100*(hz==0?4:1)){fwrite(&l,sizeof(l),1,stdout);fwrite(&r,sizeof(r),1,stdout);sumGR+=e.reduction();}
 }
 std::cerr<<sumGR/(44100*(hz==0?4:1))<<"\n";
}
