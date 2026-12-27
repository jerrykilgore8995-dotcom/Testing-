#include "Circuit.h"
#include <complex>
#include <iostream>
#include <iomanip>
#include <array>
using namespace vm;
constexpr double sr=88200.;
struct Harm {double thd,k2,k3;};
double cv(double p,double r){
 InputBias ib;ib.prepare(sr,p);
 Cell c;c.prepare(sr,ib.bias,r);
 double base=c.dcAtTail(ib.bias,c.nominalTail),err=0;
 for(double m:{.9,.75,.5,.25,.1}){double y=c.dcAtTail(ib.bias,c.nominalTail*m);err+=(y-base)*(y-base);}
 return std::sqrt(err/5);
}
Harm thd(double p,double r){
 InputBias ib;ib.prepare(sr,p);Cell c;c.prepare(sr,ib.bias,r);
 std::array<std::complex<double>,21> h{};
 const double amp=volts(18)*std::pow(10.,-12./20);const int N=4410;
 for(int i=0;i<N*2;++i){
  double x=amp*std::sin(2*pi*1000*i/sr);
  double y=c.tick(ib.tick(x),c.nominalTail)-c.zero;
  if(i>=N){for(int k=1;k<=20;++k)h[k]+=y*std::polar(1.,-2*pi*1000.*(i-N)*k/sr);}
 }
 double t=0;for(int k=2;k<=20;++k)t+=std::norm(h[k]/h[1]);
 return {db(std::sqrt(t)),db(std::abs(h[2]/h[1])),db(std::abs(h[3]/h[1]))};
}
template<class F> double search(double lo,double hi,F f){
 for(int i=0;i<22;++i){double a=lo+(hi-lo)/3,b=hi-(hi-lo)/3;if(f(a)<f(b))hi=b;else lo=a;}return (lo+hi)/2;
}
int main(){
 std::cout<<std::fixed<<std::setprecision(8);
 double p=.5,r=12500;
 auto log=[&](const char *stage){auto h=thd(p,r);std::cout<<stage<<","<<p<<","<<r<<","<<cv(p,r)<<","<<h.thd<<","<<h.k2<<","<<h.k3<<std::endl;};
 std::cout<<"Stage,VR12_fraction_from_minus_rail,VR14_ohms,CV_DC_RMS_volts,THD_dB,K2_dB,K3_dB"<<std::endl;
 log("Midpoint");
 for(int j=0;j<2;++j){r=search(0.,25000.,[&](double x){return cv(p,x);});log("CV null");p=search(.25,.75,[&](double x){return thd(x,r).thd;});log("THD minimum");}
 r=search(0.,25000.,[&](double x){return cv(p,x);});log("Final CV null");
}
