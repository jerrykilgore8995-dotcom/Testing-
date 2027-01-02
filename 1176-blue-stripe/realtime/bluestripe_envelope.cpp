// Approximate comparison with Audio University's published physical Blue Stripe
// trace: estimated 19dB step, 1.76 s high interval. Unknown original absolute
// dBu, frequency, ratio, knob positions; sweep explicitly, no fitted component.
// Same native Rev A physical netlist; direct 2x44.1kHz discrete circuit output.
#include "native_mna.hpp"
#include <array>
#include <memory>
#include <iostream>
#include <iomanip>
#include <vector>
using namespace native1176;
constexpr double sr=88200,pi=3.14159265358979323846;
struct Bin{double s=0,q=0;int n=0;void add(double x){s+=x;q+=x*x;++n;} double rms(){return sqrt(std::max(0.,q/n-s*s/n/n));}};
double db(double x){return 20*log10(std::max(x,1e-20)/.775);}
int main(int argc,char**argv){
 int ratio=atoi(argv[1]);double input=atof(argv[2]),frequency=argc>3?atof(argv[3]):1000, hi=argc>4?atof(argv[4]):8,att=argc>5?atof(argv[5]):1,rel=argc>6?atof(argv[6]):0;
 double source=2.192*pow(10.,hi/20),output=.025;
 auto p=std::make_unique<Solver>(sr);auto&s=*p;
 if(!s.initializeControls(input,output,att,rel,ratio,true)){std::cerr<<"initialization failed\n";return 2;}
 double low=pow(10.,-19./20),pre=.6,hold=1.76,tail=3.0;
 int n=int((pre+hold+tail)*sr),points=0,nb=0;Bin yin,yout;std::vector<double> t,v,x; 
 for(int i=0;i<n;++i){
   double sec=i/sr;double a=sec<pre||sec>=pre+hold?low:1;
   double y=s.process(source*a*sin(2*pi*frequency*sec));
   yin.add(s.inputVolts());yout.add(y);
   int b=int((i+1)*frequency/sr+1e-8);
   if(b>nb){t.push_back((nb+.5)/frequency);v.push_back(yout.rms());x.push_back(yin.rms());nb=b;yin={};yout={};}
 }
 auto avg=[&](const std::vector<double>& z,double a,double b){double sum=0;int m=0;for(unsigned i=0;i<t.size();++i)if(t[i]>=a&&t[i]<b){sum+=z[i];++m;}return sum/m;};
 double fall=pre+hold,baseline=avg(v,pre-.1,pre),final=avg(v,fall+tail-.2,fall+tail),initial=avg(v,fall+.002,fall+.008),highTerminal=db(avg(x,fall-.1,fall)),lowTerminal=db(avg(x,fall+tail-.2,fall+tail));
 double depth=20*log10(final/initial);
 double targets[]={.6321205588*final,initial+.6321205588*(final-initial),initial*pow(final/initial,.6321205588),initial+.95*(final-initial)};
 std::cout<<std::setprecision(8)<<ratio<<','<<input<<','<<frequency<<','<<hi<<','<<att<<','<<rel<<','<<highTerminal<<','<<lowTerminal<<','<<depth<<','<<20*log10(final/baseline);
 for(double target:targets){double crossing=-1;for(unsigned i=0;i+4<t.size();++i)if(t[i]>=fall+.002&&v[i]>=target&&v[i+1]>=target&&v[i+2]>=target&&v[i+3]>=target){crossing=(t[i]-fall)*1000;break;}std::cout<<','<<crossing;}
 std::cout<<','<<s.fails()<<','<<s.fallbacks()<<'\n';
 return s.fails()?3:0;
}
