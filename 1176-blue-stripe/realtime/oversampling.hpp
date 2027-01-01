#pragma once
#include <array>
#include "halfband_coefficients.hpp"
// Two cascaded, stateful polyphase halfband stages. At 44.1 kHz, 161 taps,
// passband 0..20 kHz (<0.0001 dB ripple), stopband >=24.1kHz (>104 dB).
// Total linear-phase up/down roundtrip latency: 80 base samples (2x),
// 120 base samples (4x). The second stage uses the same normalized response.
namespace native1176 {
struct Halfband {
 // Mirrored histories eliminate modulo operations from the FIR dot products.
 // Exactly the same 161 taps, sample alignment and arithmetic order.
 std::array<double,162> up{},even{},odd{};int ui=0,di=0;
 std::array<double,2> interpolate(double x){
   up[ui]=up[ui+81]=x;const double* u=up.data()+ui+81;
   double a=u[-40]*2*hb[80],b=0;
   for(int k=0;k<80;++k)b+=2*hb[2*k+1]*u[-k];
   if(++ui==81)ui=0;return {a,b};
 }
 double decimate(double a,double b){
   even[di]=even[di+81]=a;
   double y=hb[80]*even[di+81-40];const double* o=odd.data()+di+81;
   for(int k=1;k<160;k+=2)y+=hb[k]*o[-(k+1)/2];
   odd[di]=odd[di+81]=b;if(++di==81)di=0;return y;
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
