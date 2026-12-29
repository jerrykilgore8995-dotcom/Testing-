#include "../src/engine.hpp"
#include <cstdlib>
#include <iostream>
#include <cmath>
using namespace e26e27;
static void check(bool v,const char* info){if(!v){std::cerr<<info<<'\n';std::exit(1);}}
int main(){
    Engine<2,3> e,g,x,live;
    Parameters p;p.threshold=-22;p.attack=4;p.release=4;p.noise=false;
    auto q=p;q.vcaSpecimen=2;auto r=p;r.vcaSpecimen=4;
    e.reset(44100);e.prime(p);g.reset(44100);g.prime(q);x.reset(44100);x.prime(r);live.reset(44100);live.prime(p);
    double dx=0,dg=0,maxJump=0,maxGR=0,priorGR=0;float last=0;
    auto s=p;
    for(int i=0;i<44100;++i){
        if(i==5000)s=q;if(i==10000)s=r;if(i==15000)s=p;
        if(i>=20000&&i<20500&&i%23==0)s.vcaSpecimen=(i/23)%3==0?3:(i/23)%3==1?2:4;
        if(i==22000)s=r;
        if(i==35000)s=q;if(i==40000)s=p;
        float in=.35f*float(std::sin(2.*3.141592653589793*1000.*i/44100.));
        float a=in,b=in,c=in,d=in,f=in,h=in,l=in,j=in;
        e.process(a,b,p);g.process(c,d,q);x.process(f,h,r);live.process(l,j,s);
        check(std::isfinite(l)&&std::isfinite(j)&&std::isfinite(live.reduction()),"Nonfinite switching");
        if(i<5000)check(l==a&&j==b,"E default changed");
        dx+=std::abs(f-a);dg+=std::abs(f-c);
        if(i>0){maxJump=std::max(maxJump,double(std::abs(l-last)));maxGR=std::max(maxGR,std::abs(live.reduction()-priorGR));}
        if(i==25000)check(live.reduction()>1.,"GR state lost after switching");
        last=l;priorGR=live.reduction();
    }
    check(dx>.0001&&dg>.0001,"X and E/G endpoints must differ");
    check(maxJump<.20&&maxGR<.25,"Switch discontinuity");
    std::cout<<"PASS; three endpoints distinct, rapid retargeting finite, gain reduction retained. Max sample step "<<maxJump<<" max GR step "<<maxGR<<" dB\n";
}
