#include "native_mna.hpp"
#include <iostream>
#include <iomanip>
#include <fstream>
#include <memory>
#include <chrono>
#include <string>
#include <numeric>
using namespace native1176;
constexpr double pi=3.141592653589793;
double dbu(double rms){return 20*log10(std::max(1e-15,rms)/.775);}
double amp(double d){return 2*.775*sqrt(2.)*pow(10.,d/20);}
double ratioDb(double a,double b){return 20*log10(std::max(a,1e-15)/std::max(b,1e-15));}
void r(int i,double v){params[i][0]=v;if(i+1<ND&&devices[i+1].kind==Kind::RV&&devices[i+1].n[0]==devices[i].n[0]&&devices[i+1].n[1]==devices[i].n[1])params[i+1][0]=v;}
void conf(int profile){
 initParams();
 if(profile==0)return;
 // R-10743 original: C22 is storage, C27 across R54. No C6a.
 params[64][0]=.22e-6;params[285][0]=.022e-6;r(266,470);r(272,270000);
 if(profile==2||profile==4||profile==6||profile==8||profile==10||profile==14){
   // tentative later Blue Stripe values: owner ladder transcription, community reading
   r(60,2.2e6);r(62,2.2e6);params[100][0]=0;params[286][0]=6.8e-12;
   r(81,9100);r(85,2200);r(98,100000);r(101,4700);
   r(189,68000);params[191][1]=47000;r(192,47000);params[193][1]=120;r(198,1500);r(200,2200);
   r(235,8200);r(266,12000);params[285][0]=.012e-6;
 }
 if(profile==3||profile==4){r(266,470);r(272,470000);params[285][0]=.012e-6;}
 if(profile==5){r(266,12000);r(272,270000);params[285][0]=.012e-6;}
 if(profile==6){r(266,1200);}
 if(profile==7){r(266,620);params[285][0]=0;r(272,270000);}
 if(profile==8||profile==10){
   // Direct Hairball v1.14 circuit drawing: independent later control amp, correct bias topology.
   params[286][0]=6.8e-12;r(211,470000);r(231,270000);r(235,47000);r(248,4700);
   params[251][0]=47e-6;params[253][0]=6.8e-6;params[255][0]=6.8e-6;
   params[261][0]=100e-6;r(266,1200);
   r(274,1e15);r(276,1e15);r(287,560);r(288,680);
 }
 if(profile==14){r(274,1e15);r(276,1e15);r(287,560);r(288,680);}
 if(profile==9||profile==10){params[289][0]=params[64][0];params[64][0]=0;}

}
int pro=0;void bias(double b){if(pro==8||pro==10||pro==14){r(275,2000*b);}else{r(274,2000*b);r(275,2000*(1-b));}}
struct Stat{
 std::array<double,Nnode> sum{},sq{};int n=0;
 void add(Solver& s){++n;for(int i=0;i<Nnode;i++){double v=s.nodeVoltage(i);sum[i]+=v;sq[i]+=v*v;}}
 double dc(int i){return sum[i]/n;}
 double ac(int i){return sqrt(std::max(0.,sq[i]/n-dc(i)*dc(i)));}
};
struct Run{Stat st;int fail=0;double source=0;};
Run steady(double fs,double f,double target,double input,double output,double a,double rel,int ratio,bool gr,bool all,double dur=.22){
 auto ptr=std::make_unique<Solver>(fs);auto &s=*ptr;
 if(!s.initializeControls(input,output,a,rel,ratio,gr,all)){Run rr;rr.fail=-1;return rr;}
 // first 20ms terminal-level measurement, then correct for the loaded port
 double voltage=amp(target);Stat st;
 for(int i=0;i<int(.08*fs);i++){s.process(voltage*sin(2*pi*f*i/fs));if(i>=int(.04*fs))st.add(s);}
 voltage*=pow(10.,(target-dbu(st.ac(2)))/20);
 Run rr;rr.source=voltage;
 for(int i=0;i<int(dur*fs);i++){s.process(voltage*sin(2*pi*f*i/fs));if(i>=int((dur-.04)*fs))rr.st.add(s);}
 rr.fail=s.fails();return rr;
}
double fs=88200;
double qb=0.1886754;
double cal(){
 // Q-bias at nominal 0 dBu at terminals, full-off gate then 1 dB drop.
 double out=.09526;bias(.999);
 auto ref=steady(fs,1000,0,.5,out,1,0,20,false,false,.12);
 double target=ref.st.ac(88)*pow(10.,-1./20);
 double lo=.001,hi=.999;
 for(int i=0;i<16;i++){
  qb=(lo+hi)/2;bias(qb);auto v=steady(fs,1000,0,.5,out,1,0,20,false,false,.12);
  if(v.st.ac(88)>target)hi=qb;else lo=qb;
 }
 bias(qb);
 auto v=steady(fs,1000,0,.5,out,1,0,20,false,false,.14);
 std::cerr<<"QBIAS,"<<qb<<','<<v.st.dc(107)<<','<<ratioDb(ref.st.ac(88),v.st.ac(88))<<','<<ref.fail<<','<<v.fail<<std::endl;
 return qb;
}
int nodes[]={2,7,8,24,33,37,40,44,45,46,52,53,100,101,102,103,104,105,106,107,108,109,110,111,113,115,116,120,123,125,126,129,137,138,139,140,141,32,88};
void print(Stat &st,int ratio,std::string tag){
 for(int i:nodes)std::cout<<"NODE,"<<tag<<','<<ratio<<','<<names[i]<<','<<st.dc(i)<<','<<st.ac(i)<<"\n";
}
void hair(bool isolated=false){
 // Hairball troubleshooting procedure: most-negative bias (from step 1);
 // 0 dBu terminal, 100mV at TP1/GRN with GR disabled, then enable compression.
 bias(.999);double lo=0,hi=1,in=0;double output=isolated?.025:.5;std::cout<<std::unitbuf;
 for(int k=0;k<12;k++){in=(lo+hi)/2;auto v=steady(fs,1000,0,in,.025,1,0,20,false,false,.07);if(v.st.ac(24)>.1)hi=in;else lo=in;}
 auto v=steady(fs,1000,0,in,.025,1,0,20,false,false,.20);
 std::cout<<"HAIR_REF,"<<in<<','<<v.st.ac(24)<<','<<v.st.ac(40)<<','<<v.st.ac(44)<<','<<v.st.ac(45)<<','<<v.fail<<"\n";print(v.st,20,"hair_gr_off");
 for(int ra:{4,8,12,20,0}){
 auto w=steady(fs,1000,0,in,output,1,0,ra?ra:4,true,!ra,.9);
 std::cout<<"HAIR,"<<ra<<','<<w.st.ac(108)<<','<<w.st.dc(109)<<','<<w.st.ac(139)<<','<<w.st.ac(2)<<','<<w.st.ac(33)<<','<<w.st.ac(40)<<','<<w.st.dc(32)<<','<<w.fail<<"\n";
 print(w.st,ra,"hair"); }
 bias(qb);
}
struct Trace{std::vector<double> t,y,cv,gate,i7,irel,idet,thr,inp;};
void fixture(int ratio,double target,double high,double low,double f,double attack,double rel,double tail,double dur,bool aes=false,double fixed=-1){
 int ra=ratio?ratio:4;bool all=!ratio;double out=.025,in=.5,lo=0,hi=1,best=0,err=1e9;
 // Bisection on measured electrical GR, same input and output knob per GR on/off.
 for(int k=0;k<12&&fixed<0;k++){
 in=(lo+hi)/2;
 auto u=steady(fs,f,high,in,out,attack,rel,ra,false,all,.10);
 auto v=steady(fs,f,high,in,out,attack,rel,ra,true,all,.30);
 double g=ratioDb(u.st.ac(88),v.st.ac(88));if(aes){auto vl=steady(fs,f,low,in,out,attack,rel,ra,true,all,.6);g=12-ratioDb(v.st.ac(88),vl.st.ac(88));}
 if(k==0||std::abs(g-target)<err){best=in;err=std::abs(g-target);}
 std::cerr<<"MATCH,"<<ratio<<','<<in<<','<<g<<','<<u.fail<<','<<v.fail<<std::endl;
 if(g>target)hi=in;else lo=in;
 }
 in=fixed>=0?fixed:best;
 auto u=steady(fs,f,high,in,out,attack,rel,ra,false,all,.14);
 // set makeup gain for +10 dBu GR-off factory reference, where possible.
 if(!aes){out=std::clamp(out*pow(10.,(10-dbu(u.st.ac(88)))/20),.001,.95);u=steady(fs,f,high,in,out,attack,rel,ra,false,all,.18);}
 double vh=u.source,vl=amp(low);auto l=steady(fs,f,low,in,out,attack,rel,ra,true,all,.20);vl=l.source;
 auto ptr=std::make_unique<Solver>(fs);auto &s=*ptr;bool ok=s.initializeControls(in,out,attack,rel,ra,true,all);
 if(!ok){std::cout<<"INIT_FAIL\n";return;} int startupFails=s.fails();
 const double lead=aes?4.:.35, end=lead+dur+tail;
 Trace tr;Stat sh,sl,s0;double sum=0,sum2=0,si=0;int count=0,next=1;double lastcv=s.cv();int period=int(std::round(fs/f)); // block aligned 1ms at factory, 8ms at 125Hz
 double bin=std::max(.001,1/f);
 for(int i=0;i<int(end*fs);i++){
 double t=i/fs,h=(t>=lead&&t<lead+dur)?vh:vl;
 double y=s.process(h*sin(2*pi*f*t));sum+=y;sum2+=y*y;count++;
 if(t>=lead+dur-.08&&t<lead+dur)sh.add(s);
 if(t>=end-.08)sl.add(s);
 if(t>=lead-.08&&t<lead)s0.add(s);
 if(i+1>=int(round(next*bin*fs))){
 double rv=s.nodeVoltage(32),rlw=s.nodeVoltage(141),q=s.nodeVoltage(107),atw=s.nodeVoltage(140),det=s.nodeVoltage(137);
 tr.t.push_back(next*bin-lead-dur-bin*.5);tr.y.push_back(sqrt(std::max(0.,sum2/count-pow(sum/count,2))));tr.cv.push_back(rv);tr.gate.push_back(s.nodeVoltage(37));tr.i7.push_back((rv-s.nodeVoltage(37))/params[62][0]);tr.irel.push_back((rv-rlw)/std::max(.001,5e6*rel));tr.idet.push_back((atw-rv)/std::max(.001,25000*(1-attack)));tr.thr.push_back(s.nodeVoltage(109));tr.inp.push_back(s.nodeVoltage(2));sum=sum2=0;count=0;++next;
 }
 }
 double g=ratioDb(u.st.ac(88),sh.ac(88));double base=s0.ac(88),fin=sl.ac(88);if(aes)g=12-ratioDb(sh.ac(88),base);int off=std::lower_bound(tr.t.begin(),tr.t.end(),0.)-tr.t.begin();
 double initial=tr.y.at(std::min(int(tr.y.size()-1),off+1));
 auto cross=[&](double thresh){for(int i=off;i+2<(int)tr.y.size();i++){if(tr.y[i]>=thresh&&tr.y[i+1]>=thresh&&tr.y[i+2]>=thresh)return tr.t[i]*1000;}return double(NAN);};
 if(!aes||true)std::cout<<"TIMING,"<<ratio<<','<<attack<<','<<rel<<','<<f<<','<<high<<','<<low<<','<<in<<','<<out<<','<<dbu(sh.ac(2))<<','<<dbu(sl.ac(2))<<','<<g<<','<<dbu(u.st.ac(88))<<','<<ratioDb(fin,initial)<<','<<cross(.6321205588*fin)<<','<<cross(initial+.6321205588*(fin-initial))<<','<<cross(initial+.95*(fin-initial))<<','<<(s.fails()-startupFails)<<','<<u.fail<<'\n';
 print(s0,ratio,"baseline");print(sh,ratio,"high");print(sl,ratio,"tail");
 for(int i=0;i<(int)tr.t.size();i++){
 if(tr.t[i]<-dur-.02||tr.t[i]>0.02&&i%10)continue;
 std::cout<<"TRACE,"<<tr.t[i]<<','<<tr.y[i]<<','<<tr.cv[i]<<','<<tr.gate[i]<<','<<tr.i7[i]<<','<<tr.irel[i]<<','<<tr.idet[i]<<','<<tr.thr[i]<<','<<tr.inp[i]<<'\n';
 }
}

void burst(double in,double a){
 double fs=176400,f=20000,output=.055;
 // Calibrated physical input level at 20kHz (same terminal -10dBu amplitude).
 auto ref=steady(fs,f,-10,in,output,a,0,20,false,false,.12);
 double source=ref.source;
 std::vector<double> on,off,cv,gate;
 int n=int(std::round(fs*.001));
 for(int gr:{0,1}){
  auto p=std::make_unique<Solver>(fs);auto &s=*p;
  if(!s.initializeControls(in,output,a,0,20,gr,false)){std::cout<<"BURST_INIT_FAIL\n";return;}
  int start=s.fails();
  for(int i=0;i<int(1.5*fs);i++)s.process(0);
  // 1ms 20kHz tone burst, raw transformer-loaded output.
  for(int i=0;i<n;i++){
   double y=s.process(source*sin(2*pi*f*i/fs));
   (gr?on:off).push_back(y);
   if(gr){cv.push_back(s.nodeVoltage(32));gate.push_back(s.nodeVoltage(37));}
  }
  std::cout<<"BURST_RUN,"<<a<<','<<gr<<','<<start<<','<<s.fails()-start<<','<<dbu(ref.st.ac(2))<<'\n';
 }
 // peak detector on rectified raw output (25us peak separation). Also show
 // gain normalized to identical no-GR burst, which separates filter transient.
 double pk=-1,mn=1e9;int ipk=-1,imn=-1;
 for(int i=1;i<n-1;i++)if(std::abs(on[i])>=std::abs(on[i-1])&&std::abs(on[i])>=std::abs(on[i+1])){
  double v=std::abs(on[i]);
  if(i<fs*.00025&&v>pk){pk=v;ipk=i;mn=v;imn=i;}
  else if(i>=ipk&&v<mn){mn=v;imn=i;}
 }
 std::cout<<"BURST,"<<a<<','<<ipk*1e6/fs<<','<<imn*1e6/fs<<','<<(imn-ipk)*1e6/fs<<','<<pk<<','<<mn<<'\n';
 for(int i=0;i<n;i++)std::cout<<"BURST_TRACE,"<<i*1e6/fs<<','<<on[i]<<','<<off[i]<<','<<cv[i]<<','<<gate[i]<<'\n';
}

int main(int argc,char**argv){
 int profile=atoi(argv[1]);pro=profile;conf(profile);std::cout<<std::setprecision(9);
 std::string cmd=argv[2];
 if(cmd=="cal"){cal();return 0;}
 qb=atof(argv[3]);bias(qb);
 if(cmd=="dc"){
 for(double b:{.001,qb,.999}){bias(b);for(int rr:{4,8,12,20,0}){
 auto p=std::make_unique<Solver>(fs);auto &s=*p;
 bool ok=s.initializeControls(.5,.5,1,0,rr?rr:4,true,!rr);
 std::cout<<"DC,"<<b<<','<<rr<<','<<ok;for(int n:{7,8,100,101,102,103,104,105,106,107,109,32,37,113,115,116,120,123,125,126,129})std::cout<<','<<s.nodeVoltage(n);std::cout<<'\n';
 }}return 0;}
 if(cmd=="hair"){hair(argc>4);return 0;}
 if(cmd=="factory"){double rel=atof(argv[4]);fixture(20,10,-10,-30,2000,1.,rel,rel==0?2.0:5.,rel==0?1.2:4.0,false,argc>5?atof(argv[5]):-1);return 0;}
 if(cmd=="burst"){burst(atof(argv[4]),atof(argv[5]));return 0;}
 if(cmd=="aes"){int ra=atoi(argv[4]);fixture(ra,5.8,12,0,atof(argv[5]),1./3,1,4,4,true,argc>6?atof(argv[6]):-1);return 0;}
}
