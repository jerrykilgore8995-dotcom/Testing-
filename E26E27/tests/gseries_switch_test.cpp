#include "../src/engine.hpp"
#include <iostream>
#include <cmath>
#include <cstdlib>
using namespace e26e27;
static void check(bool good,const char* msg){if(!good){std::cerr<<msg<<'\n';std::exit(1);}}
int main(){
    Engine<2,3> e,g,mixed;Parameters p;p.threshold=-22;p.attack=4;p.release=4;p.noise=false;p.mix=false;
    auto q=p;q.vcaSpecimen=2;
    e.reset(44100);e.prime(p);g.reset(44100);g.prime(q);mixed.reset(44100);mixed.prime(p);
    auto r=p;double difference=0.,maxJump=0.;float prev=0;double largestGRstep=0.,priorGR=0.;
    for(int i=0;i<44100;++i){
        if(i==11025)r=q;
        if(i==33075)r=p;
        auto x=.25f*float(std::sin(2.*3.141592653589793*1000.*i/44100.));
        float l=x,b=x,h=x,j=x,s=x,t=x;e.process(l,b,p);g.process(h,j,q);mixed.process(s,t,r);
        check(std::isfinite(s)&&std::isfinite(t)&&std::isfinite(mixed.reduction()),"Nonfinite switching output");
        if(i<11025)check(l==s&&b==t,"Default mode differs from E");
        if(i>20000&&i<30000)difference+=std::abs(l-h);
        if(i>0){maxJump=std::max(maxJump,double(std::abs(s-prev)));largestGRstep=std::max(largestGRstep,std::abs(mixed.reduction()-priorGR));}
        prev=s;priorGR=mixed.reduction();
    }
    check(difference>0.0001,"No actual difference between specs");
    check(maxJump<.20,"Unexpected switching/output discontinuity");
    std::cout<<"PASS; E/G different; retained envelope, finite outputs. Max sample jump "<<maxJump<<", max GR step "<<largestGRstep<<" dB\n";
}
