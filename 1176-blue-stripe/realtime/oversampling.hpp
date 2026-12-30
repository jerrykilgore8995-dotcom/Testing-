#pragma once
#include <array>
#include "halfband_coefficients.hpp"
// Two cascaded, stateful polyphase halfband stages. At 44.1 kHz, 161 taps,
// passband 0..20 kHz (<0.0001 dB ripple), stopband >=24.1kHz (>104 dB).
// Total linear-phase up/down roundtrip latency: 80 base samples (2x),
// 120 base samples (4x). The second stage uses the same normalized response.
namespace native1176 {
struct Halfband {
 std::array<double,81> up{};std::array<double,161> down{};int ui=0,di=0;
 std::array<double,2> interpolate(double x){
   up[ui]=x;double a=up[(ui+81-40)%81]*2*hb[80],b=0;
   for(int k=0;k<80;++k)b+=2*hb[2*k+1]*up[(ui+81-k)%81];
   ui=(ui+1)%81;return {a,b};
 }
 double decimate(double a,double b){
   down[di]=a;double y=hb[80]*down[(di+161-80)%161];
   for(int k=1;k<160;k+=2)y+=hb[k]*down[(di+161-k)%161];
   di=(di+1)%161;down[di]=b;di=(di+1)%161;return y;
 }
};
template<class Core> struct Oversampler {
 Core& core;Halfband h1,h2;int factor;
 Oversampler(Core& c,int os):core(c),factor(os){}
 static int latency(int os){return os==4?120:os==2?80:0;}
 double process(double x){
   if(factor==1)return core.process(x);
   auto a=h1.interpolate(x);
   if(factor==2){double p=core.process(a[0]),q=core.process(a[1]);return h1.decimate(p,q);}
   double y[2];
   for(int i=0;i<2;++i){auto b=h2.interpolate(a[i]);double p=core.process(b[0]),q=core.process(b[1]);y[i]=h2.decimate(p,q);}
   return h1.decimate(y[0],y[1]);
 }
};
}
