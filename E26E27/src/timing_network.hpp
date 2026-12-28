#pragma once
#include <array>
#include <cmath>
#include <stdexcept>
#include "dielectric.hpp"
#include "specimen_caps.hpp"
namespace e26e27 {
// 82E27 rev 8 values. The selector labels are not assumed to be RC time constants.
inline constexpr std::array<double,6> attack_ohms{820,2700,8200,27000,82000,270000};
inline constexpr std::array<double,4> release_ohms{180000,270000,560000,1200000};
inline constexpr double timing_shunt_ohms=3300000; // R13; buffer input loading additional
struct Branch {
    double r,c,v=0,ic=0;
    double a2=0,a3=0;
    DielectricMemory da{};bool physical=false,ta=false;
    double differential() const {return c*(ta?TantalumLaw::dq(v):1+2*a2*v+3*a3*v*v);}
    // Backward Euler at startup or a discontinuity, trapezoidal otherwise.
    double impedance(double dt,bool be) const {return 1.0/(1.0/r+(be?1:2)*differential()/dt+(physical?da.conductance():0.)+(ta?TantalumLaw::reverseG(v):0.));}
    double history(double dt,bool be) const {return impedance(dt,be)*((be?1:2)*differential()*v/dt+(be?0:ic)+(physical?da.history():0.)+(ta?TantalumLaw::reverseG(v)*v-TantalumLaw::reverseI(v):0.));}
    void commit(double i,double dt,bool be) {
        const double next=history(dt,be)+impedance(dt,be)*i;
        ic=i-next/r-(physical?da.commit(next):0.)-(ta?TantalumLaw::reverseI(next):0.); v=next;
    }
};
struct Port {double z,e;}; // voltage = e + z*current, current enters port
class ReleaseNetwork {
    std::array<Branch,2> b{};
    int n=1;
public:
    // Fixed settings 0..3: .1/.3/.6/1.2; 4: Auto.
    explicit ReleaseNetwork(unsigned setting) {
        if(setting>4) throw std::out_of_range("release setting");
        if(setting==4) {n=2;b[0]={91000,0.47e-6};b[1]={750000,6.8e-6};b[1].a2=1.2e-3;b[1].a3=1.75e-4;}
        else b[0]={release_ohms[setting],0.47e-6};
    }
    void configure(double dt,int setting){
        if(setting==4){b[0].c*=autoFilmScale;b[1].c*=autoTaScale;b[1].ta=true;}else b[0].c*=manualCapScale[setting];
        for(int k=0;k<n;++k){auto& a=b[k];a.physical=true;a.da.configure(a.c,k==0?2:1,dt);}
    }
    void initial(double v1,double v2=0) {b[0].v=v1;b[0].ic=-v1*(1/b[0].r+b[0].da.leak);b[0].da.initial(v1);if(n==2){b[1].v=v2;b[1].ic=-v2*(1/b[1].r+b[1].da.leak)-(b[1].ta?TantalumLaw::reverseI(v2):0.);b[1].da.initial(v2);}}
    Port companion(double dt,bool be=false) const {
        if(!(dt>0)) throw std::invalid_argument("dt");
        Port p{0,0}; for(int k=0;k<n;++k){p.z+=b[k].impedance(dt,be);p.e+=b[k].history(dt,be);}return p;
    }
    double commit(double current,double dt,bool be=false) {
        for(int k=0;k<n;++k) b[k].commit(current,dt,be);
        return voltage();
    }
    double voltage() const {return b[0].v+(n==2?b[1].v:0);}
    double capacitor_voltage(unsigned k) const {if(k>=unsigned(n))throw std::out_of_range("capacitor");return b[k].v;}
    // Isolated bench test only: an ideal source through the actual attack resistor,
    // and optionally the actual R13 shunt. In the complete circuit the diode bus,
    // LF351 input and the switch states instead participate in the MNA solve.
    double step(double source,double rsource,double rshunt,double dt,bool be=false) {
        if(!(rsource>0)||!(rshunt>0))throw std::invalid_argument("resistance");
        auto p=companion(dt,be);double g=1/rsource+1/rshunt;
        double i=(source/rsource-g*p.e)/(1+g*p.z);return commit(i,dt,be);
    }
};
}
