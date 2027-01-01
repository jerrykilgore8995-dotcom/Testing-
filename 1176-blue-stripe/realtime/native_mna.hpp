#pragma once
#include <cmath>
#include <algorithm>
#include <array>
#include <vector>
#include <cstdio>
#include <stdexcept>
#include <utility>
#include <cstdint>
#include <cstring>
#if defined(__AVX2__) || defined(_M_AVX2)
#include <immintrin.h>
#endif
#include "q1_channel.hpp"
namespace native1176 {
enum class Kind {R,C,CQ,RV,V,L,E,F,G,MAG,PWL,J,Q,D,ACV,REVLEAK,PLAY,EXLOSS};
struct Device {Kind kind; int n[5]; double p[25];};
#if defined(REVA_HAIRBALL_V114)
#include "netlist_hairball_v114.hpp"
#elif defined(REVA_FACTORY125_SELECTED_FD333)
#include "netlist_factory125_selected_fd333.hpp"
#else
#include "netlist_generated.hpp"
#endif
constexpr int ND=sizeof(devices)/sizeof(devices[0]);
constexpr double VT=0.0258649257863;
// Dual-number derivatives with respect to two independent junction voltages.
struct D2 {double v,a,b; D2(double v_=0,double a_=0,double b_=0):v(v_),a(a_),b(b_){}};
inline D2 operator+(D2 x,D2 y){return {x.v+y.v,x.a+y.a,x.b+y.b};}
inline D2 operator-(D2 x,D2 y){return {x.v-y.v,x.a-y.a,x.b-y.b};}
inline D2 operator*(D2 x,D2 y){return {x.v*y.v,x.a*y.v+x.v*y.a,x.b*y.v+x.v*y.b};}
inline D2 operator/(D2 x,D2 y){double z=x.v/y.v;return {z,(x.a-z*y.a)/y.v,(x.b-z*y.b)/y.v};}
inline D2 power(D2 x,double q){double y=q==.5?std::sqrt(x.v):std::pow(x.v,q),d=q*y/x.v;return {y,d*x.a,d*x.b};}
// Numerical acceleration of exp, not a changed transistor model.
// Cubic Taylor about cell center; bound on relative remainder < 2.6e-10
// for |remainder|<=1/128, derivative uses the same polynomial.
inline const auto expTable=[](){std::array<double,5761> t{};for(int i=0;i<=5760;++i)t[i]=std::exp(-50.+i/64.);return t;}();
inline D2 expm(D2 x){
 double z,d;
 if(x.v>=-50.&&x.v<=40.){
   const double u=(x.v+50.)*64.;int i=int(u+.5);const double r=(u-i)/64.,a=expTable[i];
   const double r2=r*r;z=a*(1.+r+r2*(.5+r/6.));d=a*(1.+r+.5*r2);
 }else{z=std::exp(std::min(x.v,40.));d=z;if(x.v>40.)z*=1+x.v-40.;}
 return {z-1,d*x.a,d*x.b};
}
// Numerically accelerate the exact depletion charge integral via cubic
// Hermite interpolation, with analytic derivative of the same interpolant.
struct DepPoint {double q,c;};
constexpr int depN=4146;constexpr double depLo=-64.,depScale=64.;
struct DepTable {
 std::array<DepPoint,depN> data{};
 explicit DepTable(double m){for(int i=0;i<depN;++i){double z=depLo+i/depScale;
  data[i]={(1.-std::pow(1.-z,1.-m))/(1.-m),std::pow(1.-z,-m)};}}
};
// Tables end at z=.999...; forward continuation starts at fc=.5.
// Last point z=1 is never read, avoid singular lookup at setup.
inline const DepTable dep031(.31),dep033(.33),dep0333(.333),dep030(.3),dep040(.4),dep050(.5),dep03174(.3174),dep04146(.4146),dep0384(.384),dep03199(.3199);
inline D2 normalizedDep(D2 z,double m){
 const DepTable* table = m==.31?&dep031:m==.33?&dep033:m==.333?&dep0333:m==.3?&dep030:m==.4?&dep040:m==.5?&dep050:m==.3174?&dep03174:m==.4146?&dep04146:m==.384?&dep0384:m==.3199?&dep03199:nullptr;
 if(!table||z.v<depLo||z.v>.75)return (1.-power(1.-z,1.-m))/(1.-m);
 double u=(z.v-depLo)*depScale;int i=int(u);double t=u-i,t2=t*t,t3=t2*t;
 const auto a=table->data[i],b=table->data[i+1];double h=1/depScale;
 double c0=a.q,c1=a.c*h,c2=3*(b.q-a.q)-(2*a.c+b.c)*h,c3=2*(a.q-b.q)+(a.c+b.c)*h;
 double q=c0+t*(c1+t*(c2+t*c3)),g=depScale*(c1+t*(2*c2+3*t*c3));
 return {q,g*z.a,g*z.b};
}
inline D2 depletion(D2 v,double c,double phi,double m,double fc){
 if(c==0)return {};
 const double a=1-fc,vf=fc*phi;
 if(v.v<vf)return c*phi*normalizedDep(v/phi,m);
 const double qf=c*phi/(1-m)*(1-std::pow(a,1-m));
 const double cf=c*std::pow(a,-m); D2 dv=v-vf;
 return qf+cf*dv+.5*cf*m/(phi*a)*dv*dv;
}
struct Step {int r,c;std::vector<int> rows,cols;double inv=0;std::vector<double> lower,upper;};
class Solver {
 using Vec=std::array<double,N>;
 using Mat=std::array<double,N*N>;
 Vec x{},rhs{},delta{},last{},last2{};
#ifdef REVA_HAIRBALL_V114
 Vec noiseRhs{};
 bool noiseEnabled=false;
 uint32_t rng=0x9e3779b9u;
 std::array<std::array<double,8>,ND> flicker{},noiseWeights{};
 std::array<double,8> noiseA{},noiseB{};
 std::array<double,ND> sqrtKF{};
 #if defined(__AVX2__) || defined(_M_AVX2)
 __m256i flickerRng=_mm256_setr_epi32(0x243f6a88,0x85a308d3,0x13198a2e,0x03707344,0xa4093822,0x299f31d0,0x082efa98,0xec4e6c89);
 inline __m256i nextVectorNoise(){
   flickerRng=_mm256_xor_si256(flickerRng,_mm256_slli_epi32(flickerRng,13));
   flickerRng=_mm256_xor_si256(flickerRng,_mm256_srli_epi32(flickerRng,17));
   flickerRng=_mm256_xor_si256(flickerRng,_mm256_slli_epi32(flickerRng,5));
   return flickerRng;
 }
 inline double flickerSample(int id){
   auto r=nextVectorNoise();
   auto total=_mm256_setzero_pd();
   const auto sc=_mm256_set1_pd(3.4641016151377544/4294967296.);
   for(int j=0;j<8;j+=4){
     auto raw=j?_mm256_extracti128_si256(r,1):_mm256_castsi256_si128(r);
     auto z=_mm256_add_pd(_mm256_mul_pd(_mm256_loadu_pd(flicker[id].data()+j),_mm256_loadu_pd(noiseA.data()+j)),
               _mm256_mul_pd(_mm256_mul_pd(_mm256_cvtepi32_pd(raw),sc),_mm256_loadu_pd(noiseB.data()+j)));
     _mm256_storeu_pd(flicker[id].data()+j,z);
     total=_mm256_add_pd(total,_mm256_mul_pd(z,_mm256_loadu_pd(noiseWeights[id].data()+j)));
   }
   auto t=_mm_add_pd(_mm256_castpd256_pd128(total),_mm256_extractf128_pd(total,1));
   return _mm_cvtsd_f64(_mm_add_sd(t,_mm_unpackhi_pd(t,t)));
 }
 #else
 inline double flickerSample(int id){double sum=0;for(int j=0;j<7;++j){auto& z=flicker[id][j];z=noiseA[j]*z+noiseB[j]*uniformNoise();sum+=noiseWeights[id][j]*z;}return sum;}
 #endif
 // Stable relative accuracy across the complete normal floating point range.
 // Linear interpolation of u^(AF/2), u in [1,2], over 256 intervals has
 // worst relative interpolation error under 5e-7 for these two AF values.
 struct FlickerPower {
   std::array<double,257> mant{};std::array<double,2048> exps{};
   explicit FlickerPower(double power){
     for(int i=0;i<=256;i++)mant[i]=std::pow(1.+i/256.,power);
     for(int i=0;i<2048;i++)exps[i]=std::exp2((i-1023)*power);
   }
   double eval(double v)const{
     if(v==0.)return 0.;
     uint64_t bits;std::memcpy(&bits,&v,8);
     int e=int((bits>>52)&2047);uint64_t m=bits&((uint64_t(1)<<52)-1);
     if(e==0||e==2047)return std::pow(v,this==&power9884()?.4942:.4978);
     int k=int(m>>44);double t=double(m&((uint64_t(1)<<44)-1))*(1./17592186044416.);
     return exps[e]*(mant[k]+t*(mant[k+1]-mant[k]));
   }
 };
 static const FlickerPower& power9884(){static const FlickerPower p(.4942);return p;}
 static const FlickerPower& power9956(){static const FlickerPower p(.4978);return p;}
 inline double ampPower(double v,double af)const{
   v=std::abs(v);return af==1.?std::sqrt(v):af==.9884?power9884().eval(v):af==.9956?power9956().eval(v):std::pow(v,.5*af);
 }
 std::array<double,ND> thermalRms{};
 inline double uniformNoise(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return (double(rng)*(1./4294967296.)-.5)*3.4641016151377544;}
 void noiseRate(){for(int j=0;j<7;++j){noiseA[j]=std::exp(-2*3.141592653589793*noiseCorners[j]/rate);noiseB[j]=std::sqrt(1-noiseA[j]*noiseA[j]);}
   for(int id=0;id<ND;++id){
     if(devices[id].kind==Kind::R&&devices[id].p[1]==0)thermalRms[id]=std::sqrt(2*1.380649e-23*300.15*rate/devices[id].p[0]);
     sqrtKF[id]=std::sqrt(noiseCards[id][0]);for(int j=0;j<7;j++)noiseWeights[id][j]=noiseCards[id][3+j];
   }
   (void)power9884();(void)power9956();updateControlNoise();}
 inline void noiseCurrent(int a,int b,double i){if(a)noiseRhs[a]-=i;if(b)noiseRhs[b]+=i;}
 // Sample the stochastic devices once per accepted base integration interval,
 // never inside Newton (that would incorrectly add noise on every iteration).
 void generateNoise(){
   noiseRhs.fill(0);if(!noiseEnabled)return;
   constexpr double kT=1.380649e-23*300.15,qe=1.602176634e-19;
   auto ex=[](double z){return expm(D2{std::clamp(z,-60.,35.)}).v;};
   auto shot=[&](double current){return std::sqrt(qe*std::abs(current)*rate)*uniformNoise();};
   auto white=[&](double conductance){return std::sqrt(2*kT*std::max(0.,conductance)*rate)*uniformNoise();};
   for(int id=0;id<ND;++id){
      const auto& d=devices[id];const auto* p=d.p;const auto* m=noiseCards[id];
      const int a=d.n[0],b=d.n[1],c=d.n[2];double current=0;int na=a,nb=b;
      switch(d.kind){
       case Kind::R:{double g=p[1]>0?ctrlG[int(p[1])]:1/p[0];current=(x[a]-x[b])*g;noiseCurrent(a,b,(p[1]>0?controlThermal[int(p[1])]:thermalRms[id])*uniformNoise());break;}
       case Kind::D:{current=p[0]*ex((x[a]-x[b])/(p[1]*VT));if(p[9]>0&&x[a]<x[b])current-=p[9]*(1-std::exp(std::max(-50.,(x[a]-x[b])/VT)));noiseCurrent(a,b,shot(current));break;}
       case Kind::J:{auto j=reva::channel(x[a],x[b],x[c],{p[0],p[1],p[2]});current=j.i;na=a;nb=c;
          noiseCurrent(a,c,white(std::max(std::abs(j.d_drain),2./3*std::abs(j.d_gate))));
          noiseCurrent(b,c,shot(p[3]*ex((x[b]-x[c])/(p[4]*VT))));noiseCurrent(b,a,shot(p[3]*ex((x[b]-x[a])/(p[4]*VT))));break;}
       case Kind::Q:{double be=x[b]-x[c],bc=x[b]-x[a];double ibe=p[0]*ex(be/(VT*p[7])),ibc=p[0]*ex(bc/(VT*p[8]));
         double qb=(.5*(1+std::sqrt(std::max(1e-12,1+4*(ibe/p[5]+ibc/p[6])))))/(1-bc/p[3]-be/p[4]);
         double ibf=ibe/p[1]+p[9]*ex(be/(VT*p[11])),ibr=ibc/p[2]+p[10]*ex(bc/(VT*p[12]));
         noiseCurrent(a,c,shot((ibe-ibc)/qb));noiseCurrent(b,c,shot(ibf));noiseCurrent(b,a,shot(ibr));current=ibf+ibr;na=b;nb=c;break;}
       default:continue;
      }
      if(m[0]>0)noiseCurrent(na,nb,sqrtKF[id]*ampPower(current,m[1])*flickerSample(id));
   }
 }
 std::array<double,21> controlThermal{};
 void updateControlNoise(){for(size_t i=0;i<controlThermal.size();++i)controlThermal[i]=std::sqrt(2*1.380649e-23*300.15*std::max(0.,ctrlG[i])*rate);}

#endif
 Mat jac{};
 std::array<std::array<double,2>,ND> q1{};
 std::array<std::array<double,2>,ND> qNow{},qa{},qb{},iPrev{};
 struct Plan {std::vector<Step> order;std::vector<int> reset;int staticCount=0;};
 Mat staticJac{};Plan* staticPlan=nullptr;double staticAlpha=-1;bool staticDc=false;bool staticValid=false;
 Plan scratch;std::array<Plan,10> plans;std::array<bool,10> planValid{};Plan* active=&scratch;bool plansReady=false;
 double rate=0,alpha=0,mainsPhase=0,mainsCos=1;double prevInput=0,prevD=0,prevD2=0,cor=0,pwr=0;
 bool dc=true, buildJac=true; int age=0;
 int iterations=0,failures=0,retries=0;int factorAge=4;std::array<double,21> ctrlG{};
 inline double& A(int r,int c){return jac[r*N+c];}
 inline double V(int a,int b) const{return x[a]-x[b];}
 template<bool U> inline void mat(int r,int c,double y){if constexpr(U){if(r&&c)A(r,c)+=y;}}
 inline void res(int r,double y){if(r)rhs[r]-=y;}
 inline void cur(int a,int b,double i){res(a,i);res(b,-i);}
 template<bool U> inline void cross(int a,int b,int c,int d,double g){if constexpr(U){mat<U>(a,c,g);mat<U>(a,d,-g);mat<U>(b,c,-g);mat<U>(b,d,g);}}
 template<bool U> inline void scalar(int a,int b,double i,double g){cur(a,b,i);cross<U>(a,b,a,b,g);}
 template<bool U> inline void dual(int a,int b,int v1p,int v1n,int v2p,int v2n,D2 i){cur(a,b,i.v);cross<U>(a,b,v1p,v1n,i.a);cross<U>(a,b,v2p,v2n,i.b);}
 inline D2 dyn(D2 q,int id,int slot){qNow[id][slot]=q.v;qa[id][slot]=q.a;qb[id][slot]=q.b;return dc?D2{}:alpha*(q-q1[id][slot])-iPrev[id][slot];}
 template<int id> static constexpr bool pairedR(){
   if constexpr(id+1>=ND)return false;
   else return devices[id].kind==Kind::R&&devices[id+1].kind==Kind::RV&&
       devices[id].n[0]==devices[id+1].n[0]&&devices[id].n[1]==devices[id+1].n[1]&&
       (devices[id].p[0]==devices[id+1].p[0]
#ifdef REVA_HAIRBALL_V114
       ||(devices[id].n[0]==detNode&&devices[id].n[1]==attackWiperNode)
#endif
       );
 }
 template<int id,bool U> inline void stampOne(double input,bool pattern){
     constexpr auto &d=devices[id];constexpr int a=d.n[0],b=d.n[1],c=d.n[2],e=d.n[3],f=d.n[4];const auto *p=d.p;const double v=V(a,b);
     switch(d.kind){
       case Kind::R:{if constexpr(pairedR<id>())break;const double g=p[1]>0?(pattern?1:ctrlG[int(p[1])]):1/p[0];scalar<U>(a,b,v*g,g);break;}
       case Kind::REVLEAK:{
         // Independent FD333 reverse leakage diagnostic. SPICE BL2/BL3
         // direction is cathode-to-anode, no alteration of the forward diode.
         const double z=std::tanh((v-p[1])/p[2]);
         scalar<U>(a,b,p[0]*(1.+z),pattern?1:p[0]*(1.-z*z)/p[2]);break;}
       case Kind::PLAY:{
         double w=V(c,e),z=std::max(w-p[0],0.)+std::min(w+p[0],0.);
         cur(a,b,p[1]*z);cross<U>(a,b,c,e,pattern?p[1]:(std::abs(w)>p[0]?p[1]:0.));break;}
       case Kind::EXLOSS:{
         double z=std::abs(v)+p[1],r=std::sqrt(z);
         scalar<U>(a,b,p[0]*v/r,p[0]*(1/r-.5*std::abs(v)/(z*r)));break;}
       case Kind::RV:{double z=1-p[1]*std::abs(v);double conductance=1/p[0];
#ifdef REVA_HAIRBALL_V114
         if constexpr(a==detNode&&b==attackWiperNode)conductance=ctrlG[20];
#endif
         if constexpr(id>0&&pairedR<id-1>())scalar<U>(a,b,v*conductance/z,conductance/(z*z));
         else scalar<U>(a,b,v*conductance*(1/z-1),((1/(z*z))-1)*conductance);
         break;}
       case Kind::C:case Kind::CQ:{double q=p[0]*(v+p[1]*v*v+p[2]*v*v*v),g=p[0]*(1+2*p[1]*v+3*p[2]*v*v);D2 z=dyn({q,g,0},id,0);scalar<U>(a,b,z.v,pattern?1:z.a);break;}
       case Kind::ACV:case Kind::V:case Kind::E:case Kind::L:{
         cur(a,b,x[c]);mat<U>(a,c,1);mat<U>(b,c,-1);
         double err=v;mat<U>(c,a,1);mat<U>(c,b,-1);
         if(d.kind==Kind::V)err-=(c==inputBranch?input:p[0]);
         if(d.kind==Kind::ACV)err-=p[0]*mainsCos;
         if(d.kind==Kind::E){err-=p[0]*V(e,f);mat<U>(c,e,-p[0]);mat<U>(c,f,p[0]);}
         if(d.kind==Kind::L){auto z=dyn({p[0]*x[c],p[0],0},id,0);err-=z.v;mat<U>(c,c,pattern?-1:-z.a);}
         res(c,err);break;}
       case Kind::G:{double w=V(c,e);cur(a,b,p[0]*w);cross<U>(a,b,c,e,p[0]);break;}
       case Kind::F:cur(a,b,p[0]*x[c]);mat<U>(a,c,p[0]);mat<U>(b,c,-p[0]);break;
       case Kind::MAG:{double y=x[c],g=1/p[0]+3*p[1]*y*y;cur(a,b,y/p[0]+p[1]*y*y*y);cross<U>(a,b,c,0,g);break;}
       case Kind::PWL:{int lo=int(p[0]),hi=lo+int(p[1])-1;const double y=x[c];while(hi-lo>1){int mid=(lo+hi)/2;if(y<curve[mid][0])hi=mid;else lo=mid;}double g=(curve[hi][1]-curve[lo][1])/(curve[hi][0]-curve[lo][0]);cur(a,b,curve[lo][1]+g*(y-curve[lo][0]));cross<U>(a,b,c,0,g);break;}
       case Kind::D:{D2 w{v,1,0};D2 i=p[0]*expm(w/(p[1]*VT));
         if(p[7]<1e20){double knee=p[7]-p[1]*VT*std::log(p[8]/p[0]);if(v<-knee)i=-p[0]*(1.+expm((0.-w-knee)/(p[1]*VT)));}
         if constexpr(d.p[9]>0){if(v<0){const double e=std::exp(std::max(-50.,v/VT));i=i+D2{-p[9]*(1-e),p[9]*e/VT,0};}}
         D2 q=depletion(w,p[2],p[3],p[4],p[5])+p[6]*i;auto z=i+dyn(q,id,0);scalar<U>(a,b,z.v,pattern?std::max(z.a,1e-8):z.a);break;}
       case Kind::J:{
         auto z=reva::channel(x[a],x[b],x[c],{p[0],p[1],p[2]});cur(a,c,z.i);mat<U>(a,a,z.d_drain);mat<U>(a,b,z.d_gate);mat<U>(a,c,z.d_source);mat<U>(c,a,-z.d_drain);mat<U>(c,b,-z.d_gate);mat<U>(c,c,-z.d_source);
         if(pattern){cross<U>(a,c,a,c,1);cross<U>(a,c,b,c,1);}
         D2 gs{V(b,c),1,0},gd{V(b,a),1,0};
         auto igs=p[3]*expm(gs/(p[4]*VT))+dyn(depletion(gs,p[5],p[7],p[8],p[9]),id,0);
         auto igd=p[3]*expm(gd/(p[4]*VT))+dyn(depletion(gd,p[6],p[7],p[8],p[9]),id,1);
         scalar<U>(b,c,igs.v,pattern?1:igs.a+1e-12);scalar<U>(b,a,igd.v,pattern?1:igd.a+1e-12);break;}
       case Kind::Q:{
         D2 be{V(b,c),1,0},bc{V(b,a),0,1};
         D2 ibe=p[0]*expm(be/(VT*p[7])),ibc=p[0]*expm(bc/(VT*p[8]));
         D2 qb0=1./(1.-bc/p[3]-be/p[4]);
         D2 arg=1.+4.*(ibe/p[5]+ibc/p[6]);D2 qb=qb0*.5*(1.+power(arg,.5));
         D2 ibf=ibe/p[1]+p[9]*expm(be/(VT*p[11])),ibr=ibc/p[2]+p[10]*expm(bc/(VT*p[12]));
         D2 tf=p[20];
         if(p[24]&&ibe.v>0&&p[22]>0&&p[23]>0){D2 k=ibe/(ibe+p[22]);tf=tf*(1.+p[24]*(1.+expm(bc/(1.44*p[23])))*k*k);}
         D2 qbe=depletion(be,p[13],p[14],p[15],p[19])+tf*ibe/qb;
         D2 qbc=depletion(bc,p[16],p[17],p[18],p[19])+p[21]*ibc;
         D2 ce=(ibe-ibc)/qb;
         dual<U>(a,c,b,c,b,a,ce);
         dual<U>(b,c,b,c,b,a,ibf+dyn(qbe,id,0));
         dual<U>(b,a,b,c,b,a,ibr+dyn(qbc,id,1));
         if(pattern){cross<U>(a,c,a,c,1);cross<U>(a,c,b,c,1);cross<U>(b,c,b,a,1);cross<U>(b,a,b,c,1);}
         break;}
     }
   }
 template<int I> static constexpr bool nonlinearDevice(){
   constexpr auto k=devices[I].kind;
   return k==Kind::D||k==Kind::Q||k==Kind::J||k==Kind::CQ||k==Kind::RV||
      k==Kind::MAG||k==Kind::PWL||k==Kind::PLAY||k==Kind::EXLOSS||k==Kind::REVLEAK;
 }
 template<bool U,std::size_t... I> void allStamp(double input,bool pattern,std::index_sequence<I...>){(stampOne<I,U>(input,pattern),...);}
 template<std::size_t... I> void mixedStamp(double input,std::index_sequence<I...>){(stampOne<I,nonlinearDevice<I>()>(input,false),...);}
 template<int I> inline void linearStampOne(){if constexpr(!nonlinearDevice<I>())stampOne<I,true>(0,false);}
 template<std::size_t... I> void linearStamp(std::index_sequence<I...>){(linearStampOne<I>(),...);}
 void prepareStaticJac(){
   jac.fill(0);rhs.fill(0);A(0,0)=1;
   linearStamp(std::make_index_sequence<ND>{});
   for(int i=1;i<Nnode;i++)A(i,i)+=1e-12;
   // The initial consecutive pivots have no nonlinear entries in either
   // their row or column. Factor exactly once per control/rate/plan change.
   for(int k=0;k<active->staticCount;k++){
     auto &s=active->order[k];double pivot=A(s.r,s.c);
     if(!std::isfinite(pivot)||std::abs(pivot)<1e-18){staticValid=false;return;}
     s.inv=1/pivot;
     for(size_t j=0;j<s.cols.size();j++)s.upper[j]=A(s.r,s.cols[j]);
     for(size_t r=0;r<s.rows.size();r++){int i=s.rows[r];double z=A(i,s.c)*s.inv;s.lower[r]=z;
       for(size_t j=0;j<s.cols.size();j++)A(i,s.cols[j])-=z*s.upper[j];
       A(i,s.c)=z;
     }
   }
   // All entries in static-prefix rows/columns and static Schur updates are
   // stored. Nonlinear stamps are added only to the remaining submatrix.
   for(size_t i=0;i<active->reset.size();i++)staticJac[i]=jac[active->reset[i]];staticPlan=active;staticAlpha=alpha;staticDc=dc;staticValid=true;
 }
 bool usingStatic=false;
 void stamp(double input,bool pattern=false,bool update=true,bool raw=false){
   buildJac=update;
   if(update){
     usingStatic=!raw&&!pattern&&!active->reset.empty();
     if(usingStatic&&(!staticValid||staticPlan!=active||staticAlpha!=alpha||staticDc!=dc))prepareStaticJac();
     usingStatic=usingStatic&&staticValid;
     if(usingStatic){size_t i=0;for(int k:active->reset)jac[k]=staticJac[i++];}
     else if(active->reset.empty()||pattern||raw)jac.fill(0);else for(int k:active->reset)jac[k]=0;
   }
   rhs.fill(0);
#ifdef REVA_HAIRBALL_V114
   if(noiseEnabled&&!dc&&!pattern)rhs=noiseRhs;
#endif
   if(update&&!usingStatic)A(0,0)=1;
   if(update&&usingStatic)mixedStamp(input,std::make_index_sequence<ND>{});
   else if(update)allStamp<true>(input,pattern,std::make_index_sequence<ND>{});
   else allStamp<false>(input,pattern,std::make_index_sequence<ND>{});
   for(int i=1;i<Nnode;++i){if(update&&!usingStatic)A(i,i)+=1e-12;res(i,1e-12*x[i]);}
 }
 // Markowitz symbolic sparse elimination; structural matching is based on
 // a nonzero Jacobian pattern. Pivots are selected once, not in process().
 void setupOrder(){
   active->order.clear();active->reset.clear();active->staticCount=0;staticValid=false;
   stamp(0,true,true,true);
   std::array<bool,N> activeR{},activeC{};activeR.fill(true);activeC.fill(true);
   std::array<bool,N*N> pat{};for(int k=0;k<N*N;++k)pat[k]=jac[k]!=0; stamp(0,false,true,true); for(int k=0;k<N*N;++k)pat[k]=pat[k]||jac[k]!=0;
   std::array<bool,N> dynNode{};
   for(const auto &d:devices){auto k=d.kind;if(k==Kind::D||k==Kind::Q||k==Kind::J||k==Kind::CQ||k==Kind::RV||k==Kind::MAG||k==Kind::PWL||k==Kind::PLAY||k==Kind::EXLOSS||k==Kind::REVLEAK)
      for(int j:d.n)if(j)dynNode[j]=true;}
   bool staticPhase=true;
   for(int k=0;k<N;++k){
     int pr=-1,pc=-1,best=10000000;double bestG=0;
     std::array<int,N> nr{},nc{};
     for(int i=0;i<N;++i)if(activeR[i])for(int j=0;j<N;++j)if(activeC[j]&&pat[i*N+j]){++nr[i];++nc[j];}
     // Require original physical pivot (or symbolic-fill numeric pivot as last resort).
     for(int i=0;i<N;++i)if(activeR[i]&&(!staticPhase||!dynNode[i])){
       double mx=0;for(int j=0;j<N;++j)if(activeC[j])mx=std::max(mx,std::abs(A(i,j)));
       for(int j=0;j<N;++j)if(activeC[j]&&pat[i*N+j]&&(!staticPhase||!dynNode[j])){
          const double g=std::abs(A(i,j));if(g<1e-15||g<mx*1e-8)continue;
          const int score=(nr[i]-1)*(nc[j]-1);
          if(score<best||(score==best&&g>bestG)){best=score;bestG=g;pr=i;pc=j;}
       }
     }
     if(pr<0&&staticPhase){staticPhase=false;active->staticCount=k;--k;continue;}
     if(pr<0)throw std::runtime_error("symbolic pivot failed");
     Step s{pr,pc,{},{}};for(int i=0;i<N;++i)if(activeR[i]&&i!=pr&&pat[i*N+pc])s.rows.push_back(i);
     for(int j=0;j<N;++j)if(activeC[j]&&j!=pc&&pat[pr*N+j])s.cols.push_back(j);
     for(int i:s.rows){double fac=A(i,pc)/A(pr,pc);for(int j:s.cols){pat[i*N+j]=true;A(i,j)-=fac*A(pr,j);}A(i,pc)=0;}
     s.lower.resize(s.rows.size());s.upper.resize(s.cols.size());active->order.push_back(std::move(s));activeR[pr]=false;activeC[pc]=false;
   }
   for(int k=0;k<N*N;++k)if(pat[k])active->reset.push_back(k);
 }
 static inline void eliminateRow(double* row,const int* c,const double* u,int n,double z){
   // Most Markowitz rows have <=4 fill positions. Unrolled small cases
   // retain the same floating-point operations and avoid a loop per row.
   switch(n){
    case 8:row[c[7]]-=z*u[7];[[fallthrough]];
    case 7:row[c[6]]-=z*u[6];[[fallthrough]];
    case 6:row[c[5]]-=z*u[5];[[fallthrough]];
    case 5:row[c[4]]-=z*u[4];[[fallthrough]];
    case 4:row[c[3]]-=z*u[3];[[fallthrough]];
    case 3:row[c[2]]-=z*u[2];[[fallthrough]];
    case 2:row[c[1]]-=z*u[1];[[fallthrough]];
    case 1:row[c[0]]-=z*u[0];[[fallthrough]];
    case 0:break;
    default:for(int j=0;j<n;j++)row[c[j]]-=z*u[j];break;
   }
 }
 bool linSolve(bool factor){
   int ordinal=0;
   for(auto &s:active->order){
     const bool calc=factor&&(!usingStatic||ordinal>=active->staticCount);++ordinal;
     const int rn=int(s.rows.size()),cn=int(s.cols.size());
     const double pivotRhs=rhs[s.r];
     if(calc){
       const double p=A(s.r,s.c);if(!std::isfinite(p)||std::abs(p)<1e-18)return false;s.inv=1/p;
       const double* piv=&A(s.r,0);const int* c=s.cols.data();
       for(int j=0;j<cn;j++)s.upper[j]=piv[c[j]];
       for(int rr=0;rr<rn;rr++){
         int i=s.rows[rr];double* row=&A(i,0);double z=row[s.c]*s.inv;s.lower[rr]=z;
         if(z!=0.){eliminateRow(row,c,s.upper.data(),cn,z);row[s.c]=z;rhs[i]-=z*pivotRhs;}
       }
     }else{
       // Cached exact lower factor, contiguous and independent of the
       // physical sparse matrix's row-major layout.
       for(int rr=0;rr<rn;rr++)rhs[s.rows[rr]]-=s.lower[rr]*pivotRhs;
     }
   }
   for(auto it=active->order.rbegin();it!=active->order.rend();++it){
     auto &s=*it;double z=rhs[s.r];int n=int(s.cols.size());const int* c=s.cols.data();const double* u=s.upper.data();
     for(int j=0;j<n;j++)z-=u[j]*delta[c[j]];
     delta[s.c]=z*s.inv;
   }
   return true;
 }
 // Update committed charge to the accepted Newton point, using the exact
 // derivative of the charge law. With small final voltage steps, the
 // omitted second-order term is much smaller than integration truncation.
 template<int id> inline void correctCharge(double step){
   constexpr auto &d=devices[id];constexpr int a=d.n[0],b=d.n[1],c=d.n[2];
   // Commit the exact capacitor polynomial at the accepted node voltage.
   // This preserves charge on C1/C22/C27 and all lossy capacitor branches
   // rather than accumulating a first-order residual at every Newton step.
   if constexpr(d.kind==Kind::CQ){const double v=V(a,b);qNow[id][0]=d.p[0]*(v+d.p[1]*v*v+d.p[2]*v*v*v);}
   if constexpr(d.kind==Kind::C)qNow[id][0]+=step*qa[id][0]*(delta[a]-delta[b]);
   if constexpr(d.kind==Kind::D)qNow[id][0]+=step*qa[id][0]*(delta[a]-delta[b]);
   if constexpr(d.kind==Kind::L)qNow[id][0]+=step*qa[id][0]*delta[c];
   if constexpr(d.kind==Kind::J){qNow[id][0]+=step*qa[id][0]*(delta[b]-delta[c]);qNow[id][1]+=step*qa[id][1]*(delta[b]-delta[a]);}
   if constexpr(d.kind==Kind::Q){double be=delta[b]-delta[c],bc=delta[b]-delta[a];for(int j=0;j<2;++j)qNow[id][j]+=step*(qa[id][j]*be+qb[id][j]*bc);}
 }
 template<std::size_t... I> void correctAll(double step,std::index_sequence<I...>){(correctCharge<I>(step),...);}
 // SPICE-style junction step limiting: large voltage changes across
 // linear nodes/transformer windings do not require exponential limiting.
 // Only prevent Newton from driving a forward-biased or avalanche junction
 // excessively far into its exponential region in a single iteration.
 inline void limitJunction(int a,int b,double &step,double threshold=.45)const{
   double dv=delta[a]-delta[b],v=x[a]-x[b];
   if(dv>.15&&v+dv>threshold)step=std::min(step,.15/dv);
 }
 template<int id> inline void limitOne(double& step)const{
   constexpr auto &d=devices[id];constexpr int a=d.n[0],b=d.n[1],c=d.n[2];
   if constexpr(d.kind==Kind::Q){limitJunction(b,c,step);limitJunction(b,a,step);}
   if constexpr(d.kind==Kind::J){limitJunction(b,c,step,.3);limitJunction(b,a,step,.3);}
   if constexpr(d.kind==Kind::D){
      limitJunction(a,b,step);
      if(d.p[7]<1e20){double knee=d.p[7]-d.p[1]*VT*std::log(d.p[8]/d.p[0]);limitJunction(b,a,step,knee);}
   }
 }
 template<std::size_t... I> void limitAll(double& step,std::index_sequence<I...>)const{(limitOne<I>(step),...);}
 // Convergence gate in the *nonlinear constitutive variables*. The
 // MNA solve enforces the linear KCL equations simultaneously. Large
 // corrections to linear voltages do not themselves imply nonlinear error.
 // This is a numerical tolerance and is tested against tight-SPICE traces.
 template<int id> inline bool okOne()const{
   constexpr auto &d=devices[id];constexpr int a=d.n[0],b=d.n[1],c=d.n[2];const auto *p=d.p;
   if constexpr(d.kind==Kind::Q){
     double be=delta[b]-delta[c],bc=delta[b]-delta[a];
     if(std::max(x[b]-x[c],x[b]-x[c]-be)>.35&&std::abs(be)>1.3e-3)return false;
     if(std::max(x[b]-x[a],x[b]-x[a]-bc)>.35&&std::abs(bc)>1.3e-3)return false;
     if(std::abs(bc)>0.10)return false;
   }
   if constexpr(d.kind==Kind::J){
     double vds=x[a]-x[c],du=delta[b]-(vds>=0?delta[c]:delta[a]);
     double u=x[b]-std::min(x[a],x[c])-p[0];
     if(std::abs(du)>.0007+.003*std::abs(u))return false;
     if(std::abs(vds)<u+.015 &&std::abs(delta[a]-delta[c])>.001+.016*std::abs(vds))return false;
   }
   if constexpr(d.kind==Kind::D){
     double v=x[a]-x[b],dv=delta[a]-delta[b],knee=p[7]-p[1]*VT*std::log(p[8]/p[0]);
     if((std::max(v,v-dv)>.25||(p[7]<1e20&&std::min(v,v-dv)<-knee))&&std::abs(dv)>1.3e-3)return false;
   }
   if constexpr(d.kind==Kind::CQ||d.kind==Kind::RV){if(std::abs(delta[a]-delta[b])>.075)return false;}
   if constexpr(d.kind==Kind::PLAY){if(std::abs(delta[c]-delta[d.n[3]])>1e-5)return false;}
   if constexpr(d.kind==Kind::MAG||d.kind==Kind::PWL){if(std::abs(delta[c])>.0002)return false;}
   return true;
 }
 template<std::size_t... I> bool okAll(std::index_sequence<I...>)const{return (okOne<I>()&&...);}
 bool solve(double input,int limit,bool robust=false){
   for(int k=0;k<limit;++k){
     bool fresh=robust||(k==0?(age==0||age>=factorAge):(k==1||k==3||k==6||k==9||k==12)); stamp(input,false,fresh);if(!linSolve(fresh))return false;++iterations;if(fresh)age=1;
     double maxv=0,step=1;
     for(int i=1;i<N;++i){
       if(!std::isfinite(delta[i]))return false;
       if(i<Nnode)maxv=std::max(maxv,std::abs(delta[i]));
     }
     // Newton voltage-step limiting to avoid exponential overflow; no audio clipping.
     if(maxv>.15)limitAll(step,std::make_index_sequence<ND>{});
     for(int i=1;i<N;++i)x[i]+=step*delta[i];
     if(robust?maxv<5e-7:(maxv<7e-4||(step==1&&okAll(std::make_index_sequence<ND>{})))){correctAll(step,std::make_index_sequence<ND>{});++age;return true;}
   }
   return false;
 }
 template<int id> inline void commitOne(){
   constexpr auto k=devices[id].kind;
   if constexpr(k==Kind::C||k==Kind::CQ||k==Kind::L||k==Kind::D||k==Kind::J||k==Kind::Q){
     iPrev[id][0]=alpha*(qNow[id][0]-q1[id][0])-iPrev[id][0];q1[id][0]=qNow[id][0];
     if constexpr(k==Kind::J||k==Kind::Q){iPrev[id][1]=alpha*(qNow[id][1]-q1[id][1])-iPrev[id][1];q1[id][1]=qNow[id][1];}
   }
 }
 template<std::size_t... I> void commitAll(std::index_sequence<I...>){(commitOne<I>(),...);}
 void commit(){commitAll(std::make_index_sequence<ND>{});}
 public:
 // Pot fractions refer to the actual electrical tracks in the SPICE bench.
 // Input follows the independent measured two-deck equivalent from controls.py.
 void setControls(double input,double output,double attack,double release,int ratio,bool gr=true,bool all=false){
   auto track=[](double x,double end,double mid){double k=2*std::log(end/mid-1);return std::max(.01,end*std::expm1(k*x)/std::expm1(k));};
   input=std::clamp(input,0.,1.);output=std::clamp(output,0.,1.);attack=std::clamp(attack,0.,1.);release=std::clamp(release,0.,1.);
   #ifdef REVA_HAIRBALL_V114
   const double k=std::pow(10.,4*(1-input));
   const double series=std::max(.01,600*(k-1)/(k+1));
   const double shunt=std::min(1e12,1200*k/std::max(k*k-1,1e-12));
   ctrlG[1]=ctrlG[18]=1/series;ctrlG[2]=1/shunt;
   ctrlG[19]=1/std::max(.001,2000*calibratedBias);ctrlG[20]=1/attackShunt;
#else
   ctrlG[1]=1/track(1-input,315000,6000);ctrlG[2]=1/track(input,35000,80);
#endif
   ctrlG[3]=1/std::max(.01,250000*(1-output));ctrlG[4]=1/std::max(.01,250000*output);
   ctrlG[5]=1/std::max(.001,25000*attack);ctrlG[6]=1/std::max(.001,25000*(1-attack));
   #ifdef REVA_HAIRBALL_V114
   ctrlG[7]=1/std::max(.001,releaseTrack*release);ctrlG[8]=1/std::max(.001,releaseTrack*(1-release));
#else
   ctrlG[7]=1/std::max(.001,5e6*release);ctrlG[8]=1/std::max(.001,5e6*(1-release));
#endif
   const int rr[]={4,8,12,20};for(int i=0;i<4;++i){ctrlG[9+i]=(gr&&(all||rr[i]==ratio))?100:0;ctrlG[13+i]=(all||rr[i]==ratio)?100:0;}
   ctrlG[17]=gr?0:1000;age=0;staticValid=false;
#ifdef REVA_HAIRBALL_V114
   updateControlNoise();
#endif
   int ix=(all?4:ratio==4?0:ratio==8?1:ratio==12?2:3)+(gr?0:5);if(plansReady&&planValid[ix])active=&plans[ix];
 }
 // Test/prepare helper: solve the DC operating point for independently
 // started knob settings; may allocate, must run off audio thread.
 bool initializeControls(double input,double output,double attack,double release,int ratio,bool gr=true,bool all=false){
   const auto previous=x;
   setControls(input,output,attack,release,ratio,gr,all);active=&scratch;
   mainsPhase=0;mainsCos=1; dc=true; age=0;
   bool solved=false;
   for(int attempt=0;attempt<3&&!solved;++attempt){
#ifdef REVA_HAIRBALL_V114
      const int ix=(all?4:ratio==4?0:ratio==8?1:ratio==12?2:3)+(gr?0:5);
      const double* seed=attempt==0?switchDC[ix]:attempt==1?dcInitial:previous.data();
#else
      const double* seed=attempt==0?dcInitial:previous.data();
#endif
      std::copy(seed,seed+N,x.begin());age=0;staticValid=false;
      try {setupOrder();solved=solve(0,400,true);}
      catch(const std::exception&){solved=false;}
   }
   if(!solved){dc=false;x=previous;return false;}
   q1=qNow;iPrev={};last=last2=x;dc=false;age=0;
   try {setupOrder();}catch(const std::exception&){return false;}
   return true;
 }
 // Prepare and cache a pivot ordering for each switch topology. Control
 // changes preserve capacitor/inductor states; no allocation in process().
 bool prepareSwitchPlans(double input,double output,double attack,double release,int ratio,bool gr=true,bool all=false){
   plansReady=false;int rr[]={4,8,12,20,4};
   for(int i=0;i<10;++i){bool g=i<5;int j=i%5;
      planValid[i]=initializeControls(input,output,attack,release,rr[j],g,j==4);
      if(planValid[i])plans[i]=scratch;
   }
   bool ok=initializeControls(input,output,attack,release,ratio,gr,all);plansReady=true;
   setControls(input,output,attack,release,ratio,gr,all);return ok;
 }
 explicit Solver(double sr):rate(sr),alpha(2.*sr){
    setControls(initialInput,initialOutput,1,0,initialRatio);
    std::copy(dcInitial,dcInitial+N,x.begin());
    // Initialize intrinsic nodes from their external terminal voltages if
    // ngspice does not expose the internal operating-point vector.
    for(auto& d:devices)if(d.kind==Kind::R&&d.n[1]&&x[d.n[1]]==0&&x[d.n[0]]!=0&&d.p[0]<=10)x[d.n[1]]=x[d.n[0]];
    // Transient symbolic structure; exact numeric DC solve uses same order
    // only when the capacitors are connected as initial charge companions.
    dc=false;stamp(0);q1=qNow;iPrev={};setupOrder();
    for(int i=0;i<32;++i)if(!solve(0,100)){++failures;break;}else{commit();} last=last2=x;
 }
 double process(double input){
   const double oldInput=prevInput,oldPhase=mainsPhase;
#ifdef REVA_HAIRBALL_V114
   if(noiseEnabled)generateNoise();
#endif
   mainsPhase+=2*3.141592653589793*60/rate;if(mainsPhase>=2*3.141592653589793)mainsPhase-=2*3.141592653589793;mainsCos=std::cos(mainsPhase);// The extrapolator only supplies a Newton initial guess. It does not
   // change any device law or the accepted implicit circuit equations.
   double d=input-prevInput;cor=.96*cor+.04*prevD*(d+prevD2);pwr=.96*pwr+.04*prevD*prevD;
   double k=pwr>1e-15?std::clamp(cor/pwr,0.,2.):2.;prevInput=input;prevD2=prevD;prevD=d;
   auto prev=x;for(int i=1;i<N;++i)x[i]+=k*(x[i]-last[i])-(last[i]-last2[i]);
   if(!solve(input,20)){
      ++retries;x=prev;age=0;
      if(!solve(input,90,true)){
        // Retry the same physical interval with smaller implicit integration
        // steps. Preserve and rollback charges/inductor currents on failure.
        // No altered component values, envelope coefficients or sample holds
        // during successful adaptive recovery.
        const auto savedQ=q1,savedI=iPrev;
        const double fullAlpha=alpha,endPhase=mainsPhase;
        bool recovered=false;
        for(int parts: {2,4,8}){
          x=prev;q1=savedQ;iPrev=savedI;alpha=fullAlpha*parts;age=0;
          bool good=true;
          for(int j=1;j<=parts;j++){
            const double frac=double(j)/parts;
            mainsPhase=std::fmod(oldPhase+2*3.141592653589793*60/rate*frac,2*3.141592653589793);
            mainsCos=std::cos(mainsPhase);
            if(!solve(oldInput+(input-oldInput)*frac,160,true)){good=false;break;}
            commit();
          }
          if(good){recovered=true;break;}
        }
        alpha=fullAlpha;mainsPhase=endPhase;mainsCos=std::cos(mainsPhase);age=0;
        if(!recovered){x=prev;q1=savedQ;iPrev=savedI;++failures;return x[outNode];}
        last2=last;last=prev;return x[outNode];
      }
   }
   last2=last;last=prev;commit();return x[outNode];
 }
 double cv()const{return x[cvNode];}
#ifdef REVA_HAIRBALL_V114
 // Instrumentation only: keep physical capacitor/inductor charges and
 // current continuity when changing the transient observation step size.
 void enableNoise(bool enabled){noiseEnabled=enabled;noiseRate();if(!enabled)noiseRhs.fill(0);}
 void seedNoise(uint32_t seed){
   rng=seed?seed:0x9e3779b9u;
#if defined(__AVX2__) || defined(_M_AVX2)
   uint32_t q=rng, lanes[8];for(auto& v:lanes){q+=0x9e3779b9u;uint32_t z=q;z=(z^(z>>16))*0x85ebca6bu;z=(z^(z>>13))*0xc2b2ae35u;v=(z^(z>>16));if(!v)v=1;}
   flickerRng=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(lanes));
#endif
   flicker={};noiseRhs.fill(0);
 }
 void setFactorAge(int n){factorAge=std::max(1,n);age=0;}
 void instrumentRate(double sr){rate=sr;alpha=2*sr;noiseRate();age=0;prevD=prevD2=cor=pwr=0;last=last2=x;}
 double gate()const{return x[gateNode];}
 double inputVolts()const{return x[inputNode];}
 double meterVolts()const{return x[meterPlusNode]-x[meterMinusNode];}
 void setAttackShunt(double r){ctrlG[20]=1/r;updateControlNoise();age=0;staticValid=false;}
 void setBias(double b){ctrlG[19]=1/std::max(.001,2000*b);updateControlNoise();age=0;staticValid=false;}
#endif
 double nodeVoltage(int i)const{return x[i];}
 int fails()const{return failures;}
 int fallbacks()const{return retries;}
 int iters()const{return iterations;}
 int nonzeros()const{return int(active->reset.size());}
 void dump()const{for(int i=0;i<N;++i)std::printf("%s %.9g (ref %.9g)\n",names[i],x[i],dcInitial[i]);}
};
}
