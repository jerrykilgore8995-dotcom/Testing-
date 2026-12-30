#include "native_mna.hpp"
#include <iostream>
#include <iomanip>
#include <array>
#include <cmath>
#include <cstdlib>
#include <algorithm>
using namespace std;
using native1176::Solver;
constexpr double rate=88200, pi=3.14159265358979323846;
double peak(double db){return .775*sqrt(2.)*pow(10.,db/20);}
double db(double v){return 20*log10(max(1e-15,v)/peak(0));}
struct IQ {double c=0,s=0;int n=0;void add(double y,double p){s+=y*sin(p);c+=y*cos(p);n++;}double a()const{return n?2*hypot(s,c)/n:0;}double phase() const{return atan2(c,s);}};
int main(int argc,char**argv){
 int r=atoi(argv[1]);double rel=atof(argv[2]),f=atof(argv[3]);double i=r==4?.567749:r==8?.55896:r==12?.564575:.602417;double o=r==4?.26123:r==8?.220215:r==12?.211426:.161621;
 // Fixed knob settings from the existing fully calibrated stock 2kHz ratio test;
 // same settings across candidates so transfer, tone and harmonic changes stay visible.
 cout<<"ratio,release_ccw,Hz,target_dBu,input_dBu,output_dBu,THD_pct,K2_dBc,K3_dBc,phase_deg,failed\n";
 for(double target:{-26.,-20.,-14.,-10.,-6.,0.,4.,10.}){
  auto run=[&](double g,double secs){
   Solver m(rate);if(!m.initializeControls(i,o,1,rel,r,true,false))throw runtime_error("DC init");
   IQ vin,vo;array<IQ,21> h{};int total=secs*rate,w=rate*.2;
   for(int k=0;k<total;k++){double ph=2*pi*f*k/rate;double y=m.process(g*sin(ph));if(k>=total-w){vin.add(m.nodeVoltage(2),ph);vo.add(y,ph);for(int j=2;j<=20&&j*f<rate/2;j++)h[j].add(y,j*ph);}}
   double th=0;for(int j=2;j<=20;j++)th+=pow(h[j].a(),2);
   return array<double,7>{db(vin.a()),db(vo.a()),100*sqrt(th)/vo.a(),db(h[2].a())-db(vo.a()),db(h[3].a())-db(vo.a()),remainder((vo.phase()-vin.phase())*180/pi,360.),double(m.fails())};
  };
  double g=2*peak(target);auto m=run(g,rel>.5?4.:1.);if(abs(m[0]-target)>.025){g*=pow(10.,(target-m[0])/20);m=run(g,rel>.5?4.:1.);}
  cout<<setprecision(9)<<r<<","<<rel<<","<<f<<","<<target;for(double v:m)cout<<","<<v;cout<<endl;
 }
}
