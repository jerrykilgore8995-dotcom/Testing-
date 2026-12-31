#pragma once
#include "Mna.hpp"
#include "physical_components.hpp"
#include <stdexcept>
namespace dbx160 {
// SSL charge law embedded in nodal KCL, rather than processing audio through a separate saturator.
// Backward Euler reference; state only advances when Mna::step succeeds.
inline void charge(mkii::Mna& m,int a,int b,const e26e27::physical::Dielectric& d,double dt){
 auto prev=[&](int n){return n<0?0.:m.previous[n];};
 const double v=m.v(a)-m.v(b), old=prev(a)-prev(b), dc=d.dq(v);
 if(!(dc>0)) throw std::domain_error("non-positive incremental capacitance");
 m.branch(a,b,(d.q(v)-d.q(old))/dt+d.leak*v,dc/dt+d.leak);
}
// Noise density mapped into one held, independent sample per resistor per time step.
// Caller owns RNG and draws once outside Newton iterations. No output-added noise.
inline double resistorNoiseCurrent(double r,double temp,double dt,double normal){
 return e26e27::physical::johnsonCurrentDensity(r,temp)*std::sqrt(.5/dt)*normal;
}
inline void noisyResistor(mkii::Mna& m,int a,int b,double r,double noise){
 m.branch(a,b,(m.v(a)-m.v(b))/r+noise,1/r);
}
}
