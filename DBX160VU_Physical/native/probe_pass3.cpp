#include "Circuit_pass3.hpp"
#include <chrono>
#include <cmath>
#include <iostream>
int main(int argc,char**argv){
    mkii::native::Solver s;
    double rate=176400.;
    auto t0=std::chrono::steady_clock::now();
    if(!s.prepare(rate)){std::cerr<<"Native prepare failed\n";return 2;}
    auto t1=std::chrono::steady_clock::now();
    std::cout<<"Prepared, operation count "<<s.operations()<<" initial output V "<<s.rawOutput()<<"\n"<<std::flush;
    int n=argc>1?std::atoi(argv[1]):1764;
    double energy=0;
    for(int i=0;i<n;++i){double u=.01*std::sin(2*3.141592653589793*1000*i/rate);
        double y=s.step(u,1.228,4,0);if(!std::isfinite(y))return 3;energy+=y*y;
    }
    auto t2=std::chrono::steady_clock::now();
    std::cout<<"Samples "<<n<<" failures "<<s.failures()<<" dynamic pivots "<<s.fallbackCount()<<" subdivisions "<<s.refinedSamples()<<" RMS "<<std::sqrt(energy/n)<<" prepare_s "<<std::chrono::duration<double>(t1-t0).count()<<" runtime_s "<<std::chrono::duration<double>(t2-t1).count()<<"\n";
    return s.failures()?1:0;
}
