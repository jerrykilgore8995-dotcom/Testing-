#include "native_mna.hpp"
#include "oversampling.hpp"
#include <iostream>
#include <memory>
#include <cmath>
#include <iomanip>
#include <vector>
#include <complex>
using C=native1176::Solver;using OS=native1176::Oversampler<C>;
constexpr double pi=3.14159265358979323846,sr=44100.,f=2000,amp=.6836719367;
double vto,beta,lambda,bias,gateR=2200000.,leak=0.;
double db(double x){return 20*log10(std::max(1e-15,x)/.775);}
std::unique_ptr<C> make(double rot,double out,bool gr,double rel,bool* ok){
 auto c=std::make_unique<C>(sr*2);*ok=c->initializeControls(rot,out,1,rel,20,gr);return c;
}
double measure(double rot,double out,bool gr,double rel,int& fail){
 bool ok;auto c=make(rot,out,gr,rel,&ok);if(!ok){++fail;return -300;}OS dsp(*c,2);std::complex<double> yv{};int n=0;
 for(int i=0;i<int(sr*.4);i++){double y=dsp.process(amp*sin(2*pi*f*i/sr));if(i>=int(sr*.35)){yv+=y*std::polar(1.,-2*pi*f*i/sr);++n;}}fail+=c->fails();
 return db(abs(yv)*sqrt(2.)/n);
}
struct Stat{double sum=0,q=0;int n=0;void add(double v){sum+=v;q+=v*v;++n;}double rms(){return sqrt(std::max(0.,q/n-sum*sum/n/n));}};
int main(int argc,char**argv){
 vto=atof(argv[1]);beta=atof(argv[2]);lambda=atof(argv[3]);bias=atof(argv[4]);double rel=atof(argv[5]),rot=.89,out=.04;gateR=argc>6?atof(argv[6]):2200000.;leak=argc>7?atof(argv[7]):0.;int fail=0;double lo=.76,hi=.98;
 if(argc>=10){rot=atof(argv[8]);out=atof(argv[9]);}else{
 for(int j=0;j<10;j++){rot=(lo+hi)/2;double off=measure(rot,out,false,rel,fail),on=measure(rot,out,true,rel,fail);if(off-on<10)lo=rot;else hi=rot;}
 lo=.01;hi=.25;
 for(int j=0;j<8;j++){out=(lo+hi)/2;if(measure(rot,out,false,rel,fail)<10)lo=out;else hi=out;}
 }
 auto off=measure(rot,out,false,rel,fail);
 bool ok;auto c=make(rot,out,true,rel,&ok);if(!ok)return 3;OS dsp(*c,2);const int latency=OS::latency(2),n=int(sr*(rel>.5?6.5:2.0))+latency;
 std::vector<double> times,ys;Stat sy,sx;int bin=0;double inputHigh=0;int highbins=0;
 for(int i=0;i<n;++i){double t=i/sr,signal=amp*(t<1?1:.1)*sin(2*pi*f*t),y=dsp.process(signal);
  if(i<latency)continue;double tt=(i-latency)/sr;sy.add(y);sx.add(c->inputVolts());int b=int((tt+1/sr)*f+1e-9);
  if(b>bin){times.push_back((bin+.5)/f);ys.push_back(sy.rms());if(tt>.85&&tt<.98){inputHigh+=sx.rms();++highbins;}sy={};sx={};bin=b;}}
 double yh=0,yf=0;int nh=0,nf=0;for(size_t i=0;i<ys.size();i++){if(times[i]>.85&&times[i]<.98){yh+=ys[i];++nh;}if(times[i]>times.back()-.15){yf+=ys[i];++nf;}}yh/=nh;yf/=nf;double releaseMs=-1;for(size_t i=0;i<ys.size();i++)if(times[i]>=1&&ys[i]>=yf*(1-exp(-1))){releaseMs=1000*(times[i]-1);break;}
 std::cout<<std::setprecision(10)<<"{\"vto\":"<<vto<<",\"beta\":"<<beta<<",\"lambda\":"<<lambda<<",\"bias\":"<<bias<<",\"gate_r\":"<<gateR<<",\"leak_A\":"<<leak<<",\"release\":"<<rel<<",\"input_pot\":"<<rot<<",\"output_pot\":"<<out<<",\"input_dbu\":"<<db(inputHigh/highbins)<<",\"off_dbu\":"<<off<<",\"gr_db\":"<<off-db(yh)<<",\"release_ms\":"<<releaseMs<<",\"failures\":"<<fail+c->fails()<<"}\n";
}
