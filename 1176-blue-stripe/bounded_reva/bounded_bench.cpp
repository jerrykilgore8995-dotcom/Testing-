// Direct simulation of original 125–216 Rev A, independently switch C1.
#include "bounded_solver.hpp"
#include "../realtime/oversampling.hpp"
#include <iostream>
#include <fstream>
#include <iomanip>
#include <memory>
#include <vector>
#include <complex>
#include <chrono>
#include <cstring>
#include <immintrin.h>
using namespace native1176;
constexpr double pi=3.14159265358979323846;
int idx(const char* n){for(int i=0;i<N;i++)if(!std::strcmp(n,names[i]))return i;throw std::runtime_error(n);}
double dbu(double rms){return 20*log10(std::max(1e-20,rms)/.775);}
struct Stat{double a=0,b=0;int n=0;void add(double v){a+=v;b+=v*v;++n;}double dc()const{return a/n;}double rms()const{return std::sqrt(std::max(0.,b/n-dc()*dc()));}};
int main(int argc,char**argv){
 _mm_setcsr(_mm_getcsr()|0x8040);
 if(argc<10){std::cerr<<"mode ratio attack release terminal_high_dBu sr input_rotation output_rotation test [gr=1] [frequency=2000] [source_peak_override=0] [output_load_ohms=600]\n";return 2;}
 int mode=atoi(argv[1]),ratio=atoi(argv[2]);double att=atof(argv[3]),rel=atof(argv[4]),d=atof(argv[5]),sr=atof(argv[6]),rot=atof(argv[7]),output=atof(argv[8]);
 std::string test=argv[9];bool gr=argc>10?atoi(argv[10]):true;
 double f=argc>11?atof(argv[11]):2000.;double amp=.601728618318971*pow(10.,(d+10)/20);
 if(argc>12 && atof(argv[12])>0)amp=atof(argv[12]);
 auto core=std::make_unique<Solver>(sr);core->setC1Mode(mode);if(argc>13)core->setRecoveryScale(atof(argv[13]));
 if(!core->initializeControls(rot,output,att,rel,ratio?ratio:4,gr,ratio==0)){std::cerr<<"initialize failed\n";return 3;}
 int before=core->fails();auto start=std::chrono::steady_clock::now();
 const int ni=idx("INP"),ng=idx("XGR.GATE"),nsec=idx("SEC"),ngr=idx("GRN"),np=idx("PAOUT"),npri=idx("PRI"),ndet=idx("XDET.DET"),nqb=idx("QBIAS"),naw=idx("XDET.ATW"),nrw=idx("XDET.RLW"),ncol=idx("COL"),nsl=idx("SLATE");
 std::cout<<std::setprecision(12);
 if(test=="burst"){
  // Warm on silence at 88.2k, then switch to high-resolution 4MHz scope.
  for(int i=0;i<int(.15*sr);i++)core->process(0.);
  double hi=4000000;core->changeRate(hi);
  std::cout<<"t,output,input,cv,gate,grn,paout,det\n";
  for(int i=0;i<int(.001*hi);i++){double t=(i+1)/hi,y=core->process(amp*sin(2*pi*20000*t));
   std::cout<<t<<','<<y<<','<<core->nodeVoltage(ni)<<','<<core->cv()<<','<<core->nodeVoltage(ng)<<','<<core->nodeVoltage(ngr)<<','<<core->nodeVoltage(np)<<','<<core->nodeVoltage(ndet)<<'\n';}
 }else if(test=="tone" || test=="imd"){
  // Capture phase, harmonics, transformer and stage loading at the actual tone.
  // Integer cycles; low frequency always receives longer settle.
  double settle=std::max(.15,12/f),dur=settle+std::max(.1,6/f);
  if(test=="imd"){settle=.5;dur=.7;}
  int ns=int(dur*sr);int begin=int(settle*sr);
  std::cout<<"t,input,primary,secondary,grn,preamp,collector,slate,output,cv,gate,qbias,det\n";
  for(int i=0;i<ns;i++){double t=i/sr,signal=amp*sin(2*pi*f*t);
   if(test=="imd"){double q=f==60?4.:1.,f2=f==60?7000.:20000.;signal=amp*(q*sin(2*pi*f*t)+sin(2*pi*f2*t))/sqrt(q*q+1.);}
   double y=core->process(signal);
   if(i>=begin)std::cout<<t<<','<<core->nodeVoltage(ni)<<','<<core->nodeVoltage(npri)<<','<<core->nodeVoltage(nsec)<<','<<core->nodeVoltage(ngr)<<','<<core->nodeVoltage(np)<<','<<core->nodeVoltage(ncol)<<','<<core->nodeVoltage(nsl)<<','<<y<<','<<core->cv()<<','<<core->nodeVoltage(ng)<<','<<core->nodeVoltage(nqb)<<','<<core->nodeVoltage(ndet)<<'\n';}
 }else{
  // A 20dB step at 2kHz, 1s high hold, long release for true final state.
  double lead=.30,hold=1.0,release=lead+hold,tail=0.3+9.0*(.059+1.041*rel),dur=release+tail;
  double ampLo=amp*.1;int k=1;
  std::cout<<"t,output_rms,input_rms,secondary_rms,grn_rms,paout_rms,cv,gate,qbias,det,attack_wiper,release_wiper,audio_cv,control_offset\n";
  Stat y,x,sec,gg,pre,cv,g,q,dt,aw,rw;
  for(int i=0;i<int(dur*sr);i++){
    double t=i/sr,h=t>=lead&&t<release?amp:ampLo;
    y.add(core->process(h*sin(2*pi*f*t)));x.add(core->nodeVoltage(ni));sec.add(core->nodeVoltage(nsec));gg.add(core->nodeVoltage(ngr));pre.add(core->nodeVoltage(np));cv.add(core->cv());g.add(core->nodeVoltage(ng));q.add(core->nodeVoltage(nqb));dt.add(core->nodeVoltage(ndet));aw.add(core->nodeVoltage(naw));rw.add(core->nodeVoltage(nrw));
    if(i+1>=std::round(k*sr/f)){std::cout<<(k-.5)/f<<','<<y.rms()<<','<<x.rms()<<','<<sec.rms()<<','<<gg.rms()<<','<<pre.rms()<<','<<cv.dc()<<','<<g.dc()<<','<<q.dc()<<','<<dt.dc()<<','<<aw.dc()<<','<<rw.dc()<<','<<core->audioControl()<<','<<core->controlOffset()<<'\n';y=x=sec=gg=pre=cv=g=q=dt=aw=rw={};++k;}
  }
 }
 std::cerr<<"mode "<<mode<<" failures "<<core->fails()-before<<" retries "<<core->fallbacks()<<" elapsed "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<"\n";
 return core->fails()>before?4:0;
}
