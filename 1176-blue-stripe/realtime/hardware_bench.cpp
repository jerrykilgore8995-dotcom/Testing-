// Hardware comparison fixture, Hairball FET/RACK troubleshooting (Rev A).
// 1 kHz, measured terminal 0.775 Vrms, TP1 100 mVrms, TP17 200 mVrms
// Set electrical output mid starting point to 0.08; precise mechanical taper unspecified.
// Circuit not modified. Direct 88.2kHz solver instrumented at nodes.
#include "native_mna.hpp"
#include <iostream>
#include <iomanip>
#include <memory>
#include <array>
using namespace native1176;
constexpr double SR=88200,PI=3.14159265358979323846;
struct Result{std::array<double,N> rms{}, dc{}; double thd=0;};
Result measure(Solver&s,double src,double settle=.2){
  Result z;std::array<double,N> sq{};double hs[11]{},hc[11]{};int n=int(SR*.1), ns=int(SR*settle);
  for(int j=0;j<ns+n;j++){
    double phi=2*PI*1000*j/SR;
    s.process(src*sin(phi));
    if(j<ns)continue;
    for(int k=1;k<Nnode;++k){double x=s.nodeVoltage(k);z.dc[k]+=x;sq[k]+=x*x;}
    for(int h=1;h<=10;++h){double y=s.nodeVoltage(outNode);hs[h]+=y*sin(h*phi);hc[h]+=y*cos(h*phi);}
  }
  for(int k=1;k<Nnode;++k){z.dc[k]/=n;z.rms[k]=sqrt(std::max(0.,sq[k]/n-z.dc[k]*z.dc[k]));}
  double p=0;for(int h=2;h<=10;++h)p+=hs[h]*hs[h]+hc[h]*hc[h];
  z.thd=100*sqrt(p/(hs[1]*hs[1]+hc[1]*hc[1]));return z;
}
void row(const char*kind,int ratio,const char*point,double target,double x){
 std::cout<<kind<<','<<ratio<<','<<point<<','<<target<<','<<x<<','<<100*(x-target)/std::abs(target)<<'\n';
}
int main(int argc,char**argv){
 const int ratio=argc>1?atoi(argv[1]):20;
 const bool gr=argc>2?atoi(argv[2]):false;
 const bool biasCut=argc>3?atoi(argv[3]):false;
 auto p=std::make_unique<Solver>(SR);auto&s=*p;
 // Choose safe initial controls, then adjust only via normal track setters.
 double in=.85,out=.08,src=2.192;
 bool ok=s.initializeControls(in,out,1,0,ratio,gr);
 if(!ok){
   for(double trial:{.8872294648498884,.65,.5,.89,.9})if(s.initializeControls(trial,out,1,0,ratio,gr)){in=trial;ok=true;break;}
 }
 if(!ok){std::cerr<<"initialization failed\n";return 2;}
 std::cout<<std::setprecision(8)<<"test,ratio,point,target_v,model_v,signed_error_pct\n";
 // DC bias range/threshold: no signal, both extreme positions.
 if(!gr){
   s.setBias(0);auto b0=measure(s,0,.15);s.setBias(1);auto b1=measure(s,0,.15);std::cerr<<"bias0 "<<b0.dc[125]<<" bias1 "<<b1.dc[125]<<"\n";
   row("bias",ratio,"TP18_min",-1.78,std::min(b0.dc[125],b1.dc[125]));
   row("bias",ratio,"TP18_max",-1.0,std::max(b0.dc[125],b1.dc[125]));
 }
 auto z=Result{};
 for(int i=0;i<14;++i){
   s.setControls(in,out,1,0,ratio,gr);
   if(biasCut)s.setBias(1); // verified more-negative bias endpoint (-1.785 V)
   z=measure(s,src,.25);
   double e1=.775/std::max(.000001,z.rms[2]),e2=.1/std::max(.000001,z.rms[25]);
   std::cerr<<"cal "<<i<<" "<<in<<" "<<out<<" "<<src<<" "<<z.rms[2]<<" "<<z.rms[25]<<" "<<z.rms[61]<<" failures="<<s.fails()<<"\n";
   if(std::abs(e1-1)<.003&&std::abs(e2-1)<.003)break;
   src*=std::clamp(e1,.5,2.);
   in=std::clamp(in+std::log10(e2/e1)/4.,0.,1.);
 }
 row("fixture",ratio,"XLR_input",.775,z.rms[2]);row("fixture",ratio,"TP1",.1,z.rms[25]);
 if(!gr){
   row("preamp",ratio,"Q2_gate",.084,z.rms[47]);row("preamp",ratio,"Q3_base",.051,z.rms[48]);row("preamp",ratio,"TP15",3.60,z.rms[43]);
   for(int i=0;i<8;++i){
     if(std::abs(z.rms[61]/.2-1)<.003)break;
     out=std::clamp(out*.2/std::max(.000001,z.rms[61]),.001,.99);
     s.setControls(in,out,1,0,ratio,gr);if(biasCut)s.setBias(1);
     z=measure(s,src,.25);
   }
   row("fixture",ratio,"TP17",.2,z.rms[61]);
   row("lineamp",ratio,"Q4_gate",.2,z.rms[67]);row("lineamp",ratio,"Q5_base",.173,z.rms[75]);row("lineamp",ratio,"Q6_base",.173,z.rms[79]);row("lineamp",ratio,"T2_brown",3.07,z.rms[62]);row("lineamp",ratio,"XLR_output",3.05,z.rms[94]);
   std::cerr<<"THD K2-K10 at output "<<z.thd<<"%\n";
 } else {
   int ix=ratio==4?0:ratio==8?1:ratio==12?2:3;
   const double sc[]={.040,.100,.160,.380}, rect[]={.620,1.20,1.78,3.65}, threshold[]={-1.54,-2.37,-3.20,-5.85};
   row("sidechain",ratio,"TP22",sc[ix],z.rms[127]);
   if(ratio==20){row("sidechain",ratio,"Q7_base",.377,z.rms[131]);row("sidechain",ratio,"Q8_base",3.62,z.rms[132]);row("sidechain",ratio,"Q9_base",.430,z.rms[141]);row("sidechain",ratio,"Q10_base",3.68,z.rms[143]);}
   row("sidechain",ratio,"CR3_anode",rect[ix],z.rms[129]);
   auto dc=measure(s,0,.6);row("threshold",ratio,"TP21",threshold[ix],dc.dc[126]);
 }
 std::cerr<<"solver failures "<<s.fails()<<" fallbacks "<<s.fallbacks()<<" input "<<in<<" output "<<out<<" source peak "<<src<<"\n";
 return s.fails()?3:0;
}
