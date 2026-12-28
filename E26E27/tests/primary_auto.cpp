#define E26_TEST_COMPONENTS
#include "../src/engine.hpp"
#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <iomanip>
#include <cstdlib>
using namespace e26e27;
constexpr double fs=44100.,pi=3.14159265358979323846;
constexpr int cycles=1000;
struct Read{double gr=0,c1=0,c2=0;};
Read run(double level,double seconds,const char* filename=nullptr){
 Engine<2,3> e;e.reset(fs);Parameters p;p.threshold=-26.;p.ratio=1;p.release=4;p.attack=4;p.noise=false;e.prime(p);
 int pre=std::lround(fs*seconds),post=filename?std::lround(fs*25):0;
 double a=amp(level),b=a*.0001;
 double f=2*pi*1000/fs;
 Read sum;int n=0;
 std::ofstream file;if(filename){file.open(filename);file<<"t_ms,gr_db,c1_v,c2_v\n";file<<std::setprecision(10);}
 for(int i=-pre;i<post;++i){
    double x=(i<0?a:b)*std::sin(f*i);
    float l=float(x),r=l;e.process(l,r,p);
    if(i<0 && i>=-441){sum.gr+=e.reduction();sum.c1+=e.componentVoltages()[8];sum.c2+=e.componentVoltages()[9];n++;}
    if(filename && ((i>=-441 && i<0 && (i%11==0)) || (i>=0 && (i<4410?i%11==0:i%44==0))))file<<i*1000/fs<<","<<e.reduction()<<","<<e.componentVoltages()[8]<<","<<e.componentVoltages()[9]<<"\n";
 }
 sum.gr/=n;sum.c1/=n;sum.c2/=n;return sum;
}
int main(int argc,char**argv){
 double sec=std::atof(argv[1]),target=std::atof(argv[2]);
 // For very long holds the short-hold calibration provides a start.
 double lo=-45.,hi=0.;double x1=-26.+target/0.75,x0=x1-2.;
 double y0=run(x0,sec).gr,y1=run(x1,sec).gr;
 for(int i=0;i<8 && std::abs(y1-target)>.006;++i){
   double x2=x1+(target-y1)*(x1-x0)/(y1-y0);
   if(!std::isfinite(x2))x2=(lo+hi)/2;
   if(y1<target)lo=std::max(lo,x1);else hi=std::min(hi,x1);
   if(x2<=lo || x2>=hi)x2=(lo+hi)/2;
   x0=x1;y0=y1;x1=x2;y1=run(x1,sec).gr;
 }
 std::string filename=std::string(argv[3])+".csv";
 auto r=run(x1,sec,filename.c_str());
 std::cout<<std::setprecision(10)<<sec<<","<<target<<","<<x1<<","<<r.gr<<","<<r.c1<<","<<r.c2<<std::endl;
}
