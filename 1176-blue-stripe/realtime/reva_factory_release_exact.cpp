#include "native_mna.hpp"
#include <iostream>
#include <cmath>
#include <vector>
#include <memory>
#include <algorithm>
using native1176::Solver;
constexpr double fs=176400.,pi=3.141592653589793;
double amp(double d){return 2*.775*sqrt(2.)*pow(10.,d/20);}
double db(double a){return 20*log10(std::max(1e-18,a));}
double dbu(double a){return db(a/(.775*sqrt(2.)));}
struct R{double in=0,out=0;int fail=0;};
R run(double src,double in,double out,bool gr,double duration=.15){
 auto p=std::make_unique<Solver>(fs); auto&s=*p;if(!s.initializeControls(in,out,1,0,20,gr,false))return{0,0,1};
 double ic=0,iz=0,oc=0,oz=0;int n=0;
 for(int i=0;i<int(duration*fs);++i){double ph=2*pi*2000*i/fs,cs=cos(ph),sn=sin(ph),y=s.process(amp(src)*sn);if(i>=int((duration-.025)*fs)){double x=s.nodeVoltage(2);ic+=x*cs;iz+=x*sn;oc+=y*cs;oz+=y*sn;++n;}}
 return{2*hypot(ic,iz)/n,2*hypot(oc,oz)/n,s.fails()};
}
double tuneSrc(double target,double in,double out,bool gr){
 double src=target;
 for(int i=0;i<3;++i){auto r=run(src,in,out,gr,.06);if(r.fail)return NAN;src+=target-dbu(r.in);}
 return src;
}
int main(int argc,char**argv){
 double rel=argc>1?atof(argv[1]):0;double out=.055,lo=.001,hi=.999,in=.5,src=-10;
 for(int k=0;k<11;++k){in=(lo+hi)/2;src=tuneSrc(-10,in,out,true);auto a=run(src,in,out,false),b=run(src,in,out,true);if(a.fail||b.fail||!std::isfinite(src))return 2;double g=db(a.out/b.out);if(g<10)lo=in;else hi=in;}
 // calibrated +10 dBu uncompressed output.
 lo=.001;hi=.2;for(int k=0;k<12;++k){out=(lo+hi)/2;auto a=run(src,in,out,false);if(a.fail)return 3;if(dbu(a.out)<10)lo=out;else hi=out;}
 double low=tuneSrc(-30,in,out,true);auto ref=run(src,in,out,false);
 auto p=std::make_unique<Solver>(fs);auto&s=*p;if(!s.initializeControls(in,out,1,rel,20,true,false))return 4;
 const double lead=.6,burst=2,tail=8;int start=int(lead*fs),stop=int((lead+burst)*fs),end=stop+int(tail*fs),cyc=int(fs/2000+.5);
 double hc=0,hz=0,ic=0,iz=0,fc=0,fz=0,li=0,lz=0,c=0,z=0;int nh=0,nf=0,n=0;std::vector<double>a;
 for(int i=0;i<end;++i){double ph=2*pi*2000*i/fs,sn=sin(ph),cs=cos(ph);double y=s.process(amp(i>=start&&i<stop?src:low)*sn);
 if(i>=stop-int(.05*fs)&&i<stop){hc+=y*cs;hz+=y*sn;ic+=s.nodeVoltage(2)*cs;iz+=s.nodeVoltage(2)*sn;++nh;}
 if(i>=end-int(.3*fs)){fc+=y*cs;fz+=y*sn;li+=s.nodeVoltage(2)*cs;lz+=s.nodeVoltage(2)*sn;++nf;}
 if(i>=stop){c+=y*cs;z+=y*sn;++n;if(n==cyc){a.push_back(2*hypot(c,z)/n);c=z=0;n=0;}}}
 double initial=(a[2]+a[3]+a[4]+a[5])/4,final=2*hypot(fc,fz)/nf,peak=2*hypot(hc,hz)/nh;
 auto cross=[&](double th){for(size_t i=1;i+10<a.size();i++){bool ok=true;for(size_t j=i;j<i+10;j++)if(a[j]<th){ok=false;break;}if(ok)return(i+.5)*cyc*1000/fs;}return NAN*1.;};
 std::cout<<"release,terminal_high_dbu,terminal_low_dbu,source_high_dbu,source_low_dbu,actualGR,offreference_dbu,initial_amp,final_amp,63final_ms,63excursion_ms,63db_ms,failures\n";
 std::cout<<rel<<','<<dbu(2*hypot(ic,iz)/nh)<<','<<dbu(2*hypot(li,lz)/nf)<<','<<src<<','<<low<<','<<db(ref.out/peak)<<','<<dbu(ref.out)<<','<<initial<<','<<final<<','<<cross(.63212056*final)<<','<<cross(initial+.63212056*(final-initial))<<','<<cross(initial*pow(final/initial,.63212056))<<','<<s.fails()<<'\n';
}
