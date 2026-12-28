#include "../src/engine.hpp"
#include <cmath>
#include <complex>
#include <iomanip>
#include <iostream>
using namespace e26e27;
constexpr double pi=3.14159265358979323846,fs=44100.;
template<int M> void measure(double hz,double dbu){
    Engine<M> e;e.reset(fs);Parameters p;p.noise=false;p.threshold=-11;p.release=0;p.attack=3;
    const double input=amp(dbu-18.);
    std::array<std::complex<double>,21> h{};
    std::complex<double> ref{};double gr=0;
    // 0.6 seconds settle + 0.4 seconds coherent analysis.
    int bins=std::min(20,int(22049./hz));
    std::array<std::complex<double>,21> osc{},rot{};
    for(int k=1;k<=bins;k++)rot[k]=std::polar(1.,-2*pi*hz*k/fs);
    for(int i=0;i<44100;i++){
        double x=input*sin(2*pi*hz*i/fs);float l=float(x),r=l;e.process(l,r,p);
        if(i==26460)for(int k=1;k<=bins;k++)osc[k]=std::polar(1.,-2*pi*hz*k*i/fs);
        if(i>=26460){for(int k=1;k<=bins;k++){h[k]+=double(l)*osc[k];if(k==1)ref+=x*osc[k];osc[k]*=rot[k];}gr+=e.reduction();}
    }
    double thd=0;for(int k=2;k<=bins;k++)thd+=std::norm(h[k]/h[1]);
    double gain=db(std::abs(h[1]/ref)),phase=std::arg(h[1]/ref*std::polar(1.,2*pi*hz*e.latencySamples()/fs))*180/pi;
    std::cout<<M<<","<<hz<<","<<dbu<<","<<gain<<","<<phase<<","<<100*sqrt(thd)<<","<<gr/17640.;
    for(int k=2;k<=20;k++){std::cout<<",";if(k<=bins)std::cout<<db(std::abs(h[k]/h[1]));}
    std::cout<<"\n";
}
template<int M>void sweep(){for(double hz:{100.,1000.,5000.,10000.})for(double dbu:{-18.,-12.,-8.,-4.,0.,4.,8.,12.,18.})measure<M>(hz,dbu);}
int main(){std::cout<<"engine,Hz,input_dBu,gain_dB,phase_deg_delay_removed,THD_observable_pct,mean_GR_dB";for(int k=2;k<=20;k++)std::cout<<",K"<<k<<"_normalized_dBFS";std::cout<<"\n";sweep<0>();sweep<1>();sweep<2>();}
