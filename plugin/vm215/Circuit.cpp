#include "Circuit.h"
#include <algorithm>
#include <limits>
using namespace vm;
namespace {
constexpr double vt=.025852, rs=2210.*100./2310.,att=100./2310.;
inline double ex(double v){return std::exp(std::clamp(v,-60.,40.));}
inline double softplus(double x){return x>35?x:x<-35?std::exp(x):std::log1p(std::exp(x));}
// Shockley junction with series R. Solve w+log(w)=log(Is R/nVt)+V/nVt, no LUT.
inline double seriesDiode(double voltage,double R,double Is,double n,double& slope){
 double a=n*vt, z=std::log(Is*R/a)+(voltage+Is*R)/a;
 double w=z>1?z-std::log(z):std::exp(z);
 w=std::max(w,1e-35);
 for(int i=0;i<3;++i) w=std::max(1e-35,w-(w+std::log(w)-z)*w/(1+w));
 slope=w/(R*(1+w)); return a*w/R-Is;
}
struct Tube {double ip,ig, gp,gk,gg;double igk;};
// Tom Mitchell 12AT7 parameters; matched triodes. Includes grid conduction and
// Koren 2k grid-current branch with grid-network Thevenin resistance.
inline Tube triode(double p,double k,double g0){
 double giD;double ig=seriesDiode(g0-k,2001+rs,1e-9,1,giD);
 double g=g0-rs*ig, a=std::max(p-k,1e-7),vg=g-k;
 constexpr double mu=67.49, kp=213.96, kg=419.1, expn=1.234, kvb=300.;
 double root=std::sqrt(kvb+a*a),z=kp*(1/mu+vg/root);
 double sp=softplus(z),sig=z>35?1.:z<-35?std::exp(z):1/(1+std::exp(-z));
 double e=std::max(a*sp/kp,1e-22),fac=2*std::pow(e,expn-1)/kg;
 double da=sp/kp-a*sig*vg*a/(root*root*root),dg=a*sig/root;
 return {fac*e+a/1e9,ig,fac*expn*da+1e-9,-fac*expn*(da+dg*(1-rs*giD))-1e-9,fac*expn*dg*(1-rs*giD),giD};
}
struct Bjt {double ic,ib, ice,icp,icc,ibe,ibp;};
// Fairchild 2N5401 forward-active Gummel-Poon, including Early and high injection.
inline Bjt pnp(double e,double p,double c){
 constexpr double Is=21.48e-15,bf=132.1,ise=21.48e-15,ne=1.375,ikf=.1848,vaf=100.;
 double a=ex((e-p)/vt), f=Is*(a-1),gf=Is*a/vt;
 double h=std::sqrt(std::max(.01,1+4*f/ikf)),q=(1+h)*.5;
 double early=std::max(.05,1+(p-c)/vaf);
 double ic=f*early/q;
 double g=gf*early*(1/q-f/(q*q*ikf*h));
 double eb=ex((e-p)/(ne*vt)),ib=f/bf+ise*(eb-1),gb=gf/bf+ise*eb/(ne*vt);
 return {ic,ib,g,-g+f/(q*vaf),-f/(q*vaf),gb,-gb};
}
inline double ratioR(double r){return r<=4?100000-(r-2)*25000:50000*(100-r)/96;}
inline double q15Current(double o,double rail,double cathode){
 constexpr double Is=5.911e-15,bf=1122.,ise=5.911e-15,ne=1.394,vaf=62.37,ikf=.01492;
 const double ie=std::max(0.,(o-rail)/7800.);
 if(ie<1e-12)return 0.;
 const double emitter=(o+rail)*.5;
 double f=ie/(1+(cathode-emitter-.65)/vaf+1/bf);
 for(int j=0;j<2;++j){
  double v=vt*std::log1p(f/Is),a=1+(cathode-emitter-v)/vaf;
  double h=std::sqrt(1+4*f/ikf),q=(1+h)*.5;
  double r=std::pow(1+f/Is,1/ne),ib=f/bf+ise*(r-1);
  double ic=f*a/q;
  double err=ic+ib-ie;
  if(std::abs(err)<1e-12)return std::max(0.,ic);
  double slope=a*(1/q-f/(q*q*ikf*h))-f*vt/(q*vaf*(Is+f))+1/bf+ise*r/(ne*(Is+f));
  f=std::max(0.,f-err/slope);
 }
 return std::max(0.,ie-f/bf-ise*(std::pow(1+f/Is,1/ne)-1));
}
inline double q12(double o,double n,double& slope,double rail,double* baseCurrent=nullptr){
 // 2N5088: Fairchild forward-active SPICE law, including Q12 base
 // loading through R60/R57 and emitter resistance R56.
 constexpr double Is=5.911e-15,bf=1122.,ise=5.911e-15,ne=1.394,vaf=62.37,ikf=.01492;
 constexpr double rb=1000.*6800./7800.+10,re=1000.;
 double vb=rail*6800./7800.,drive=vb-o;
 if(drive<=0){slope=0;if(baseCurrent)*baseCurrent=0;return 0;}
 double d,i=std::max(0.,seriesDiode(drive,re+(re+rb)/bf,Is,1,d));
 double v=std::clamp(drive-re*i,0.,.9);
 double ic=0,gc=0,ib=0,gb=0;
 for(int j=0;j<5;++j){
   double ef=ex(v/vt),er=ex(v/(ne*vt)),f=Is*(ef-1),h=std::sqrt(1+4*f/ikf),q=(1+h)*.5;
   double early=1+std::max(0.,n-vb)/vaf;
   ic=f*early/q;gc=Is*ef/vt*early*(1/q-f/(q*q*ikf*h));
   ib=f/bf+ise*(er-1);gb=Is*ef/(bf*vt)+ise*er/(ne*vt);
   double err=v+re*(ic+ib)+rb*ib-drive;
   double g=1+re*(gc+gb)+rb*gb;slope=-gc/g;
   if(std::abs(err)<1e-8)break;
   v=std::clamp(v-err/g,0.,std::min(.9,drive));
 }
 if(baseCurrent)*baseCurrent=ib;return ic;
}
// Diodes Inc 1N5231B published SPICE subcircuit: reverse diode offset 2.62V,
// IS=8.08f, N=3, RS=13.1. Forward branch is reverse-biased here.
// R52/R43 Thevenin resistance; D7 silicon diode in parallel with R46.
// Solve branch in current space; a monotone Newton step with analytic slopes.
// MCC 1N5231B reverse characteristic from manufacturer Fig. 1 (10uA–20mA),
// fit two exponential conduction mechanisms to the plotted diode curve.
// This is a device model; no fit to compressor attenuation or THD.
inline double zBranch(double n,double o,double& slope){
 constexpr double rt=1000.*2210./3210.,k=2210./3210.;
 constexpr double a1=.26781032,u1=3.7427297,a2=.01689911,u2=5.02351117,rz=1.91835325,rd=4990.;
 constexpr double id=2.52e-9,ad=1.752*vt;
 static const double i01=1e-5*std::exp(-u1/a1),i02=1e-3*std::exp(-u2/a2);
 double drive=n-o*k;
 if(drive<=0){slope=0;return 0;}
 if(drive<1.0){double g;double i=seriesDiode(drive,rt+rz+rd,i01,a1/vt,g);slope=-k*g;return std::max(0.,i);}
 // Direct solve of voltage across the breakdown junction, with R52/R43,
 // Zener series resistance and D7||R46 in series.
 double lo=0.,hi=std::min({drive,a1*std::log1p(drive/(rt*i01)),u2+a2*std::log1p(drive/(rt*1e-3))}),v=std::min(hi,4.55);
 double i=0.;
 for(int it=0;it<11;++it){
   double e1=ex(v/a1),i1=i01*(e1-1);
   // Use shifted exponent: avoids underflow in the second saturation current.
   double i2=1e-3*ex((v-u2)/a2)-i02;
   i=std::max(0.,i1+i2);
   double gz=i01*e1/a1+(i2+i02)/a2;
   double z=std::log(rd*id/ad)+rd*(i+id)/ad;
   double w=z>1?z-std::log(z):std::exp(z);w=std::max(w,1e-35);
   for(int j=0;j<4;++j)w=std::max(1e-35,w-(w+std::log(w)-z)*w/(1+w));
   double v7=rd*(i+id)-ad*w;
   double g=1+(rt+rz+rd/(1+w))*gz;
   double f=v+(rt+rz)*i+v7-drive;
   slope=-k*gz/g;
   if(std::abs(f)<1e-8)return i;
   if(f>0)hi=v;else lo=v;
   double next=v-f/g;
   v=(next>lo&&next<hi)?next:(lo+hi)*.5;
 }
 return i;
}
inline double amp5d(double v,double prior,double rail=-10.){
 if(v<1e-9)return 0;
 double n=-std::max(0.,v),lo=-14.0,hi=0.,o=std::clamp(prior,-14.,0.);
 for(int i=0;i<12;++i){double dz,dq;double f=(n-o)/75000+n/1000+zBranch(n,o,dz)+q12(o,n,dq,rail);
    if(std::abs(f)<1e-10)return o;
    if(f>0)lo=o;else hi=o;
    double next=o-f/(-1./75000+dz+dq);
    o=(next>lo&&next<hi)?next:(lo+hi)*.5;
 }
 return o;
}
// Q17 reference regulator: Fairchild 2N4403 forward-active SPICE law,
// R86/R89 base divider and C32 22uF; load from R82/R87, R60/R57,
// R66/R79 and Q15/R83. Base companion update is semi-implicit.
inline void biasStep(double& e,double& b,double o,double sr,bool dc,double n=0.,double tailNode=.2){
 constexpr double is=650.6e-18,bf=216.2,ise=58.72e-15,ne=1.829,ikf=1.079,vaf=115.7;
 constexpr double gb0=1./1000+1./2210;
 const double cap=dc?0.:22e-6*sr,prev=b;
 double ib=0.,q12ib=0.,dummy;
 q12(o,n,dummy,e,&q12ib);
 for(int j=0;j<(dc?16:1);++j){
   double v=e-b,ef=ex(v/vt),er=ex(v/(ne*vt)),f=is*(ef-1.);
   double h=std::sqrt(std::max(.01,1+4*f/ikf)),q=(1+h)*.5;
   double early=1+(b+15)/vaf;
   ib=f/bf+ise*(er-1.);
   double ic=f*early/q,ge=is*ef/vt*early*(1/q-f/(q*q*ikf*h))+is*ef/(vt*bf)+ise*er/(ne*vt);
   double load=-e/2210+std::max(0.,o-e)/7800+(o-e)/20000-e/7800-q12ib*(6800./7800)+(tailNode-e)/220000;
   double gl=1./2210+(o>e?1./7800:0.)+1./20000+1./7800+1./220000;
   double de=(ic+ib-load)/(ge+gl);
   e-=std::clamp(de,-.12,.12);
   b=(-.015+ib+cap*prev)/(gb0+cap);
 }
}
inline double nominalRail(){
 double e=-9.53,b=-10.304;
 biasStep(e,b,0,0,true);
 return e;
}
}
void Cell::stamp(const std::array<double,N>& v,double src,double tail,bool dc,double (&f)[N],double (&j)[N][N],double& out,double& feed){
 for(int a=0;a<N;++a){f[a]=0;for(int b=0;b<N;++b)j[a][b]=0;}
 const double hz=dc?0:fs;
 auto res=[&](int a,int b,double R){double q=1000/R; f[a]+=q*(v[a]-v[b]);f[b]-=q*(v[a]-v[b]);j[a][a]+=q;j[a][b]-=q;j[b][a]-=q;j[b][b]+=q;};
 auto ground=[&](int a,double fixed,double R){double q=1000/R; f[a]+=q*(v[a]-fixed);j[a][a]+=q;};
 auto cap=[&](int a,int b,double C){double q=1000*C*hz;f[a]+=q*((v[a]-v[b])-(prev[a]-prev[b]));f[b]-=q*((v[a]-v[b])-(prev[a]-prev[b]));j[a][a]+=q;j[a][b]-=q;j[b][a]-=q;j[b][b]+=q;};
 double col[2]={0,0};feed=0;
 for(int n=0;n<2;++n){int p=n,e=n+2,k=n+4,c=7;double g=(n==0?src:-src)*att;
   // R81/R92 + D13/D14 and R116/R98; 1N4148 surrogate (unmarked in image).
   double dd;double id=seriesDiode(bplus-v[p],10000+.568,2.52e-9,1.752,dd);
   f[p]-=1000*id;j[p][p]+=1000*dd;ground(p,0,47000);ground(e,bplus,10000);
   auto b=pnp(v[e],v[p],v[c]);
   f[e]+=1000*(b.ic+b.ib);f[p]-=1000*b.ib;
   j[e][e]+=1000*(b.ice+b.ibe);j[e][p]+=1000*(b.icp+b.ibp);j[e][c]+=1000*b.icc;
   j[p][e]-=1000*b.ibe;j[p][p]-=1000*b.ibp;
   // Junction capacitances evaluated at nominal bias (linearized SPICE values).
   cap(e,p,28e-12);
   double cq=1000*hz*3.0e-12, cj=cq*((v[p]-v[c])-(prev[p]-prev[c]));
   f[p]+=cj;j[p][p]+=cq;j[p][c]-=cq;
   col[n]=b.ic+cj*.001;
   if(n==1){f[c]-=1000*col[n];j[c][e]-=1000*b.ice;j[c][p]-=1000*b.icp+cq;j[c][c]-=1000*b.icc-cq;}
   auto t=triode(v[p],v[k],g);
   f[p]+=1000*t.ip;f[k]-=1000*(t.ip+t.ig);
   j[p][p]+=1000*t.gp;j[p][k]+=1000*t.gk;
   j[k][p]-=1000*t.gp;j[k][k]-=1000*(t.gk-t.igk);
   res(k,6,100);cap(p,k,1e-12);
   // Grid-drive is stiff (95.67 ohm Thevenin); companion capacitances to it.
   double qp=1000*hz*2.2e-12,qk=1000*hz*2.3e-12;
   f[p]+=qp*(v[p]-prev[p]);j[p][p]+=qp;
   f[k]+=qk*(v[k]-prev[k]);j[k][k]+=qk;
   feed+=id+b.ic+b.ib;
 }
 // R87 passive tail path and Q15 controlled cathode-current sink.
 ground(6,biasRail,220000);f[6]+=tail*1000;
 // A4B common-mode KCL. VR14 centre-equivalent 10k + R65 10k in parallel R67.
 ground(7,reference,20000);ground(7,0,20000);ground(7,0,10000+trim14);
 double q=1000*hz*100e-12;f[7]+=q*(v[7]-prev[7]);j[7][7]+=q;
 // A4B ideal differential recovery: R72/C28 companion.
 double g=1./10000+hz*100e-12;
 double diff=(col[0]-(v[7]-reference)/20000+hz*100e-12*prevDiff)/g;
 out=v[7]-diff;
}
bool Cell::solve(double src,double tail,bool dc){
 auto v=x;double out=last,feed=0;
 for(int it=0;it<16;++it){
   double f[N],j[N][N];stamp(v,src,tail,dc,f,j,out,feed);
   double err=0;for(double z:f)err=std::max(err,std::abs(z));
   if(err<1e-7){
     x=v;last=std::clamp(out,-13.,13.);prevDiff=v[7]-out;
     if(dc){bplus=45-100*feed;reference=(-15+.1*v[7])/1.1;}
     else {double gb=100e-6*fs; bplus=(45./100+gb*bplus-feed)/(.01+gb);double gr=22e-6*fs;reference=(-15./1000+gr*reference+v[7]/10000)/(.0011+gr);}
     prev=v;return true;
   }
   for(int k=0;k<N;++k){int p=k;for(int u=k+1;u<N;++u)if(std::abs(j[u][k])>std::abs(j[p][k]))p=u;
     if(std::abs(j[p][k])<1e-14||!std::isfinite(j[p][k]))return false;
     if(p!=k){for(int u=k;u<N;++u)std::swap(j[p][u],j[k][u]);std::swap(f[p],f[k]);}
     double inv=1/j[k][k];
     for(int u=k+1;u<N;++u){double mul=j[u][k]*inv;for(int w=k+1;w<N;++w)j[u][w]-=mul*j[k][w];f[u]-=mul*f[k];}
   }
   double d[N];for(int k=N-1;k>=0;--k){double y=f[k];for(int u=k+1;u<N;++u)y-=j[k][u]*d[u];d[k]=y/j[k][k];}
   double a=1.;for(int n=0;n<2;++n)a=std::min(a,.08/std::max(.08,std::abs(d[n+2]-d[n])));
   a=std::min(a,.65/std::max(.65,std::abs(d[6])));
   for(int k=0;k<N;++k){v[k]-=a*d[k];if(!std::isfinite(v[k]))return false;}
 }
 return false;
}
void Cell::prepare(double rate,double bias,double vr14){
 trim14=std::clamp(vr14,0.,25000.);
 fs=rate;failures=0;bplus=44.45;reference=-13.2;prevDiff=last=0;
 x={30.5,30.5,31.1,31.1,.2,.2,.135,4.5};prev=x;
 biasRail=nominalRail();nominalTail=q15Current(0.,biasRail,.2); // Q15 emitter servo at A5D=0.
 for(int i=0;i<32;++i)solve(bias,nominalTail,true);
 zero=last;auto hold=*this;double y=tick(bias+.001,nominalTail);gain=std::max(.05,std::abs((y-zero)/.001));*this=hold;gain=std::max(.05,std::abs((y-zero)/.001));
 failures=0;
}
double Cell::dcAtTail(double input,double tail){
 for(int i=0;i<25;++i)if(!solve(input,tail,true))++failures;
 return last;
}
double Cell::tick(double v,double tail){
 if(!solve(std::clamp(v,-14.,14.),std::clamp(tail,0.,.0025),false))++failures;
 return last;
}
namespace {
constexpr double diIs=2.52e-9,diN=1.752,diRs=.568;
constexpr double g33=1./39000.,g32=1./220000.,g37=1./20000.;
constexpr double freeFactor=g37/(g33+g32+g37);
// Threshold pot loaded by 2.21k virtual earth. R96 sets minimum wiper gain.
// The displayed dBu calibration is the nominal 40 dB loaded-tap range.
inline double thresholdTap(double dbu){
 constexpr double r=100.*2210./2310.,amin=r/(10000.+r);
 return std::clamp(std::pow(10.,(-20.-dbu)/20.),amin,1.);
}
// A3A R94/R44, back-to-back D5/D6 1N5235B: Diodes Inc reverse/forward models.
inline double rectifierAmp(double x){
 double in=std::abs(x)/2210.,lin=in*12000.;
 if(lin<=4.56)return lin;
 constexpr double offset=4.56,az=2.97*vt,af=1.10*vt,iz=6.06e-15,iff=30.3e-12,rs=1.15+1.24;
 double lo=0.,hi=in,i=std::max(0.,(lin-6.8)/12000.);
 for(int j=0;j<10;++j){
   double v=offset+az*std::log1p(i/iz)+af*std::log1p(i/iff)+rs*i;
   double f=i+v/12000.-in;
   if(std::abs(f)<1e-10)return v;
   if(f>0)hi=i;else lo=i;
   double g=1+(az/(iz+i)+af/(iff+i)+rs)/12000.;
   double ni=i-f/g;i=(ni>lo&&ni<hi)?ni:(lo+hi)*.5;
 }
 return (in-i)*12000.;
}
// D3/D4 full-wave rectifier, R97 to -15V and VR5+R42 load.
// Parallel diode pair is collapsed analytically; diode series R is tiny
// compared to the input load. A3C inverts A3A with unity gain.
inline double rectify(double level,double ratio,double threshold){
 double v=rectifierAmp(level*thresholdTap(threshold));
 double rload=1000.+std::max(0.,ratioR(ratio)),rt=rload*1e6/(rload+1e6);
 double vb=-15.*rload/(rload+1e6);
 double a=diN*vt,ve=v+a*std::log1p(std::exp(-2*v/a));
 double g;double i=seriesDiode(ve-vb,rt+diRs,diIs,diN,g);
 return std::max(0.,vb+rt*i);
}
struct LoopPoint {double y,out,dy;};
// A3D inverting input KCL and D2, D1: y is magnitude of the R32/R33/R37 node.
// D1 reverse law uses the 6.8V 1N5235B SPICE model; op-amp ideal except rails.
inline LoopPoint a3d(double t,double input){
 const double yf=t*freeFactor;
 if(input<=yf*g33)return {yf,0.,freeFactor};
 double y=input/g33,lo=yf,hi=y;
 constexpr double gnodes=g33+g32+g37,a=diN*vt;
 auto voltage=[&](double v){double id=std::max(0.,v*gnodes-t*g37);return v+a*std::log1p(id/diIs)+diRs*id;};
 double oa=voltage(y);
 if(oa<=4.56)return {y,oa,0.};
 for(int i=0;i<9;++i){
   oa=voltage(y);double gz;
   double z=std::max(0.,seriesDiode(oa-4.56,1.15,6.06e-15,2.97,gz));
   double f=y*g33+z-input;
   if(std::abs(f)<1e-10)break;
   if(f>0)hi=y;else lo=y;
   double id=std::max(0.,y*gnodes-t*g37);
   double next=y-f/(g33+gz*(1+gnodes*(a/(diIs+id)+diRs)));
   y=(next>lo&&next<hi)?next:(lo+hi)*.5;
 }
 oa=voltage(y);double gz;seriesDiode(oa-4.56,1.15,6.06e-15,2.97,gz);
 double id=std::max(0.,y*gnodes-t*g37),rd=a/(diIs+id)+diRs;
 return {y,std::min(13.5,oa),gz*rd*g37/(g33+gz*(1+rd*gnodes))};
}
// Q13 PNP, R47/R51/D8. Solve base loading with published Fairchild
// forward Gummel-Poon parameters. D8 Thevenin is locally linearized.
inline double q13(double oa,double t,double& slope){
 if(oa<=0){slope=0;return 0;}
 constexpr double is=650.6e-18,bf=216.2,ise=58.72e-15,ne=1.829,ikf=1.079,vaf=115.7;
 constexpr double R=4990.;
 double d8;double i8=seriesDiode(oa,2*R+diRs,diIs,diN,d8);
 double b0=oa-R*i8,rt=R*(1-R*d8);
 double drive=b0-t;
 if(drive<=0){slope=0;return 0;}
 double d;double i0=std::max(0.,seriesDiode(drive,rt/bf,is,1,d));
 double b=std::clamp(t+drive-rt*i0/bf,t,b0);
 double ib=0,gb=0,ic=0,gc=0,g8=0;
 for(int j=0;j<5;++j){
    double v=b-t,ef=ex(v/vt),er=ex(v/(ne*vt)),f=is*(ef-1.);
    ib=f/bf+ise*(er-1.);gb=is*ef/(bf*vt)+ise*er/(ne*vt);
    i8=seriesDiode(b,R+diRs,diIs,diN,g8);
    double err=(b-oa)/R+i8+ib;
    if(std::abs(err)<1e-11)break;
    b=std::clamp(b-err/(1/R+g8+gb),t,b0);
 }
 double v=b-t,ef=ex(v/vt),er=ex(v/(ne*vt)),f=is*(ef-1.);
 ib=f/bf+ise*(er-1.);gb=is*ef/(bf*vt)+ise*er/(ne*vt);
 double h=std::sqrt(1+4*f/ikf),q=(1+h)*.5;
 double early=1+(15.-b)/vaf;
 ic=f*early/q;gc=is*ef/vt*early*(1/q-f/(q*q*ikf*h));
 double dbdt=gb/(1/R+g8+gb);
 slope=(gc+gb)*(dbdt-1)-f*dbdt/(q*vaf);
 return ic+ib;
}
}
void Timing::reset(){*this={};biasStep(rail,q17base,0.,0.,true);tailCurrent=q15Current(0.,rail,tailNode);}
double Timing::tick(double det,double ratio,bool fast,bool aut,double sr){
 const double input=det/(1000.+std::max(0.,ratioR(ratio)));
 const double gc=1/(2210+1/(2.2e-6*sr)),g22=10e-6*sr+1e-6;
 const double ga=aut?1/(20000+1/g22):0,h22=aut?ga*(10e-6*sr/g22)*c22:0;
 double lo=0,hi=7.,v=std::clamp(t,0.,7.);
 for(int i=0;i<12;++i){
    auto d=a3d(v,input);double dq=0,q=fast?q13(d.out,v,dq):0;
    double f=(v-d.y)*g37+gc*(v-c20)+ga*v-h22-q;
    if(std::abs(f)<1e-10)break;
    if(f>0)hi=v;else lo=v;
    double next=v-f/(g37*(1-d.dy)+gc+ga-dq);
    v=(next>lo&&next<hi)?next:(lo+hi)*.5;
 }
 t=v;
 c20+=(t-c20)/(1+2210*2.2e-6*sr);
 if(aut){double b=(t/20000+10e-6*sr*c22)/(1/20000+g22);c22=b;}else c22/=1+1/(1e6*10e-6*sr);
 return tickControlVoltage(t,sr);
}
double Timing::tickControlVoltage(double cvMagnitude,double sr){
 t=std::clamp(cvMagnitude,0.,7.);
 // A3B/Q14 is an emitter-voltage servo in tube mode: no Vbe drop at B3.
 // R58||D10 and R61/C21 backward-Euler companion. Exact static diode law.
 constexpr double r58=100000.;
 double r=20000.+1/(.1e-6*sr),fac=1+r/r58,g;
 double diff=t-c21,di=seriesDiode(diff/fac,r/fac+diRs,diIs,diN,g);
 double current=diff/(r+r58)+di/fac;
 c21=std::clamp(c21+current/(.1e-6*sr),0.,7.);
 out=amp5d(c21,out,rail);
 biasStep(rail,q17base,out,sr,false,-c21,tailNode);
 tailCurrent=q15Current(out,rail,tailNode);return tailCurrent;
}
void InputBias::prepare(double rate,double trim){
 sr=rate;pos=std::clamp(trim,.0001,.9999);top=bot=prevC27=0;
 bias=tick(0,true);
}
double InputBias::tick(double in,bool dc){
 // Exact linear companion model: C27 series, R62, R50, VR12
 // split 25k, R48/R39 1k, stock C19/C18 22uF each.
 const double gc=dc?0.:47e-6*sr, gp=dc?0.:22e-6*sr;
 const double gt=1/(25000*(1-pos)),gb=1/(25000*pos), gr=.001,g50=1e-5;
 const double gx=gc+1./20000+g50, gu=gp+gr+gt,gd=gp+gr+gb;
 const double x0=gc*(in+prevC27)/gx, u0=(.015+gp*top)/gu,d0=(-.015+gp*bot)/gd;
 const double a=g50/gx,b=gt/gu,c=gb/gd;
 const double w=(g50*x0+gt*u0+gb*d0)/(g50*(1-a)+gt*(1-b)+gb*(1-c));
 double x=x0+a*w;top=u0+b*w;bot=d0+c*w;prevC27=x-in;
 return x;
}
void Channel::prepare(double sr){
 inputBias.prepare(sr);cell.prepare(sr,inputBias.bias);timing.reset();feedback=0;meter=0;in2=out2=0;scale=1./cell.gain;
 // Original coupling values; effective circuit loads. C26 sees the tube branch.
 c26.setup(sr,2.2e-6*9090.);
 c29.setup(sr,47e-6*100000.);c30.setup(sr,22e-6*220000.);
 c31.setup(sr,22e-6*10000.);c33.setup(sr,22e-6*20000.);c46.setup(sr,2.2e-6*100000.);c94.setup(sr,47e-6*20000.);
}
void Stereo::prepare(double sr){fs=sr;for(auto& c:ch)c.prepare(sr);link.reset();wet=makeup=1;ratio=4;threshold=-10;}
void Stereo::tick(double& l,double& r,const Settings& s,int channels){
 double input[2]={l,r},out[2]={};double a=1-std::exp(-1/(fs*.01)); // control smoothing only
 ratio+=a*(s.ratio-ratio);threshold+=a*(s.threshold-threshold);makeup+=a*(std::pow(10.,s.makeup/20)-makeup);
 wet+=a*((s.bypass?0.:1.)-wet);
 const double peak=volts(18);
 double det[2]={};
 for(int c=0;c<channels;++c){ // R44/R94 active rectifier, zeners and rectifier drop.
   double lev=std::abs(ch[c].c31.hp(ch[c].feedback));
   det[c]=rectify(lev,ratio,threshold);
 }
 double li=0;
 if(s.linked){link.tailNode=channels==1?ch[0].cell.tailVoltage():.5*(ch[0].cell.tailVoltage()+ch[1].cell.tailVoltage());li=link.tick(std::max(det[0],det[1]),ratio,s.fastAttack,s.autoRelease,fs);}
 for(int c=0;c<channels;++c){
   auto& q=ch[c];q.timing.tailNode=q.cell.tailVoltage();double tail=s.linked?li:q.timing.tick(det[c],ratio,s.fastAttack,s.autoRelease,fs);
   q.cell.biasRail=s.linked?link.rail:q.timing.rail;
   double v=q.inputBias.tick(q.c26.hp(input[c]*peak));
   double y=q.cell.tick(v,tail);
   double z=q.c30.hp(q.c29.hp(y-q.cell.zero));
   q.feedback=z; // feedback pickoff before compressor output control.
   double vout=q.c94.hp(q.c46.hp(q.c33.hp(z)*makeup*q.scale));
   out[c]=input[c]+wet*(vout/peak-input[c]);
   double ma=1-std::exp(-1/(.045*fs)); double va=v-q.inputBias.bias; q.in2+=ma*(va*va-q.in2);q.out2+=ma*(z*z*q.scale*q.scale-q.out2);double target=q.in2>1e-8?std::clamp(10*std::log10((q.in2+1e-10)/(q.out2+1e-10)),0.,40.):0.;
   q.meter+=(target-q.meter)*ma;
 }
 l=out[0];if(channels>1)r=out[1];
}
