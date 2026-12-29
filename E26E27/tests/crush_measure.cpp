// Offline measurement harness. Binary stereo streams analyzed by crush_measure.py.
// The actual primary 4x engine, or the standalone physical cell in volts.
#define E26_TEST_COMPONENTS
#define E26_TEST_FIXED_CONTROL
#ifdef E26_REFERENCE_ENGINE
#include E26_REFERENCE_ENGINE
#else
#include "../src/engine.hpp"
#endif
#include <iostream>
#include <cstdlib>
#include <string>
#include <chrono>
#include <vector>
using namespace e26e27;
constexpr double pi=3.14159265358979323846;
int main(int argc,char** argv){
    if(argc<10){std::cerr<<"stage|engine rate mode specimen freq dbu bass_dbu right_db noise [settle_seconds] [compress]\n";return 1;}
    bool stage=std::string(argv[1])=="stage";double rate=std::atof(argv[2]);int mode=std::atoi(argv[3]),spec=std::atoi(argv[4]);
    const double f=std::atof(argv[5]),lev=std::atof(argv[6]),bass=std::atof(argv[7]),right=std::atof(argv[8]);
    const bool noise=std::atoi(argv[9])!=0;
    double amp=.775*std::sqrt(2.)*std::pow(10.,lev/20.),ba=bass<-100?0.:.775*std::sqrt(2.)*std::pow(10.,bass/20.);
    double rightScale=std::pow(10.,right/20.);
    Engine<2,3> engine;Parameters p;p.crushMode=mode;p.noise=noise;p.vcaSpecimen=spec;p.threshold=-11;p.holdControl=argc<12 || std::atoi(argv[11])==0;if(!p.holdControl){p.threshold=-26;p.attack=3;p.release=4;p.ratio=1;}
    if(!stage){engine.reset(rate);engine.prime(p);}
    CrushStage crush;crush.setup(1./rate,spec==0?0.:spec==3?3.:1.);
    double db=0.,gr=0.;int count=int(rate*.4),settle=int(rate*(argc>=11?std::atof(argv[10]):.25));
    for(int i=0;i<settle+count;++i){
        double a=amp*std::sin(2*pi*f*i/rate)+ba*std::sin(2*pi*60*i/rate),b=a*rightScale;
        if(stage){crush.tick(a,b,mode,1.,17.88,-17.88,noise,i==0);}
        else{float la=float(a/8.7067),rb=float(b/8.7067);engine.process(la,rb,p);a=la*8.7067;b=rb*8.7067;}
        if(i>=settle){float out[2]{float(a),float(b)};std::cout.write(reinterpret_cast<char*>(out),sizeof(out));}
    }
    const auto& st=stage?crush:engine.crushForTest();
    std::cerr<<"failures="<<st.ch[0].fet.failures+st.ch[1].fet.failures<<",cv="<<st.detector.cv<<",env="<<st.detector.env<<",gr="<<engine.reduction()<<"\n";
}
