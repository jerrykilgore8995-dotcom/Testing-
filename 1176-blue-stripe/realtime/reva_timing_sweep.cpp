// Native physical circuit timing. 44.1 kHz x 4, 1 kHz source.
// Direct band-limited sinusoidal excitation at the circuit rate; excludes
// resampler delay. Timing is gain-cell small-signal proxy, not VST3 output envelope.
#include "native_mna.hpp"
#include <iostream>
#include <fstream>
#include <iomanip>
#include <complex>
#include <vector>
#include <string>
#include <limits>
#include <memory>
using native1176::Solver;
constexpr double rate=176400.,pi=3.14159265358979323846,lowDbu=-45,maxDbu=22.;
constexpr double qnan=std::numeric_limits<double>::quiet_NaN();
int findNode(const std::string& id){for(int i=0;i<native1176::N;++i)if(id==native1176::names[i])return i;throw std::runtime_error(id);}
const int sec=findNode("SEC"),grn=findNode("GRN");
double amp(double dbu){return 2*.775*std::sqrt(2.)*std::pow(10.,dbu/20);}
double proxy(Solver& s){auto q=reva::channel(.001,s.cv(),0,reva::onsemi_region);return 20*std::log10(1+27000*std::max(0.,q.d_drain));}
struct Stats{
 double sum=0,sq=0;int n=0;std::complex<double> a{},b{};
 void add(Solver& s,double phase,double v){sum+=v;sq+=v*v;++n;std::complex<double> z(std::cos(phase),-std::sin(phase));a+=s.nodeVoltage(sec)*z;b+=s.nodeVoltage(grn)*z;}
 double mean()const{return sum/n;}
 double stdev()const{return std::sqrt(std::max(0.,sq/n-mean()*mean()));}
 double actual()const{return 20*std::log10(std::abs(a)/std::max(1e-30,std::abs(b)));}
};
struct Trial{double base=qnan,high=qnan,baseActual=qnan,highActual=qnan,highSd=qnan,att=qnan,rel=qnan,releaseEnd=qnan,releaseCycle=qnan;int fails=0,retries=0;bool valid=false;};
Trial trial(int ratio,bool all,int ap,int rp,double dbu,bool full){
 Trial r;auto solver=std::make_unique<Solver>(rate);auto& s=*solver;
 double attack=(ap-1)/6.,release=(7-rp)/6.;
 if(!s.initializeControls(native1176::initialInput,native1176::initialOutput,attack,release,ratio,true,all))return r;
 // Begin in periodic low-level state; give long release settings additional conditioning.
 int n0=int(.10*rate),n1=int((full?.50:.22)*rate),n2=full?int(1.50*rate):0,window=int(.04*rate);
 std::vector<double> hi,lo;if(full){hi.reserve(n1);lo.reserve(n2);}
 Stats before,after;
 for(int i=0;i<n0+n1+n2;++i){
   double phase=2*pi*1000*i/rate;
   bool high=i>=n0&&i<n0+n1;
   s.process(amp(high?dbu:lowDbu)*std::sin(phase));
   double g=proxy(s);
   if(i>=n0-window&&i<n0)before.add(s,phase,g);
   if(i>=n0+n1-window&&i<n0+n1)after.add(s,phase,g);
   if(full&&high)hi.push_back(g);
   else if(full&&i>=n0+n1)lo.push_back(g);
 }
 r.fails=s.fails();r.retries=s.fallbacks();r.base=before.mean();r.high=after.mean();r.baseActual=before.actual();r.highActual=after.actual();r.highSd=after.stdev();r.valid=std::isfinite(r.highActual)&&!r.fails;
 if(full&&r.valid&&r.high-r.base>.05){
   double a=r.base+.6321205588*(r.high-r.base),b=r.high-.6321205588*(r.high-r.base);
   for(size_t i=0;i<hi.size();++i)if(hi[i]>=a){r.att=i*1e6/rate;break;}
   for(size_t i=0;i<lo.size();++i)if(lo[i]<=b){r.rel=i*1000/rate;break;}
   // Centered one-carrier-cycle mean adds a separate release estimate;
   // no sub-cycle resolution claim for this estimate. First raw crossing
   // can be zero simply because the detector is in its ripple trough.
   const int cycle=int(rate/1000+.5);
   double sum=0;
   for(int i=0;i<cycle;++i)sum+=lo[i];
   for(size_t i=cycle;i<lo.size();++i){
     if(sum/cycle<=b){r.releaseCycle=(i-cycle*.5)*1000/rate;break;}
     sum+=lo[i]-lo[i-cycle];
   }
   double last=0;for(size_t i=lo.size()-window;i<lo.size();++i)last+=lo[i]/window;r.releaseEnd=last;
 }
 return r;
}
int main(int argc,char**argv){
 if(argc<4){std::cerr<<"Usage: reva_timing_sweep ratio(4,8,12,20,0=All) attack(1..7) output.csv [release(1..7) optional]\n";return 2;}
 int code=std::stoi(argv[1]),ratio=code?code:4,ap=std::stoi(argv[2]);bool all=code==0;
 int first=argc>4?std::stoi(argv[4]):1,last=argc>4?first:7;
 std::ofstream out(argv[3]);out<<std::setprecision(9);
 out<<"ratio,attack_position,release_position,target_gr_db,drive_dbu,base_gr_measured_db,high_gr_measured_db,increment_measured_db,base_proxy_db,high_proxy_db,proxy_ripple_sd_db,attack63_us,release63_ms,release63_cycle_ms,release_end_proxy_db,solver_failures,solver_retries,status\n";
 for(int rp=first;rp<=last;++rp){
   auto mx=trial(ratio,all,ap,rp,maxDbu,true);
   double maxgr=mx.highActual-mx.baseActual;
   for(double target:{1.,3.,5.,10.,15.,20.,-1.}){
     Trial r;double drive=maxDbu;std::string status="ok";
     if(!mx.valid){r=mx;status="solver_failure";}
     else if(target<0){r=mx;status="max_drive";}
     else if(maxgr<target-.15){r=mx;status="target_unreachable_at_max_drive";}
     else{
       double l=lowDbu,h=maxDbu;Trial q;
       // Establish a 1 kHz measured incremental gain-cell loss at each drive.
       for(int k=0;k<10;++k){drive=(l+h)/2;q=trial(ratio,all,ap,rp,drive,false);
         if(!q.valid){status="search_solver_failure";break;}
         double d=q.highActual-q.baseActual;
         if(std::abs(d-target)<.075)break;
         if(d<target)l=drive;else h=drive;
       }
       r=trial(ratio,all,ap,rp,drive,true);
       if(!r.valid)status="solver_failure";
       else if(std::abs(r.highActual-r.baseActual-target)>.20)status="target_not_converged";
     }
     if(r.valid&&(status=="ok"||status=="max_drive")&&(!std::isfinite(r.att)||!std::isfinite(r.rel)))status+=";timing_not_reached";
     if(r.valid&&r.rel==0)status+=";raw_release_ripple_limited";
     out<<(all?"All":std::to_string(ratio))<<','<<ap<<','<<rp<<','<<(target<0?"max":std::to_string(target))<<','<<drive<<','<<r.baseActual<<','<<r.highActual<<','<<r.highActual-r.baseActual<<','<<r.base<<','<<r.high<<','<<r.highSd<<','<<r.att<<','<<r.rel<<','<<r.releaseCycle<<','<<r.releaseEnd<<','<<r.fails<<','<<r.retries<<','<<status<<'\n';out.flush();
     std::cout<<code<<' '<<ap<<' '<<rp<<' '<<target<<' '<<status<<" GR "<<r.highActual-r.baseActual<<" attack "<<r.att<<" us release "<<r.rel<<" ms\n"<<std::flush;
   }
 }
}
