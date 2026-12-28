#pragma once
#include <array>
namespace e26e27 {
// Frozen tolerance specimen: 5% total L/R spread for corresponding single
// capacitors, 1% total L/R spread for coupling pairs and 1% spread within
// each opposing pair. Shared timing caps have independent +/-5% offsets.
// Factor signs reproducibly selected for this virtual specimen, not a
// measurement of a particular console. Nominal historical values unchanged.
inline constexpr std::array<double,2> c9Scale{1.025,.975};
inline constexpr std::array<double,2> c18Scale{.975,1.025};
inline constexpr std::array<double,2> inputPairScale{1.005,.995};
inline constexpr std::array<double,2> outputPairScale{.995,1.005};
inline constexpr std::array<double,2> c7Scale{.975,1.025};
inline constexpr std::array<double,2> c10Scale{1.025,.975};
inline constexpr std::array<double,2> c15Scale{1.025,.975};
inline constexpr std::array<double,2> c17Scale{.975,1.025};
inline constexpr double c11ControlScale=1.05,c12ControlScale=.95;
inline constexpr std::array<double,4> manualCapScale{1.05,.95,1.05,.95};
inline constexpr double autoFilmScale=1.05,autoTaScale=.95;
// Exact low-order series charge reduction for two opposite 10uF capacitors.
// q=c*v*(1+a2*v+a3*v^2). The paired linear C, quadratic cancellation
// residual and cubic coefficient follow from the inverse series law.
struct PairCharge {double c,a2,a3;};
inline PairCharge pairCharge(double nominal,double meanScale,int sign){
    double c1=nominal*meanScale*(1+sign*.005),c2=nominal*meanScale*(1-sign*.005);
    constexpr double a2=1.2e-4,a3=1.76e-5;
    double A=1/c1+1/c2;
    double B=a2*(1/(c2*c2)-1/(c1*c1));
    double D=(2*a2*a2-a3)*(1/(c1*c1*c1)+1/(c2*c2*c2));
    return {1/A,-B/(A*A),2*B*B/(A*A*A*A)-D/(A*A*A)};
}
}
