// 600-ohm output headroom diagnostic; no changes to production circuit.
// build: g++ -O3 -march=native -DNDEBUG -std=c++17 -DREVA_HAIRBALL_V114 output_headroom_bench.cpp -o output_headroom_bench
// args: source nominal dBu, input electrical fraction, output electrical fraction, Qbias (-1 calibrated), GR enabled, ratio
// Reported XLR input/output are measured fundamental RMS, not generator settings.
#include "native_mna.hpp"
#include <cmath>
#include <cstdio>
#include <array>
#include <algorithm>
#include <memory>
#include <cstdlib>
using namespace native1176;
constexpr double SR=88200, PI=3.14159265358979323846;
struct Harm{double s[21]{},c[21]{},min=1e30,max=-1e30,mean=0,sq=0;
 void add(double x,const double *sn,const double *cs){min=std::min(min,x);max=std::max(max,x);mean+=x;sq+=x*x;for(int j=1;j<=20;j++){s[j]+=x*sn[j];c[j]+=x*cs[j];}}
 double rms(int n)const{return sqrt(2.)*hypot(s[1],c[1])/n;}double thd()const{double t=0;for(int j=2;j<=20;j++)t+=s[j]*s[j]+c[j]*c[j];return 100*sqrt(t)/std::max(1e-30,hypot(s[1],c[1]));}};
int main(int argc,char**argv){
 double level=argc>1?atof(argv[1]):6,ip=argc>2?atof(argv[2]):.6,op=argc>3?atof(argv[3]):.5,bias=argc>4?atof(argv[4]):-1;
 bool gr=argc>5?atoi(argv[5]):false;int ratio=argc>6?atoi(argv[6]):20;
 double src=2.17768*pow(10.,level/20);
 auto ptr=std::make_unique<Solver>(SR);auto&s=*ptr;
 if(!s.initializeControls(.85,.08,1,0,ratio,gr)){fprintf(stderr,"init failure\n");return 2;}
 s.setControls(ip,op,1,0,ratio,gr);if(bias>=0)s.setBias(bias);
 constexpr int n=8820,settle=30870;
 constexpr int nd[]={2,25,34,47,48,49,53,54,43,61,67,69,70,75,79,62,63,94,7,8,52,71,38,84,55,56};
 constexpr int NN=sizeof(nd)/sizeof(nd[0]);Harm h[NN];double icmin=1e10,icmax=-1e10,q6min=1e10,q6max=-1e10;
 for(int i=0;i<settle+n;i++){double ph=2*PI*1000*i/SR;s.process(src*sin(ph));if(i<settle)continue;
   double sn[21],cs[21];for(int j=1;j<=20;j++){sn[j]=sin(j*ph);cs[j]=cos(j*ph);}
   for(int j=0;j<NN;j++)h[j].add(s.nodeVoltage(nd[j]),sn,cs);
   double ic=(s.nodeVoltage(53)-s.nodeVoltage(55));
   icmin=std::min(icmin,ic);icmax=std::max(icmax,ic);
   double ic6=(s.nodeVoltage(62)-s.nodeVoltage(82))/.0294;
   q6min=std::min(q6min,ic6);q6max=std::max(q6max,ic6);
 }
 printf("drive_nom,ip,op,bias,gr,ratio,input_dbu,TP1_V,Q1_thd,Q2_gate_V,TP15_V,TP15_thd,TP17_V,Q4_thd,Q5base_thd,T2primary_thd,out_dbu,out_thd,out_fund_V,rail_pos_min,rail_pos_max,rail_neg_mean,pre_rail_min,pre_rail_max,line_rail_min,line_rail_max,Q3_Icmin_mA,Q3_Icmax_mA,Q6_Icmin_mA,Q6_Icmax_mA,gate_dc,fail,retry\n");
 printf("%.5f,%.6f,%.6f,%.6f,%d,%d,%.6f,%.8f,%.6f,%.8f,%.8f,%.6f,%.8f,%.6f,%.6f,%.6f,%.6f,%.6f,%.8f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%d\n",
 level,ip,op,bias,gr,ratio,20*log10(h[0].rms(n)/.775),h[1].rms(n),h[2].thd(),h[3].rms(n),h[8].rms(n),h[8].thd(),h[9].rms(n),h[11].thd(),h[13].thd(),h[15].thd(),20*log10(h[17].rms(n)/.775),h[17].thd(),h[17].rms(n),h[18].min,h[18].max,h[19].mean/n,h[20].min,h[20].max,h[21].min,h[21].max,1000*icmin,1000*icmax,1000*q6min,1000*q6max,h[22].mean/n,s.fails(),s.fallbacks());
 return s.fails()?3:0;
}
