// Tests of the production 4x engine, including both phase and linear mixing.
#define E26_TEST_FIXED_CONTROL
#include "../src/engine.hpp"
#include <complex>
#include <vector>
#include <iostream>
#include <iomanip>
#include <cstdlib>
#include <chrono>
using namespace e26e27;
using Complex=std::complex<double>;
constexpr double pi=3.14159265358979323846;
void require(bool test,const char* message){if(!test){std::cerr<<message<<'\n';std::exit(1);}}
struct Tone {Complex left{},right{};double gr=0.;};
Tone measure(double rate,int mode,double blend,double freq,bool compress){
    Engine<2,3> e;Parameters p;p.noise=false;p.vcaSpecimen=mode;p.blend=blend;p.threshold=compress?-33:-11;
    p.attack=4;p.release=4;p.holdControl=!compress;e.reset(rate);e.prime(p);
    Tone t;Complex ref{};int n=int(rate*.6);double level=compress?.35:.03;
    for(int i=0;i<n;++i){
        const double angle=2*pi*freq*i/rate;float l=float(level*std::sin(angle)),r=l;
        e.process(l,r,p);require(std::isfinite(l)&&std::isfinite(r),"Nonfinite output");
        if(i>=n/2){auto z=std::polar(1.,-angle);ref+=level*std::sin(angle)*z;t.left+=double(l)*z;t.right+=double(r)*z;t.gr+=e.reduction();}
    }
    auto delay=std::polar(1.,2*pi*freq*e.latencySamples()/rate);
    t.left=t.left/ref*delay;t.right=t.right/ref*delay;t.gr/=n-n/2;return t;
}
int main(int argc,char** argv){
    double rate=argc>1?std::atof(argv[1]):44100.;
    std::cout<<"sample_rate,mode,compression,freq_hz,channel,wet_db,dry_db,phase_difference_deg,half_mix_cancellation_db,gr_db\n"<<std::setprecision(9);
    double worstPhase=0,worstLoss=0;
    for(int mode:{3,2,4})for(bool compress:{false,true})for(double f:{20.,50.,100.,200.,1000.,5000.,10000.,15000.,20000.}){
        if(f>=rate*.49)continue;
        auto wet=measure(rate,mode,1.,f,compress),dry=measure(rate,mode,0.,f,compress);
        for(int ch=0;ch<2;++ch){
            Complex w=ch?wet.right:wet.left,d=ch?dry.right:dry.left;
            double ph=std::arg(w/d)*180/pi;
            double loss=db(std::abs(w+d)/(std::abs(w)+std::abs(d)));
            worstPhase=std::max(worstPhase,std::abs(ph));worstLoss=std::max(worstLoss,-loss);
            std::cout<<rate<<','<<mode<<','<<compress<<','<<f<<','<<ch<<','<<db(std::abs(w))<<','<<db(std::abs(d))<<','<<ph<<','<<loss<<','<<wet.gr<<'\n';
            require(std::abs(ph)<10.&&loss>-.05,"Parallel reference phase mismatch");
        }
    }
    // Actual interpolation under stereo compression, fixed endpoints,
    // dry immunity to dynamics/HPF/noise, and raw bypass.
    for(int mode:{3,2,4}){
        Engine<2,3> wet,dry,half,other,bypass;
        Parameters p;p.vcaSpecimen=mode;p.threshold=-33;p.noise=false;p.makeup=7.;p.ratio=1;
        auto d=p;d.blend=0;auto h=p;h.blend=.5;auto o=d;o.threshold=-11;o.makeup=0;o.noise=true;o.sidechainHPF=3;
        auto b=h;b.bypass=true;
        for(auto* e:{&wet,&dry,&half,&other,&bypass})e->reset(rate);
        wet.prime(p);dry.prime(d);half.prime(h);other.prime(o);bypass.prime(b);
        std::vector<float> historyL,historyR;double maxError=0;
        for(int i=0;i<12000;++i){
            float a=float(.27*std::sin(2*pi*137*i/rate)+.14*std::sin(2*pi*4900*i/rate));
            float c=float(.22*std::cos(2*pi*83*i/rate)+.12*std::sin(2*pi*7121*i/rate));
            historyL.push_back(a);historyR.push_back(c);
            float wl=a,wr=c,dl=a,dr=c,hl=a,hr=c,ol=a,orr=c,bl=a,br=c;
            wet.process(wl,wr,p);dry.process(dl,dr,d);half.process(hl,hr,h);other.process(ol,orr,o);bypass.process(bl,br,b);
            maxError=std::max({maxError,std::abs(hl-.5*(wl+dl)),std::abs(hr-.5*(wr+dr))});
            require(dl==ol&&dr==orr,"Dry depends on compressor controls/noise");
            const auto delay=bypass.latencySamples();
            require(bl==(i>=delay?historyL[i-delay]:0.f)&&br==(i>=delay?historyR[i-delay]:0.f),"Raw bypass/latency changed");
            require(wet.reduction()==half.reduction()&&wet.reduction()==dry.reduction(),"Blend affects detector");
        }
        require(maxError<2.e-6,"Blend not linear");
        std::cerr<<"Mode "<<mode<<": maximum linear mix error "<<maxError<<"\n";
        for(int i=0;i<4096;++i){float l=.2f*std::sin(i*.045),r=-l;h.blend=(i/257)%2?1.:0.;half.process(l,r,h);require(std::isfinite(l)&&std::abs(l)<2&&std::isfinite(r),"Blend automation instability");}
    }
    std::cerr<<"PASS: worst phase "<<worstPhase<<" degrees, worst half-mix cancellation "<<worstLoss<<" dB; interpolation, bypass, automation and isolation.\n";
}
