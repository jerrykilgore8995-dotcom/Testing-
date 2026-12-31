// Bench exercises the same 44.1 kHz oversampling and solver as the VST3.
// With no OS (os=0), a 1MHz instrumentation rate is used for burst resolution.
#include "native_mna.hpp"
#include "oversampling.hpp"
#include <iostream>
#include <iomanip>
#include <fstream>
#include <vector>
#include <memory>
#include <chrono>
using Core=native1176::Solver;using OS=native1176::Oversampler<Core>;
constexpr double pi=3.14159265358979323846;
double dbu(double x){return 20*log10(std::max(x,1e-20)/.775);}
struct Mean {double s=0,q=0;int n=0;void add(double x){s+=x;q+=x*x;++n;}double rms(){return sqrt(std::max(0.,q/n-s*s/n/n));}};
int main(int argc,char**argv){
 int os=argc>1?atoi(argv[1]):2;double rel=argc>2?atof(argv[2]):0,att=argc>3?atof(argv[3]):1;
 std::string mode=argc>4?argv[4]:"release";double rot=argc>5?atof(argv[5]):rel>.5?.8872294648498884:.8893860075214736;
 double out=argc>6?atof(argv[6]):rel>.5?.07976177874746777:.0779574128584817;
 double amp=argc>7?atof(argv[7]):rel>.5?.6840377213773481:.6836719366982085;
 double f=mode=="attack"?20000:(mode=="bias"||mode=="noise")?1000:2000;
 double sr=os?44100:1000000;int factor=os?os:1;
 auto core=std::make_unique<Core>(sr*factor);
 bool gr=mode!="off"&&mode!="bias"&&mode!="noise";int ratio=argc>8?atoi(argv[8]):20;
 if(!core->initializeControls(rot,out,att,rel,ratio?ratio:4,gr,ratio==0)){std::cerr<<"initialization failed\n";return 2;}
 OS dsp(*core,factor);if(mode=="noise")core->enableNoise(true);
 if(mode=="bias"&&argc>9)core->setBias(atof(argv[9]));
 double hold=mode=="attack"?1.5:mode=="release"?1.:mode=="noise"?1.5:.35;
 double dur=mode=="attack"?hold+.001:mode=="release"?hold+(rel>.5?4.5:1.0):hold;
 int latency=OS::latency(factor);int n=int(dur*sr)+latency;
 std::cout<<std::setprecision(12);
 std::cout<<"time,output_rms,input_rms,cv,gate,meter\n";
 Mean y,x;int bin=0;double lastCv=0;auto t0=std::chrono::steady_clock::now();
 for(int i=0;i<n;i++){
   double t=i/sr;double signal=mode=="noise"?0:mode=="attack"?(t>=hold&&t<hold+.001?amp*sin(2*pi*f*(t-hold)):0):amp*(mode=="low"||(mode=="release"&&t>=hold)?.1:1)*sin(2*pi*f*t);
   double outV=dsp.process(signal);
   if(!std::isfinite(outV)){std::cerr<<"nonfinite sample\n";return 3;}
   if(i<latency)continue;
   double tt=(i-latency)/sr;
   if(mode=="attack"){
      if(tt>=hold-.0002)std::cout<<tt-hold<<','<<outV<<','<<core->inputVolts()<<','<<core->cv()<<','<<core->gate()<<','<<core->meterVolts()<<'\n';
   }else{
      y.add(outV);x.add(core->inputVolts());int nb=int((tt+1/sr)*f+1e-9);
      if(nb>bin){std::cout<<(bin+.5)/f<<','<<y.rms()<<','<<x.rms()<<','<<core->cv()<<','<<core->gate()<<','<<core->meterVolts()<<'\n';y={};x={};bin=nb;}
   }
 }
 std::cerr<<"failures "<<core->fails()<<" fallbacks "<<core->fallbacks()<<" iterations "<<core->iters()<<" elapsed "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count()<<"\n";
 return core->fails()?4:0;
}
