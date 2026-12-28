#include "../src/engine.hpp"
#include <iostream>
#include <random>
#include <cmath>
using namespace e26e27;
template<int M>bool stress(){
 Engine<M> e;
 std::mt19937 rng(1461);std::uniform_real_distribution<float> dist(-1.f,1.f);
 for(double rate:{44100.,48000.,96000.}){
  e.reset(rate);Parameters p;
  for(int b=0;b<160;++b){
   p.threshold=-41.+30.*(b%11)/10.;p.makeup=15.*(b%7)/6.;
   p.ratio=b%3;p.attack=b%6;p.release=b%5;p.noise=b%2!=0;p.mix=b%4==0;p.bypass=b%8==0;
   for(int i=0;i<256;++i){
    float l=dist(rng),r=dist(rng);e.process(l,r,p);
    if(!std::isfinite(l)||!std::isfinite(r)||std::abs(l)>10||std::abs(r)>10){std::cout<<M<<","<<rate<<",FAIL,"<<b<<","<<i<<"\n";return false;}
   }
  }
  std::cout<<M<<","<<rate<<",PASS\n";
 }
 return true;
}
int main(){bool a=stress<0>(),b=stress<1>(),c=stress<2>();return a&&b&&c?0:1;}
