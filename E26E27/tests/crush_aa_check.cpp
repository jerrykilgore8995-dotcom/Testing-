// Native targeted coherent-tone alias gate for the isolated physical Crush
// circuit; actual component states, 4x core + local 16x FET/8x detector.
#include "../src/engine.hpp"
#include <complex>
#include <iostream>
#include <cstdlib>
#include <cmath>
using namespace e26e27;
constexpr double pi=3.14159265358979323846;
double spur(int mode,double f,double dbu,double alias){
    constexpr int fs=176400,N=fs*4/10,settle=fs*3/10;CrushStage s;s.setup(1./fs,0.);
    const double a=.775*std::sqrt(2.)*std::pow(10.,dbu/20.);
    std::complex<double> z{};double sum=0.;
    for(int i=0;i<settle+N;++i){
        double l=a*std::sin(2*pi*f*i/fs),r=l;s.tick(l,r,mode,1.,17.88,-17.88,false,i==0);
        if(!std::isfinite(l)||!std::isfinite(r))std::exit(1);
        if(i>=settle){
            double ph=2*pi*(i-settle)/N;
            double w=.35875-.48829*std::cos(ph)+.14128*std::cos(2*ph)-.01168*std::cos(3*ph);
            z+=l*w*std::polar(1.,-2*pi*alias*i/fs);sum+=w;
        }
    }
    if(s.ch[0].fet.failures+s.ch[1].fet.failures)std::exit(1);
    return db(2*std::abs(z)/sum/8.7067);
}
int main(){
    std::cout<<"mode,frequency,dbu,alias_hz,spur_dbfs,limit_dbfs\n";
    struct Point {double f,d,a,limit;};
    for(int m:{1,2,3})for(Point p: {Point{16000,4,16800,-99},Point{17500,4,18900,-105},Point{19000,18,5400,-100},Point{19500,18,3600,-101}}){
        double z=spur(m,p.f,p.d,p.a);std::cout<<m<<','<<p.f<<','<<p.d<<','<<p.a<<','<<z<<','<<p.limit<<'\n';
        if(z>p.limit){std::cerr<<"Crush alias gate failed\n";return 1;}
    }
}
