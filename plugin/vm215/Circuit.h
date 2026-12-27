#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
namespace vm {
constexpr double pi=3.14159265358979323846;
inline double db(double x){return 20*std::log10(std::max(1e-20,std::abs(x)));}
inline double volts(double x){return .775*1.4142135623730951*std::pow(10.,x/20.);}
struct Settings {double threshold=-10,ratio=4,makeup=0;bool fastAttack=true,autoRelease=false,linked=true,bypass=false;};
struct Filter { double z=0,a=0; void setup(double sr,double rc){a=1/(1+1/(sr*rc));z=0;} double hp(double in){z=a*z+(1-a)*in;return in-z;} };
class Cell {
public:
    void prepare(double rate);
    double tick(double v,double tail);
    double test(double v,double tail){return tick(v,tail);}
    double nominalTail=0.00128, bplus=44.45, reference=-13.2, zero=0, gain=1;
    double cm() const {return x[7];}
    std::uint64_t failures=0;
private:
    static constexpr int N=8;
    // Plate A/B, PNP emitter A/B, cathode A/B, tail, recovery common mode.
    std::array<double,N> x{},prev{};
    double fs=44100, prevDiff=0,last=0;
    bool solve(double src,double tail,bool dc=false);
    void stamp(const std::array<double,N>& v,double src,double tail,bool dc,double (&f)[N],double (&jac)[N][N],double& out,double& feed);
};
struct Timing {
    double c20=0,c22=0,c21=0,t=0,out=0;
    void reset(){*this={};}
    double tick(double detector,double ratio,bool fast,bool aut,double sr);
};
struct Channel {Cell cell; Timing timing; Filter c26,c27,c29,c30,c31,c33,c46,c94;double feedback=0;double scale=1;double meter=0,in2=0,out2=0; void prepare(double sr);};
class Stereo {
public:
    std::array<Channel,2> ch; Timing link;
    void prepare(double sr);
    void tick(double& l,double& r,const Settings&,int channels=2);
    double meter(int i)const{return ch[i].meter;}
    std::uint64_t failures()const{return ch[0].cell.failures+ch[1].cell.failures;}
private: double fs=44100; double wet=1, makeup=1, ratio=4, threshold=-10;
};
}
