#pragma once
#include <array>
#include <cmath>
#include <complex>
#include <algorithm>
namespace e26e27 {
// Passive Dow-style parallel relaxation cells. Parameters are representative
// dielectric-family profiles, NOT measurements of the actual vintage parts.
struct DielectricMemory {
    struct Cell {double c=0,tau=1,g=0,z=0,v=0,i=0;};
    std::array<Cell,3> cells{};
    double leak=0;
    void configure(double c,int type,double dt){
        // Al electrolytic: fast, intermediate and long soakage.
        // MnO2 Ta: smaller relaxation; PET: much smaller.
        const double f[3][3]={{.010,.020,.100},{.003,.007,.022},{.00035,.00065,.0025}};
        const double tau[3][3]={{.001,.30,200.},{.001,.10,100.},{.001,.10,100.}};
        double rLeak=type==0?100e6:type==1?150e6:10e9;
        leak=1/rLeak;
        for(int k=0;k<3;k++){auto& b=cells[k];b.c=c*f[type][k];b.tau=tau[type][k];b.z=dt/(2*b.c);b.g=1/(b.tau/b.c+b.z);b.v=b.i=0;}
    }
    void setDt(double dt){for(auto& b:cells)if(b.c>0){b.z=dt/(2*b.c);b.g=1/(b.tau/b.c+b.z);}}
    void initial(double v){for(auto& b:cells){b.v=v;b.i=0;}}
    double conductance() const {return leak+cells[0].g+cells[1].g+cells[2].g;}
    double history()const{
        double h=0;for(const auto& b:cells)h+=b.g*(b.v+b.z*b.i);return h;
    }
    double commit(double v){
        double total=leak*v;
        for(auto& b:cells){double h=b.v+b.z*b.i, i=b.g*(v-h);b.v=h+b.z*i;b.i=i;total+=i;}
        return total;
    }
    std::complex<double> admittance(double w)const{
        const std::complex<double> j(0,w);
        std::complex<double> y=leak;
        for(const auto& b:cells)y+=j*b.c/(1.+j*b.tau);
        return y;
    }
};
}
