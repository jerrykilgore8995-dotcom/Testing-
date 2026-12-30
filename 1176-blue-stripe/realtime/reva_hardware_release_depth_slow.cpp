#include "native_mna.hpp"
#include <iostream>
#include <cmath>
#include <vector>
#include <memory>
#include <algorithm>
using native1176::Solver;
constexpr double fs=176400.,pi=3.14159265358979323846;
double amp(double dbu){return 2*.775*std::sqrt(2.)*std::pow(10.,dbu/20);}
double db(double x){return 20*std::log10(std::max(x,1e-15));}
struct Result {double initial=0,final=0,depth=0,highout=0,inhi=0,inlo=0;int fails=0;std::vector<double> env;};
Result run(double f,double high,double low,double input,double output,int ratio,double at,double rel,double hd,bool full) {
 auto p=std::make_unique<Solver>(fs);auto& s=*p;Result r;
 if(!s.initializeControls(input,output,at,rel,ratio?ratio:4,true,ratio==0)){r.fails=1;return r;}
 const double lead=rel>.5?.6:.25,tail=full?(rel>.5?8.0:3.0):.012;int cycle=int(fs/f+.5);
 int start=int(lead*fs),stop=int((lead+hd)*fs),end=stop+int(tail*fs);
 double c=0,z=0,highc=0,highz=0,ic=0,iz=0,lc=0,lz=0,lowpeak=0,finalc=0,finalz=0;
 int n=0,nh=0,nlo=0,nf=0;std::vector<double> lowenv;
 for(int i=0;i<end;++i){
  double ph=2*pi*f*i/fs;double cs=std::cos(ph),sn=std::sin(ph);bool hi=i>=start&&i<stop;
  double y=s.process(amp(hi?high:low)*sn);
  if(i>=start-int(.02*fs)&&i<start){lc+=y*cs;lz+=y*sn;r.inlo+=0;++nlo;lowpeak+=s.nodeVoltage(2)*sn;}
  if(i>=stop-int(std::min(.02,hd*.4)*fs)&&i<stop){highc+=y*cs;highz+=y*sn;ic+=s.nodeVoltage(2)*cs;iz+=s.nodeVoltage(2)*sn;++nh;}
  if(i>=stop){c+=y*cs;z+=y*sn;++n;if(n==cycle){lowenv.push_back(2*std::hypot(c,z)/cycle);c=z=0;n=0;}}
  if(full&&i>=end-int(.15*fs)){finalc+=y*cs;finalz+=y*sn;++nf;}
 }
 r.fails=s.fails();r.highout=2*std::hypot(highc,highz)/nh;r.inhi=2*std::hypot(ic,iz)/nh;r.inlo=2*std::abs(lowpeak)/nlo;
 // The first 1-2 carrier cycles can contain transformer switching transients.
 // Estimate the first recovered low-level carrier amplitude from cycles 2-5.
 auto first=std::vector<double>(lowenv.begin()+1,lowenv.begin()+5);std::sort(first.begin(),first.end());r.initial=(first[1]+first[2])*.5;
 r.final=full?2*std::hypot(finalc,finalz)/nf:2*std::hypot(lc,lz)/nlo;r.depth=db(r.final/r.initial);
 if(full)r.env=std::move(lowenv);
 return r;
}
int main(int argc,char**argv){if(argc!=9)return 1;
 double f=atof(argv[1]),high=atof(argv[2]),low=atof(argv[3]),target=atof(argv[4]),at=(atof(argv[6])-1)/6.,rel=(7-atof(argv[7]))/6.,hd=atof(argv[8]);int ratio=atoi(argv[5]);double output=.025;
 double lo=.01,hi=.999,in=.5,err=1e9,best=.5,bestdepth=0;
 // Search the actual observed low-level audio recovery depth, not VU or FET proxy.
 for(int k=0;k<10;++k){in=(lo+hi)/2;auto r=run(f,high,low,in,output,ratio,at,rel,hd,false);if(r.fails||!std::isfinite(r.depth)){hi=in;continue;}if(std::abs(r.depth-target)<err){err=std::abs(r.depth-target);best=in;bestdepth=r.depth;}if(r.depth<target)lo=in;else hi=in;}
 auto r=run(f,high,low,best,output,ratio,at,rel,hd,true);
 auto cross=[&](double th){for(size_t i=1;i+6<r.env.size();++i){bool ok=true;for(size_t j=i;j<i+6;++j)if(r.env[j]<th){ok=false;break;}if(ok)return (i+.5)*int(fs/f+.5)*1000/fs;}return NAN*1.;};
 std::cout<<"freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,t63final_ms,solverfailures\n";
 std::cout<<f<<','<<high<<','<<low<<','<<target<<','<<ratio<<','<<argv[6]<<','<<argv[7]<<','<<hd<<','<<best<<','<<output<<','<<db(r.inhi/(.775*std::sqrt(2.)))<<','<<db(r.inlo/(.775*std::sqrt(2.)))<<','<<r.depth<<','<<r.initial<<','<<r.final<<','<<cross(r.initial+.63212056*(r.final-r.initial))<<','<<cross(r.initial*std::pow(r.final/r.initial,.63212056))<<','<<cross(r.initial+.95*(r.final-r.initial))<<','<<cross(.63212056*r.final)<<','<<r.fails<<'\n';
 for(size_t i=0;i<r.env.size();++i)if(i<20||i%5==0)std::cerr<<(i+.5)*int(fs/f+.5)*1000/fs<<','<<r.env[i]<<'\n';
}
