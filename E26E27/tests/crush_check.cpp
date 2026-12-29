// Primary engine regression: independent legacy reference, no added latency,
// exact zero blend and bypass, orthogonal controls, stable switching.
#define E26_TEST_COMPONENTS
#ifdef E26_LEGACY_ENGINE
#include E26_LEGACY_ENGINE
#else
#include "../src/engine.hpp"
#endif
#include <iostream>
#include <vector>
#include <cmath>
#include <cstring>
#include <cstdint>
using namespace e26e27;
void require(bool v,const char* message){if(!v){std::cerr<<message<<'\n';std::exit(1);}}
using Stereo=std::array<float,2>;
std::vector<Stereo> render(int vca,int hpf,double blend,int mode=0,double cb=1.,bool bypass=false,bool noise=true){
    Engine<2,3> e;e.reset(44100);Parameters p;p.vcaSpecimen=vca;p.sidechainHPF=hpf;p.blend=blend;p.noise=noise;p.bypass=bypass;p.threshold=-30;
#ifndef E26_LEGACY_ENGINE
    p.crushMode=mode;p.crushBlend=cb;
#endif
    e.prime(p);std::vector<Stereo> res;res.reserve(8192);
    uint32_t st=0x12345678u;auto rand=[&](){st^=st<<13;st^=st>>17;st^=st<<5;return float((double(st)*2.3283064365386963e-10-.5)*1.2);};
    for(int i=0;i<8192;++i){float l=rand(),r=rand();e.process(l,r,p);require(std::isfinite(l)&&std::isfinite(r),"nonfinite output");res.push_back({l,r});}
    return res;
}
uint64_t hash(const std::vector<Stereo>& s){
    uint64_t h=14695981039346656037ull;
    for(auto a:s)for(float v:a){uint32_t x;std::memcpy(&x,&v,4);for(int k=0;k<4;++k){h^=(x>>(8*k))&255;h*=1099511628211ull;}}
    return h;
}
int main(int argc,char** argv){
    require(Engine<2,3>::latencySamples()==90,"latency changed");
    for(int v:{3,2,4})for(int h:{0,3})for(double b:{0.,.37,1.}){
        auto off=render(v,h,b);
        std::cout<<v<<','<<h<<','<<b<<','<<std::hex<<hash(off)<<std::dec<<'\n';
#ifndef E26_LEGACY_ENGINE
        require(off==render(v,h,b,2,0),"zero Crush blend changed old output");
        if(b==0.)require(off==render(v,h,b,2,1),"main dry changed");
        else require(off!=render(v,h,b,2,1),"Crush not processing");
#endif
    }
#ifndef E26_LEGACY_ENGINE
    require(render(3,0,1,0,1,true)==render(3,0,1,3,1,true),"raw bypass changed");
    Engine<2,3> e;Parameters p;p.noise=false;p.threshold=-25;e.reset(44100);e.prime(p);
    float old=0;double peakJump=0;uint64_t sample=0;
    for(int m:{0,1,3,2,0,3,0,2}){p.crushMode=m;for(int i=0;i<4096;++i,++sample){
        float l=.7f*std::sin(.04*sample)+.2f*std::sin(.22*sample),r=l*.3f;e.process(l,r,p);
        require(std::isfinite(l)&&std::isfinite(r),"nonfinite mode switch");peakJump=std::max(peakJump,double(std::abs(l-old)));old=l;
    }}
    // Exercise the entire rail-bounded physical cell with extreme transients.
    CrushStage stress;stress.setup(1./176400.);
    for(int i=0;i<176400;++i){
        double a=20*std::sin(i*.202)+10*std::sin(i*.017),b=-a*.8;
        stress.tick(a,b,1+(i/10000)%3,1.,17.88,-17.88,false,i==0);
        require(std::isfinite(a)&&std::isfinite(b),"overload produced nonfinite output");
        require(std::abs(a)<=17.88&&std::abs(b)<=17.88,"opamp output rail exceeded");
    }
    require(stress.ch[0].fet.failures+stress.ch[1].fet.failures==0,"overload FET convergence");
    const auto& cs=e.crushForTest();require(cs.ch[0].fet.failures+cs.ch[1].fet.failures==0,"FET convergence");
    require(peakJump<.2,"mode switch discontinuity");
    std::cerr<<"Crush switching, bypass and main/aux blend endpoints pass. Max sample step "<<peakJump<<'\n';
#endif
}
