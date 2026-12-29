#include "crush_runtime_candidate.hpp"
#include <chrono>
#include <complex>
#include <iostream>
#include <iomanip>
using namespace crush_r2;
constexpr double pi=3.14159265358979323846;
int main(int argc,char**argv){
    CellTable t;t.load(argc>1?argv[1]:"crush_dc.bin");
    constexpr double fs=44100.*4.;
    std::cout<<"mode,hz,dbu,out_gain_db,thd_pct,even_pct,odd_pct,K2_db,K3_db,K5_db\n"<<std::setprecision(10);
    for(int m:{1,2,3})for(double f:{50.,100.,200.,1000.,5000.})for(double dbu:{4.,12.,18.}){
        double amp=.775*std::sqrt(2.)*std::pow(10.,dbu/20);
        Stage s(t);s.reset(fs,m,1.);
        int n=int(fs*.4),start=int(fs*.3);std::array<std::complex<double>,21>a{};
        for(int i=0;i<n;++i){double ph=2*pi*f*i/fs,l=amp*std::sin(ph),r=l;s.tick(l,r,m,1.);
            if(l!=r||!std::isfinite(l))return 1;
            if(i>=start){auto z=std::polar(1.,-ph);auto v=z;
                for(int k=1;k<=20 && k*f<=20000.;++k){a[k]+=l*v;v*=z;}
            }
        }
        double fundamental=std::abs(a[1]),even=0.,odd=0.;
        for(int k=2;k<=20&&k*f<=20000.;++k)(k%2?odd:even)+=std::norm(a[k]/fundamental);
        auto db=[&](int k){return 20*std::log10(std::max(1.e-20,std::abs(a[k])/fundamental));};
        std::cout<<m<<','<<f<<','<<dbu<<','<<20*std::log10(2*fundamental/(n-start)/amp)<<','<<100*std::sqrt(even+odd)<<','<<100*std::sqrt(even)<<','<<100*std::sqrt(odd)<<','<<db(2)<<','<<db(3)<<','<<db(5)<<'\n';
    }
    Stage s(t);s.reset(fs,2,0.);
    double e=0.;
    for(int i=0;i<8192;++i){double x=.8*std::sin(i*.036),y=.9*std::cos(i*.037),a=x,b=y;s.tick(a,b,0,1.);if(a!=x||b!=y)return 2;}
    auto start=std::chrono::steady_clock::now();constexpr int blocks=600;
    for(int b=0;b<blocks;++b)for(int i=0;i<512*4;++i){double x=5.*std::sin((i+512*4*b)*.036),y=4.*std::cos((i+512*4*b)*.048);s.tick(x,y,1+b%3,.75);if(!std::isfinite(x)||!std::isfinite(y))return 3;e+=x+y;}
    std::cerr<<"PASS off exact, identical stereo and finite voiced switching. Added stage "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/blocks<<" ms/512 @44.1k, checksum "<<e<<"\n";
}
