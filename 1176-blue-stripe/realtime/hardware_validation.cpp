#include "native_mna.hpp"
#include "oversampling.hpp"
#include <iostream>
#include <complex>
#include <array>
#include <cmath>
#include <cstdlib>
int main(int argc,char**argv){
 double out=atof(argv[1]), level=atof(argv[2]), f=atof(argv[3]), seconds=atof(argv[4]); int ratio=atoi(argv[5]), gr=atoi(argv[6]), os=atoi(argv[7]);
 constexpr double sr=44100, pi=3.141592653589793;
 native1176::Solver s(sr*os); native1176::Oversampler<native1176::Solver> dsp(s,os);
 if(!s.initializeControls(.5,out,1,0,ratio,gr,ratio==99))return 2;
 int n=int(sr*seconds), w=int(sr*.2); std::array<std::complex<double>,21> h{}; std::complex<double> x{};
 for(int i=0;i<n;i++){double p=2*pi*f*i/sr; double y=dsp.process(2*.775*sqrt(2.)*pow(10.,level/20)*sin(p));if(i>=n-w){for(int k=1;k<=20 && k*f<sr/2;k++)h[k]+=y*std::polar(1.,-k*p);x+=s.nodeVoltage(2)*std::polar(1.,-p);}}
 auto db=[&](auto v){return 20*log10(std::max(1e-15,2*abs(v)/w/sqrt(2.)/.775));};
 double thd=0;for(int k=2;k<=20;k++)thd+=norm(h[k]);std::cout<<db(x)<<","<<db(h[1])<<","<<100*sqrt(thd)/abs(h[1])<<","<<arg(h[1]/x)*180/pi<<","<<s.fails();for(int k=2;k<=20;k++)std::cout<<","<<db(h[k])-db(h[1]);std::cout<<"\n";
}
