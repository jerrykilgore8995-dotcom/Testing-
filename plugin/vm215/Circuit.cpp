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
inline double q12(double o,double n,double& slope){
 // 2N5088 Fairchild model; base divider -10 V through R60/R57, emitter R56.
 // Forward active current with base resistance folded into emitter load.
 constexpr double Is=5.911e-15,bf=1122,vaf=62.37,ikf=.01492;
 double vb=-10*6800./7800.,r=1000.+(1000.*6800./7800.)/bf;
 double d; double i=seriesDiode(vb-o,r,Is,1,d);
 if(i<=0){slope=0;return 0;}double a=1+std::max(0.,n-vb)/vaf,den=1+i/ikf;slope=-d*a/(den*den);return i*a/den;
}
inline double zBranch(double n,double o,double& slope){
 // R52/R43 feed D9 1N5231B; R46 in parallel with D7.
 constexpr double rt=1000.*2210./3210.;
 double d=n-o*2210./3210.-5.1;
 if(d<=0){slope=0;return 0;}
 const double i=d/(rt+4990.);
 if(i*4990.<.60){slope=-(2210./3210.)/(rt+4990.);return i;}slope=-(2210./3210.)/rt;return (d-.60)/rt;
}
inline double amp5d(double v,double prior){
 if(v<1e-9)return 0;
 double n=-std::max(0.,v),lo=-14.0,hi=0.,o=std::clamp(prior,-14.,0.);
 for(int i=0;i<12;++i){double dz,dq;double f=(n-o)/75000+n/1000+zBranch(n,o,dz)+q12(o,n,dq);
    if(std::abs(f)<1e-10)return o;
    if(f>0)lo=o;else hi=o;
    double next=o-f/(-1./75000+dz+dq);
    o=(next>lo&&next<hi)?next:(lo+hi)*.5;
 }
 return o;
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
 ground(6,-10,220000);f[6]+=tail*1000;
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
 nominalTail=10./7800; // Q15 emitter servo at A5D=0; base-current correction in Timing.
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
double Timing::tick(double det,double ratio,bool fast,bool aut,double sr){
 double cmd=std::clamp(39000/(1000+std::max(0.,ratioR(ratio)))*det,0.,6.2);
 constexpr double ret=20000+39000.*220000./259000.;
 // Companion equivalents for series R53/C20 and R59/(R55||C22).
 double gc=1/(2210+1/(2.2e-6*sr)), g22=10e-6*sr+1e-6;
 double ga=aut?1/(20000+1/g22):0, h22=aut?ga*(10e-6*sr/g22)*c22:0;
 // One monotonic KCL solve. D2 can sink, but not source. Q13 drive when selected.
 double lo=0,hi=7.,v=std::clamp(t,0.,7.);
 for(int i=0;i<10;++i){
   double ra=v/ret,rb=(v-cmd)/20000,iret=std::min(ra,rb),dr=ra<rb?1./ret:1./20000;
   double q13=0,dq=0;
   if(fast&&cmd>0){
     double g;double eb=cmd*.5+.60-v;
     double cur=seriesDiode(eb,2495/216.2,650.6e-18,1,g);
     if(cur>0){double early=1+(15-v)/115.7;q13=cur*early;dq=-g*early-cur/115.7;}
   }
   double f=iret+gc*(v-c20)+ga*v-h22-q13;
   if(std::abs(f)<1e-10)break;
   if(f>0)hi=v;else lo=v;
   double next=v-f/(dr+gc+ga-dq);
   v=(next>lo&&next<hi)?next:(lo+hi)*.5;
 }
 t=v;
 c20+=(t-c20)/(1+2210*2.2e-6*sr);
 if(aut){double b=(t/20000+10e-6*sr*c22)/(1/20000+g22);c22=b;}else c22/=1+1/(1e6*10e-6*sr);
 // R58 || D10, R61 and C21 asymmetrical control filter.
 double diff=t-c21;
 double current=diff/120000.;
 if(diff>.72)current=(diff-.60)/20000.;
 c21=std::clamp(c21+current/(.1e-6*sr),0.,7.);
 out=amp5d(c21,out);
 double ie=std::max(0.,(out+10)/7800.);
 // Q15 2N5088: emitter servo, finite forward beta.
 return ie*(1122./1123.);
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
 const double peak=volts(18), th=volts(threshold);
 double det[2]={};
 for(int c=0;c<channels;++c){ // R44/R94 active rectifier, zeners and rectifier drop.
   double lev=std::abs(ch[c].c31.hp(ch[c].feedback));
   det[c]=std::max(0.,std::min(7.4,.6*lev/std::max(.001,th))-.60);
 }
 double li=0;
 if(s.linked)li=link.tick(std::max(det[0],det[1]),ratio,s.fastAttack,s.autoRelease,fs);
 for(int c=0;c<channels;++c){
   auto& q=ch[c];double tail=s.linked?li:q.timing.tick(det[c],ratio,s.fastAttack,s.autoRelease,fs);
   double v=q.inputBias.tick(q.c26.hp(input[c]*peak));
   double y=q.cell.tick(v,tail);
   double z=q.c30.hp(q.c29.hp(y-q.cell.zero))*q.scale;
   q.feedback=z; // feedback pickoff before compressor output control.
   double vout=q.c94.hp(q.c46.hp(q.c33.hp(z)*makeup));
   out[c]=input[c]+wet*(vout/peak-input[c]);
   double ma=1-std::exp(-1/(.045*fs)); double va=v-q.inputBias.bias; q.in2+=ma*(va*va-q.in2);q.out2+=ma*(z*z-q.out2);double target=q.in2>1e-8?std::clamp(10*std::log10((q.in2+1e-10)/(q.out2+1e-10)),0.,40.):0.;
   q.meter+=(target-q.meter)*ma;
 }
 l=out[0];if(channels>1)r=out[1];
}
