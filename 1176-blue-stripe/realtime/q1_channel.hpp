#pragma once
#include <algorithm>
#include <cmath>
// Intrinsic Shichman-Hodges B=1 JFET channel law for MNA a la SPICE level1.
// This is not a complete compressor or JFET charge/noise model.
// External RD, RS, both gate junctions, capacitance and noise must be stamped
// independently in the realtime nonlinear circuit solver. SI units.
namespace reva {
struct ChannelCard {double vto, beta, lambda;};
inline constexpr ChannelCard onsemi_region{-1.2590221821,0.0005138674991,0.0151807278311};
struct ChannelStamp {double i, d_drain, d_gate, d_source;};
inline ChannelStamp channel(double vd,double vg,double vs,const ChannelCard& p) noexcept {
 const bool forward=vd>=vs;
 const double low=forward?vs:vd, high=forward?vd:vs;
 const double v=high-low,u=vg-low-p.vto;
 if (u<=0.) return {};
 const double mod=1.+p.lambda*v;
 double q, qv, qu;
 if(v<u) {q=v*(2*u-v);qv=2*(u-v);qu=2*v;}
 else {q=u*u;qv=0.;qu=2*u;}
 const double i=p.beta*q*mod, a=p.beta*(qv*mod+q*p.lambda), b=p.beta*qu*mod;
 return forward?ChannelStamp{i,a,b,-a-b}:ChannelStamp{-i,a+b,-b,-a};
}
} // namespace
