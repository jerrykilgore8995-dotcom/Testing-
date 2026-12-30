#include "native_mna.hpp"
#include "oversampling.hpp"
#include <iostream>
#include <chrono>
#include <ctime>
#include <fstream>
#include <vector>
int main(int argc,char** argv){
 int os=argc>1?atoi(argv[1]):2;double dbu=argc>2?atof(argv[2]):-18;double f=argc>3?atof(argv[3]):1000;int blocks=argc>4?atoi(argv[4]):32;
 native1176::Solver solver(44100.*os);native1176::Oversampler<native1176::Solver> dsp(solver,os);
 std::vector<double> trace;trace.reserve(blocks*512);double a=2*.775*std::sqrt(2.)*std::pow(10.,dbu/20);
 auto start=std::chrono::steady_clock::now();auto cpu=std::clock();double worst=0;
 for(int block=0;block<blocks;++block){auto bs=std::chrono::steady_clock::now();
 for(int j=0;j<512;++j){int i=512*block+j;trace.push_back(dsp.process(a*std::sin(2*3.141592653589793*f*i/44100.)));}
 worst=std::max(worst,std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-bs).count());}
 double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/blocks,cpuMs=1000.*(std::clock()-cpu)/CLOCKS_PER_SEC/blocks;
 std::ofstream file("oversample_trace.csv");file.precision(14);file<<"time_s,out_V\n";for(std::size_t i=0;i<trace.size();++i)file<<i/44100.<<","<<trace[i]<<"\n";
 std::cout<<"OS "<<os<<" dBu "<<dbu<<" Hz "<<f<<" average_wall_ms "<<ms<<" average_cpu_ms "<<cpuMs<<" worst_wall_ms "<<worst<<" failures "<<solver.fails()<<" fallbacks "<<solver.fallbacks()<<" iterations "<<solver.iters()<<" latency_samples "<<dsp.latency(os)<<"\n";
}
