#include "native_mna.hpp"
#include <iostream>
#include <iomanip>
#include <fstream>
#include <vector>
#include <complex>
#include <memory>
#include <limits>
#include <cstdlib>
using namespace std;
using native1176::Solver;
constexpr double pi=3.14159265358979323846, sr=88200;
double peak(double db){return .775*sqrt(2.)*pow(10.,db/20);}
double db(double a){return 20*log10(max(1e-14,a)/peak(0));}
struct R {double in,out,pre,gen,drift,cell;int fail,retry;};
struct IQ {
 double s=0,c=0;int n=0;
 void add(double y,double p){s+=y*sin(p);c+=y*cos(p);n++;}
 double amp() const{return n?2*hypot(s,c)/n:0;}
};
struct Config{int ratio;double f,rel,in=.5,out=.1,gen=2*peak(-10);};
unique_ptr<Solver> setup(const Config& c,double rate,double a,bool gr){
 auto s=make_unique<Solver>(rate);
 if(!s->initializeControls(c.in,c.out,a,c.rel,c.ratio,gr,false))throw runtime_error("DC initialization failed");
 return s;
}
R measure(const Config& c,bool gr,double gen,double sec){
 auto s=setup(c,sr,1,gr);
 int n=lround(sr*sec),w=lround(sr*.1);IQ xi,yo,p,prev,secnode,grnode;
 int start=s->fails();
 for(int k=0;k<n;k++){double ph=2*pi*c.f*k/sr;double y=s->process(gen*sin(ph));
 if(k>=n-w){xi.add(s->nodeVoltage(2),ph);yo.add(y,ph);p.add(s->nodeVoltage(42),ph);secnode.add(s->nodeVoltage(24),ph);grnode.add(s->nodeVoltage(33),ph);}
 else if(k>=n-2*w)prev.add(y,ph);}
 return {db(xi.amp()),db(yo.amp()),db(p.amp()),gen,db(yo.amp())-db(prev.amp()),db(grnode.amp())-db(secnode.amp()),s->fails()-start,s->fallbacks()};
}
R level(Config& c,bool gr,double target,double secs){
 R m=measure(c,gr,c.gen,secs);
 if(abs(m.in-target)>.025){c.gen*=pow(10.,(target-m.in)/20);m=measure(c,gr,c.gen,secs);}
 return m;
}
int cal_fail=0;
double grAt(Config& c,double sec){
 auto a=level(c,true,-10,sec);auto b=measure(c,false,c.gen,sec);
 cal_fail+=a.fail+b.fail;
 cerr<<"cal,input="<<c.in<<",out="<<c.out<<",terminal="<<a.in<<",GR="<<b.cell-a.cell<<",fail="<<a.fail+b.fail<<"\n";
 return b.cell-a.cell;
}
Config calibrate(int ratio,double f,double rel,double target){
 Config c{ratio,f,rel};double sec=(f==20||rel>.01)?3.:.5;
 double lo=0,hi=1;
 for(int j=0;j<12;j++){c.in=(lo+hi)/2;double g=grAt(c,sec);if(g<target)lo=c.in;else hi=c.in;}
 c.in=(lo+hi)/2;grAt(c,sec);
 // Keep the generator at measured terminal -10 dBu; detector tap precedes output pot.
 lo=0;hi=1;
 for(int j=0;j<10;j++){c.out=(lo+hi)/2;auto m=measure(c,true,c.gen,sec);cal_fail+=m.fail;if(m.out<10)lo=c.out;else hi=c.out;}
 c.out=(lo+hi)/2;
 return c;
}
void ratio_test(int r,double f){
 double target=r==4?3:1;Config c=calibrate(r,f,f==20?1:0,target);
 double sec=f==20?5.:1.;
 auto a=level(c,true,-10,sec);auto b=measure(c,true,c.gen*10,sec);auto off=measure(c,false,c.gen,sec);
 double gr=off.cell-a.cell,rise=b.out-a.out,expected=r==12?1.66:20./r;
 bool valid=abs(gr-target)<=.2&&abs(a.in+10)<=.1&&abs(b.in-10)<=.15&&abs(a.out-10)<=.2&&abs(a.drift)<.1&&abs(b.drift)<.1&&!a.fail&&!b.fail&&!off.fail&&!cal_fail;
 cout<<"RESULT,ratio,"<<r<<","<<f<<",input="<<c.in<<",output="<<c.out<<",release="<<c.rel<<",ref_input="<<a.in<<",high_input="<<b.in<<",ref_out="<<a.out<<",high_out="<<b.out<<",GR="<<gr<<",rise="<<rise<<",expected="<<expected<<",effective_ratio="<<20/rise<<",drift="<<a.drift<<"/"<<b.drift<<",failed="<<a.fail+b.fail+off.fail<<",cal_failed="<<cal_fail<<",status="<<(valid?(abs(rise-expected)<=.2*expected?"PASS":"FAIL"):"INVALID_SETUP_OR_SOLVER")<<endl;
}
double crossing(const vector<pair<double,double>>& a,double target){
 for(size_t i=1;i<a.size();i++)if(a[i-1].second<target&&a[i].second>=target){double d=a[i].second-a[i-1].second;return a[i-1].first+(a[i].first-a[i-1].first)*(target-a[i-1].second)/d;}
 return numeric_limits<double>::quiet_NaN();
}
void release_test(int r,double knob){
 Config c=calibrate(r,2000,knob,10);auto a=level(c,true,-10,4);auto off=measure(c,false,c.gen,1);
 auto s=setup(c,sr,1,true);
 int n=4*sr,fail0=s->fails();
 for(int k=0;k<n;k++)s->process(c.gen*sin(2*pi*2000*k/sr));
 vector<pair<double,double>> env;IQ y,x;int samples=0;double next=.0005;
 ofstream wave("report/release.csv");wave<<"time_ms,output_peak_V,input_peak_V\n";
 for(int k=0;k<8*sr;k++){double t=k/sr,ph=2*pi*2000*k/sr;double v=s->process(c.gen*.1*sin(ph));y.add(v,ph);x.add(s->nodeVoltage(2),ph);samples++;
 if((k+1)/sr>=next){double tm=1000*(next-.00025);env.push_back({tm,y.amp()});wave<<tm<<","<<y.amp()<<","<<x.amp()<<"\n";y=IQ();x=IQ();next+=.0005;}}
 double final=0;int count=0;for(auto v:env)if(v.first>=7500){final+=v.second;count++;}final/=count;
 double t=crossing(env,.63*final), tAlt=crossing(env,env.front().second+.63*(final-env.front().second));
 double gr=off.cell-a.cell;
 bool valid=abs(gr-10)<=.3&&abs(a.in+10)<=.1&&abs(a.out-10)<=.3&&!a.fail&&!off.fail&&!cal_fail&&s->fails()==fail0&&isfinite(t);
 string status="SWEEP";if(knob==0)status=t>=50?"PASS":"FAIL";if(knob==1)status=t<=1100?"PASS":"FAIL";
 cout<<"RESULT,release,"<<r<<",knob_CCW_fraction="<<knob<<",input_knob="<<c.in<<",output_knob="<<c.out<<",pre_GR="<<gr<<",output_GR="<<off.out-a.out<<",pre_output="<<a.out<<",63pct_final_ms="<<t<<",63pct_recovery_ms="<<tAlt<<",final_peak_V="<<final<<",failed="<<s->fails()-fail0+a.fail+off.fail<<",cal_failed="<<cal_fail<<",status="<<(valid?status:"INVALID_SETUP_OR_SOLVER")<<endl;
}
void attack_test(int r,double knob){
 Config c=calibrate(r,2000,0,10);auto a=level(c,true,-10,1);auto off=measure(c,false,c.gen,1);
 // 20 kHz tone amplitude matches the 2kHz setup at the actual input terminal.
 Config burst=c;burst.f=20000;auto ref=level(burst,true,-10,1);
 constexpr double fastsr=352800;auto s=setup(burst,fastsr,knob,true);
 int fail0=s->fails(),n=lround(.001*fastsr),gap=lround(1.5*fastsr);
 // Two 1ms bursts with 1.5s off interval. Scope second burst only.
 for(int k=0;k<n;k++)s->process(burst.gen*sin(2*pi*20000*k/fastsr));
 for(int k=0;k<gap;k++)s->process(0);
 vector<double> y(n);ofstream raw("report/attack.csv");
 raw<<"time_us,output_V,input_V,cv_V\n";
 for(int k=0;k<n;k++){double ph=2*pi*20000*k/fastsr;y[k]=s->process(burst.gen*sin(ph));raw<<k*1e6/fastsr<<","<<y[k]<<","<<s->nodeVoltage(2)<<","<<s->cv()<<"\n";}
 vector<pair<double,double>> crests;
 for(int k=1;k<n-1;k++){
 double l=abs(y[k-1]),m=abs(y[k]),h=abs(y[k+1]);
 if(m>=l&&m>h){double d=l-2*m+h,delta=d<0?.5*(l-h)/d:0;crests.push_back({(k+delta)*1e6/fastsr,m-.25*(l-h)*delta});}}
 double maxv=0,minv=1e99,tmax=0,tmin=0;
 for(auto p:crests)if(p.first<=200&&p.second>maxv){tmax=p.first;maxv=p.second;}
 for(auto p:crests)if(p.first>=tmax&&p.second<minv){tmin=p.first;minv=p.second;}
 double dt=tmin-tmax;
 // A later unrelated ripple trough is not the first arrival at reference.
 double refpeak=peak(ref.out), first_ref=numeric_limits<double>::quiet_NaN();
 for(auto p:crests)if(p.first>tmax&&abs(p.second-refpeak)<=.05*refpeak){first_ref=p.first-tmax;break;}
 
 bool valid=abs(off.cell-a.cell-10)<=.3&&abs(a.in+10)<=.1&&abs(a.out-10)<=.3&&!a.fail&&!off.fail&&!ref.fail&&!cal_fail&&s->fails()==fail0&&crests.size()>2;
 // 20kHz carrier crests are ~25 us apart; absence of resolved overshoot does NOT prove <20us.
 string status="SWEEP";if(knob==0)status=dt>800?"SLOW_CREST_INTERVAL_GT_800US":"SLOW_CREST_INTERVAL_LT_800US";if(knob==1)status="CARRIER_RESOLUTION_LIMITED";
 cout<<"RESULT,attack,"<<r<<",knob_CW_fraction="<<knob<<",input_knob="<<c.in<<",output_knob="<<c.out<<",pre_GR="<<off.cell-a.cell<<",output_GR="<<off.out-a.out<<",pre_output="<<a.out<<",burst_terminal="<<ref.in<<",20k_steady_peak_V="<<peak(ref.out)<<",peak_V="<<maxv<<",min_V="<<minv<<",peak_to_min_us="<<dt<<",first_within_5pct_reference_us="<<first_ref<<",scope_sample_us="<<1e6/fastsr<<",failed="<<s->fails()-fail0+a.fail+off.fail+ref.fail<<",cal_failed="<<cal_fail<<",status="<<(valid?status:"INVALID_SETUP_OR_SOLVER")<<endl;
}
int main(int argc,char**argv){
 if(argc!=4)return 2;cout<<setprecision(9);
 string mode=argv[1];int r=atoi(argv[2]);double f=atof(argv[3]);
 try{if(mode=="ratio")ratio_test(r,f);else if(mode=="attack")attack_test(r,f);else if(mode=="release")release_test(r,f);else if(mode=="smoke"){Config c{r,f,0};auto m=measure(c,true,c.gen,.25);cout<<m.in<<","<<m.out<<","<<m.fail<<endl;}else return 2;}
 catch(const exception& e){cerr<<"ERROR "<<e.what()<<endl;return 1;}
}
