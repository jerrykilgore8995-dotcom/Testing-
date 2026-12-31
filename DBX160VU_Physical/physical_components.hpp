#pragma once
#include <cmath>
#include <algorithm>
#include <array>
namespace e26e27::physical {
// Charge-domain capacitor companion. Fit polynomial to harmonic voltage
// sweep at actual bias, frequency and load; no arbitrary default THD.
// q=C*(v + a2*v² + a3*v³), valid only over calibrated voltage range.
// Positive differential C must be enforced in fitting.
// Series RC branches represent dielectric absorption; terminal ESR
// and leakage are distinct. No synthetic waveshaping at the output.
struct Dielectric{
    double c=1e-6,esr=0.,leak=0.,a2=0.,a3=0.,v=0.,oldIc=0.;
    struct DA {double r=1.,c=0.,v=0.,ic=0.;};
    std::array<DA,3> da{};
    double q(double z)const{return c*z*(1+z*(a2+z*a3));}
    double dq(double z)const{return c*(1+2*a2*z+3*a3*z*z);}
    // Solve series driver/load path with actual voltage across dielectric.
    // Returns current through source; positive sign from source to load.
    // Trapezoidal companion for storage; implicit Newton bounded iterations.
    double step(double source,double rSource,double rLoad,double dt){
        const double r=std::max(1e-9,rSource+rLoad+esr),k=2/dt;
        const double q0=q(v);
        auto residual=[&](double x){
            double f=(x-source)/r + leak*x+k*(q(x)-q0)-oldIc;
            double jac=1/r+leak+k*dq(x);
            for(auto& d:da)if(d.c>0){
                const double z=1/(k*d.c);
                const double h=d.v+z*d.ic;
                f+=(x-h)/(d.r+z);jac+=1/(d.r+z);
            }
            return std::array<double,2>{f,jac};
        };
        double x=v;
        for(int j=0;j<12;++j){auto f=residual(x);if(!(f[1]>0))break;double delta=f[0]/f[1];x-=delta;if(std::abs(delta)<1e-12)break;}
        oldIc=k*(q(x)-q0)-oldIc;
        for(auto& d:da)if(d.c>0){double z=1/(k*d.c);double i=(x-d.v-z*d.ic)/(d.r+z);d.v+=z*(i+d.ic);d.ic=i;}
        v=x;return (source-v)/r;
    }
};
// 82E26 local board rail: original 10-ohm series feed and
// 10 uF + two 10 nF decouplers. 82E27 local 10-ohm/10-uF as drawn.
// R is effective feed/rail impedance, upstream regulation external.
// Given upstream ripple/noise and real instantaneous rail current,
// compute separate rail sag and conducted hum; no audio mix-in.
struct Rail{
    double r=10.,c=10.02e-6,v=0.;
    void reset(double nominal,double idle){v=nominal-r*idle;}
    double step(double upstream,double load,double dt){
        const double target=upstream-r*load;
        v=target+(v-target)*std::exp(-dt/(r*c));return v;
    }
};
inline double johnsonVoltageDensity(double r,double temp=298.15){return std::sqrt(4*1.380649e-23*temp*r);}
inline double johnsonCurrentDensity(double r,double temp=298.15){return std::sqrt(4*1.380649e-23*temp/r);}
inline double shotCurrentDensity(double i){return std::sqrt(2*1.602176634e-19*std::abs(i));}
inline double psrr(double ripple,double rejectionDb){return ripple*std::pow(10.,-rejectionDb/20.);}
}

