#include "../src/engine.hpp"
#include <iostream>
#include <complex>
#include <iomanip>
using namespace e26e27;
int main(int argc,char**argv){
 double fs=176400.,dt=1/fs,pi=3.141592653589793;
 const char* names[]={"C3_C4_pair","C9","C18","C11_C12_pair"};
 const Cap nominal[]={{5e-6,1.6,0,4.4e-6},{2.2e-6,1.5,1.2e-4,1.75e-5},{6.8e-6,1.2,1.2e-3,1.75e-4},{5e-6,1.6,0,4.4e-6}};
 std::cout<<std::setprecision(12);
 if(argc>1){
  // Emit physical values for independent SPICE AC fixture.
  std::cout<<"part,C_F,ESR_ohm,loss_R_ohm,loss_tau_s,leak_S,DA1_C,DA1_tau,DA2_C,DA2_tau,DA3_C,DA3_tau\n";
  for(int k=0;k<4;k++){Cap a=nominal[k];a.configure(k==2?1:0,dt);std::cout<<names[k]<<","<<a.c<<","<<a.esr<<","<<a.lossR<<","<<a.lossTau<<","<<a.da.leak;for(auto& b:a.da.cells)std::cout<<","<<b.c<<","<<b.tau;std::cout<<"\n";}
  return 0;
 }
 std::cout<<"part,frequency_Hz,C_series_uF,ESR_ohm,tan_delta,analytic_real_Z,analytic_imag_Z,runtime_real_Z,runtime_imag_Z\n";
 for(int k=0;k<4;k++)for(double f:{20.,120.,1000.,10000.,20000.}){
  Cap a=nominal[k];a.configure(k==2?1:0,dt);a.a2=a.a3=0;
  auto z=a.impedance(f);
  // Coherent tone current measure; compare actual terminal voltage with
  // independent impedance using a 15k load plus small driver boundary.
  double r=15000.; std::complex<double> ih=0,vh=0;
  // Initialize stored charge in discrete-time periodic steady state:
  // trapezoidal integration evaluates the impedance at bilinear-warped
  // angular frequency. Avoid 200s soakage drift polluting the very
  // small ESR component of a 1s coherent window.
  double w0=2*pi*f,ww=2/dt*std::tan(w0*dt/2);
  std::complex<double> j(0,ww),I=std::complex<double>(0,-1)/(r+a.impedance(ww/(2*pi)));
  auto V=I/(j*a.c+a.da.admittance(ww));
  auto phase=std::polar(1.,-w0*dt);
  a.v=std::real(V*phase);a.ic=std::real(j*a.c*V*phase);
  a.lossV=std::real(I*a.lossR/(1.+j*a.lossTau)*phase);
  a.lossI=std::real(I*phase);
  for(auto& b:a.da.cells){auto v=V/(1.+j*b.tau);b.v=std::real(v*phase);b.i=std::real(j*b.c*v*phase);}
  for(int i=0;i<int(2*fs);++i){
   double v=sin(2*pi*f*i/fs),cur=a.current(v,r,dt);
   if(i>=fs){auto w=std::polar(1.,-2*pi*f*i/fs);ih+=cur*w;vh+=(v-r*cur)*w;}
  }
  auto zr=vh/ih;
  std::cout<<names[k]<<","<<f<<","<<1e6/(-2*pi*f*z.imag())<<","<<z.real()<<","<<-z.real()/z.imag()<<","<<z.real()<<","<<z.imag()<<","<<zr.real()<<","<<zr.imag()<<"\n";
 }
}
