#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include "timing_network.hpp"
namespace e26e27 {
// The exact vendor TL081 macro + all R34..R45 and D2..D7 (incl inactive
// branch loading) were solved independently with ngspice. Retain their
// signed input and terminal operating point, rather than abs() + knee.
struct DetectorDC {float driver,inputI,t6,d4I;};
inline constexpr DetectorDC detectorDC[4][2121]={
{
#include "sidechain_dc_0.inc"
},{
#include "sidechain_dc_1.inc"
},{
#include "sidechain_dc_2.inc"
},{
#include "sidechain_dc_3.inc"
}};
struct DetectorResult {double driver,inputI,t6,d4I;};
inline DetectorResult detectorCurve(double x,int r){
 x=std::clamp(x,-16.5,16.5);
 double u=x< -2.5?(x+16.5)*40.:x<=2.5?560.+(x+2.5)*200.:1560.+(x-2.5)*40.;
 int k=std::clamp(int(u),0,2119);double f=u-k;
 const auto &a=detectorDC[r][k],&b=detectorDC[r][k+1];
 auto mix=[&](double A,double B){return A+(B-A)*f;};
 return {mix(a.driver,b.driver),mix(a.inputI,b.inputI),mix(a.t6,b.t6),mix(a.d4I,b.d4I)};
}
// Exact first-order-hold update of a continuous cascade of two real poles
// with an optional numerator zero (derived from vendor transient/AC tests).
// Not a pair of ad hoc time smoothers. All coefficients are setup-rate only.
struct TwoPole {
 double e1=0,e2=0,c12=0,b1=0,b2=0,r1=1,r2=1,zRatio=0;
 double xPrev=0,y1=0,y2=0;
 void setup(double dt,double t1,double t2,double z=0.){
  e1=std::exp(-dt/t1);e2=std::exp(-dt/t2);
  if(std::abs(t1-t2)<1e-3*std::max(t1,t2)){
   double t=.5*(t1+t2),e=std::exp(-dt/t);e1=e2=e;c12=dt/t*e;
   r2=1-2*t*(1-e)/dt+e;
  }else{
   c12=t1/(t1-t2)*(e1-e2);
   r2=1-(t1*t1*(1-e1)-t2*t2*(1-e2))/((t1-t2)*dt);
  }
  b1=1-e1;b2=1-e2-c12;r1=1-t1*b1/dt;zRatio=z/t2;
 }
 void initial(double x){xPrev=y1=y2=x;}
 double tick(double x){
  double delta=x-xPrev,y2n=e2*y2+c12*y1+b2*xPrev+r2*delta;
  y1=e1*y1+b1*xPrev+r1*delta;y2=y2n;xPrev=x;
  return y2+zRatio*(y1-y2);
 }
};
// Explicit D6 1N4148 junction model (the original reference diode parameters),
// using its series resistance and both linked channel currents. Solve timing
// port and attack resistor together for current, including 3.3M and
// LF351 input bias. For exponential diode pairs the log-sum transformation
// avoids poorly conditioned 2x Newton matrices. Rs is distributed according
// to the current split; the residual effect is < 0.1% in normal GR.
inline constexpr double detectorIs=2.52e-9,detectorNvt=.045315349976884536,detectorRs=.568;
inline double lambertWLog(double x){
 if(x< -9.){double z=std::exp(x);return z*(1-z*(1-1.5*z));}
 double w=x>2.?x-std::log(x):x>=0.?(.5+.5*x):std::exp(x);
 // Solve w+ln(w)=x; positive branch, with bounded Newton correction.
 for(int k=0;k<3;++k){
   double z=(w+std::log(w)-x)*w/(1+w);
   w=std::max(w*.1,w-z);
 }
 return w;
}
struct BusResult{double current,link,diodeSum;};
inline BusResult detectorBus(double u1,double u2,Port p,double attack,double bufferBias=0.){
 // eliminate shunt and input bias first: timing potential as function of
 // summed diode charge current. Positive variables denote negative analog voltage.
 double den=1+p.z/timing_shunt_ohms;
 double e=(p.e+p.z*bufferBias)/den,z=p.z/den+attack;
 double diff=std::abs(u1-u2),q=std::exp(-diff/detectorNvt);
 double w=1/(1+q),s=std::max(u1,u2)+detectorNvt*std::log1p(q);
 double R=z+detectorRs*(w*w+(1-w)*(1-w));
 double x=std::log(R*detectorIs/detectorNvt)+(s-e+2*R*detectorIs)/detectorNvt;
 double total=detectorNvt/R*lambertWLog(x)-2*detectorIs;
 // TL081 current limit 25mA per actual macro. Normal detector bus is uA.
 total=std::clamp(total,-2*detectorIs,.05);
 double v=e+(p.z/den)*total;
 return {total+bufferBias-v/timing_shunt_ohms,v+attack*total,total};
}
// T7 10:1 explicit implicit feedback loop. The vendor macro's measured
// open-loop 3.44 MHz GBW and 229188 DC gain are used with the original
// R36/R37/R38/R42, the inactive selector branch/BIAS7 load and D5.
// D5 junction/diffusion charge is essential at HF, because D5 switches
// between conducting high-feedback and reverse-biased low-feedback states.
inline constexpr float ratio10Bias7[1801]={
#include "ratio10_bias7.inc"
};
struct Ratio10Feedback {
 static constexpr double omega=2*3.14159265358979323846*3.44e6,A=229188.5,off=1.09766e-5;
 static constexpr double tTransit=4e-9,cj0=4e-12;
 double y=.372086085,deriv=0,n=9.345e-6,charge=0,ic=0,xPrev=0,n6State=0;
 static double qj(double v){
   if(v<.5)return 2*cj0*(1-std::sqrt(1-v));
   double d=v-.5;return 2*cj0*(1-std::sqrt(.5))+cj0/std::sqrt(.5)*(d+.5*d*d);
 }
 static double cj(double v){return v<.5?cj0/std::sqrt(1-v):cj0/std::sqrt(.5)*(1+v-.5);}
 static double id(double v){return detectorIs*std::expm1(std::clamp(v/detectorNvt,-100.,20.));}
 void initial(double x){
   y=-detectorCurve(x,2).driver;n=off-y/A;deriv=ic=0.;
   charge=qj(y-n)+tTransit*id(y-n);xPrev=x;n6State=0;
 }
 static void bias(double y,double& b0,double& bs){
   double p=std::clamp((y+17)*100.,0.,1799.999999);int k=int(p);
   bs=(ratio10Bias7[k+1]-ratio10Bias7[k])*100.;
   b0=ratio10Bias7[k]-bs*(-17+k*.01);
 }
 double tick(double x,double h,double p18,double n18){
   // Dominant integrator with exact passive companion. Backward Euler
   // for the stiff forward-conducting D5 state, trapezoid elsewhere.
   bool be=y>.15;
   double fac=(be?1.:2.)/h,hist=be?0:ic;
   double k=fac/omega+1/A,c=off+(fac*y+(be?0:deriv))/omega;
   double G=1./20000+1./10000+1./1200000+1./1000000;
   double I=x/20000.-12./1200000.;
   // T6 precision rectifier complementarity: D2 on => HALF=-x+2*n6;
   // D2 off => HALF=(n6+2*n7)/3. n6 from TL081's dominant
   // integrator and derivative of its forward voltage, bounded at crossing.
   // The finite R36/R35 coupling causes unequal half-cycle bandwidth.
   double dx=(x-xPrev)/h;xPrev=x;
   double n6=x<0?dx/omega:-detectorNvt*dx/(omega*std::max(.01,x));
   n6=std::clamp(n6,-.03,.03);n6State=n6;
   if(x<0)I+=(-x+2*n6)/10000.;
   else {G-=2./30000.;I+=n6/30000.;}
   double u=y;
   for(int j=0;j<2;++j){
      double b0,bs;bias(u,b0,bs);
      double v=(1+k)*u-c,cap,q0;
      if(v<.5){double rt=std::sqrt(1-v);cap=cj0/rt;q0=2*cj0*(1-rt)-cap*v;}
      else {cap=cj(v);q0=qj(v)-cap*v;}
      double Is=(1+fac*tTransit)*detectorIs;
      double aa=G*k+bs/1e6+fac*cap*(1+k);
      double cc=G*c-I-b0/1e6+Is-fac*(q0-cap*c-charge)+hist;
      double E=cc/aa,vt=detectorNvt/(1+k),vE=(1+k)*E-c;
      // Reverse-biased junction: W(z) series, using z directly instead
      // of exp(log(z)). Exact enough for z<~1e-4. Preserve leakage.
      double z0=Is/(aa*vt),correction;
      if(vE<-.20){double z=z0*std::exp(vE/detectorNvt);correction=vt*z*(1-z*(1-1.5*z));}
      else {double L=std::log(z0)+vE/detectorNvt;correction=vt*lambertWLog(L);}
      double next=std::clamp(E-correction,n18+1.53,p18-1.53);
      double delta=std::abs(next-u);u=next;
      if(delta<.10)break;
   }
   n=c-k*u;deriv=-omega*(n+u/A-off);
   if((u<=n18+1.53&&deriv<0)||(u>=p18-1.53&&deriv>0))deriv=0;
   double q=qj(u-n)+tTransit*id(u-n);ic=fac*(q-charge)-hist;charge=q;
   y=u;
   // Negative physical output is positive charging-drive magnitude.
   return -y;
 }
};
struct DetectorStage {
 std::array<TwoPole,4> dynamics{};
 double driver=0,rect=0,inputOffset=0,t6=0,d4=0,previousDriver=0;
 int last=-1;
 double x1=0,x2=0,x3=0,x4=0,x5=0,x6=0,midDriver=0;
 Ratio10Feedback ratio10;
 void setup(double dt){
   const double a[4][3]={{1.21906,1.21891,.00008179},{.535242,2.212007,.000001},{2.00599096,9.53236187,7.89953466},{.763914,.764406,.00028868}};
   for(int i=0;i<4;++i){dynamics[i].setup(dt*.5,a[i][0]*1e-6,a[i][1]*1e-6,a[i][2]*1e-6);dynamics[i].initial(detectorCurve(0,i).driver);}
   last=-1;driver=rect=inputOffset=t6=d4=previousDriver=x1=x2=x3=x4=x5=x6=midDriver=0;
 }
 double tick(double voltage,int ratio,double p18,double n18,double dt){
   auto d=detectorCurve(voltage,ratio);
   if(last!=ratio){dynamics[ratio].initial(d.driver);previousDriver=d.driver;last=ratio;ratio10.initial(voltage);x1=x2=x3=x4=x5=x6=voltage;}
   // Causal cubic reconstruction at the midpoint of the last signed
   // input interval, then solve both half steps. This avoids rectifying
   // and linearly interpolating an already nonlinear waveform.
   double midpoint=(5*voltage+15*x1-5*x2+x3)/16.;
   // 10:1 feeds a nonlinear switched feedback loop. Seven-point causal
   // reconstruction keeps midpoint error at 20 kHz / 176.4 kHz below
   // 0.14% for a sine instead of the previous cubic's 0.96%.
   if(ratio==2)midpoint=(231*voltage+1386*x1-1155*x2+924*x3-495*x4+154*x5-21*x6)/1024.;
   x6=x5;x5=x4;x4=x3;x3=x2;x2=x1;x1=voltage;
   // 10:1 reference has a strongly nonlinear closed-loop bandwidth:
   // identify a pole before its diode-feedback transfer, not merely
   // after rectification, from multi-amplitude SPICE transients.
   double y;
   if(ratio==2){
     midDriver=ratio10.tick(midpoint,dt*.5,p18,n18);
     y=ratio10.tick(voltage,dt*.5,p18,n18);
   }else{
     midDriver=dynamics[ratio].tick(detectorCurve(midpoint,ratio).driver);
     y=dynamics[ratio].tick(d.driver);
   }
   // TL081 macro output clamps: reference idle rails 17.88 V. Small
   // overload not used for compression fit; physical slew ceiling.
   y=std::clamp(y,-p18+1.53,-n18-1.53);
   midDriver=std::clamp(midDriver,-p18+1.53,-n18-1.53);
   driver=std::clamp(y,previousDriver-13e6*dt,previousDriver+13e6*dt);
   previousDriver=driver;rect=voltage;t6=d.t6;d4=d.d4I;
   // Actual rectifier input terminal current. The two 20k input
   // resistors are near parallel; retain the small Vn-dependent offset
   // identified by the vendor's solution (causal companion).
   inputOffset=voltage-10000*d.inputI;
   // Actual dynamic T6/T7 inverting terminal voltages are the two 20k
   // receiving resistors' equivalent offset. Saturation falls back to
   // the independently solved DC load line, where integrator n is invalid.
   if(ratio==2 && ratio10.y>n18+1.54 && ratio10.y<p18-1.54)
     inputOffset=.5*(ratio10.n+ratio10.n6State);
   return driver;
 }
};
// Control node macro-derived pole pairs include actual 100-ohm/95nF or
// 105nF into all four nominal 1709-ohm control paths. Measured AC gain
// and opamp settling retain LF351's faster response vs LM324. The exact
// static resistor summer and meter/bias loading remain in the circuit.
struct ControlStages{
 TwoPole bufDynamics,mainDynamics,sideDynamics;
 double buf=0,mainNode=0,sideNode=0,prevMain=0,prevSide=0;
 double dt=0.;
 static constexpr double portScale=800./1709.,load=427.25;
 // Isolated macro offsets and saved whole-circuit VCA interface offsets
 // differ because the nominal resistor load lacks VCA input junction bias.
 // Keep accepted full reference DC operating-point intercept at actual pin.
 static constexpr double bufferOffset=.0050431,mainOff=.0065469,sideOff=.0113861;
 static constexpr double mainScale=.810290,sideScale=.810317;
 static constexpr double mainPinOffset=-.000678-portScale*mainScale*(mainOff-bufferOffset);
 static constexpr double sidePinOffset=.001153-portScale*sideScale*(sideOff-bufferOffset);
 void setup(double sampleTime){
   dt=sampleTime;
   bufDynamics.setup(dt,.622949e-6,.0408334e-6,.624121e-6);
   mainDynamics.setup(dt,7.08309681e-6,1.77032912e-6,0);
   sideDynamics.setup(dt,8.48064333e-6,.162324282e-6,0);
   bufDynamics.initial(bufferOffset);buf=bufferOffset;
   mainNode=prevMain=mainScale*(mainOff-bufferOffset);
   sideNode=prevSide=sideScale*(sideOff-bufferOffset);
   mainDynamics.initial(mainNode);sideDynamics.initial(sideNode);
 }
 static double thresholdWiper(double thr){
  double rtop=3900+10000*(.5+thr/30),rbottom=3900+10000*(.5-thr/30);
  return (12/rtop-12/rbottom)/(1/rtop+1/rbottom+1./360000.);
 }
 double inputBias(double cv)const{return (41.9-1.03*std::clamp(cv,0.,4.))*1e-12;}
 void tick(double cv,double thr,double mkPot,double mkR,double p18,double n18){
  buf=bufDynamics.tick(-cv+bufferOffset);
  double b=mainScale*(-buf-100000.*mkPot/(620000.+mkR)+mainOff);
  double s=sideScale*(-buf-100000./360000.*thresholdWiper(thr)+sideOff);
  // Preserve measured asymmetric macro limits and output current guard
  // on the loaded control terminals; bounds are before VCA-port scaling.
  b=std::clamp(b,(n18+1.0)*mainScale,(p18-1.63)*mainScale);
  s=std::clamp(s,(n18+2.13)*sideScale,(p18-2.13)*sideScale);
  prevMain=mainNode;prevSide=sideNode;
  mainNode=std::clamp(mainDynamics.tick(b),prevMain-.5e6*dt,prevMain+.5e6*dt);
  sideNode=std::clamp(sideDynamics.tick(s),prevSide-13e6*dt,prevSide+13e6*dt);
 }
 double mainPin()const{return mainNode*portScale+mainPinOffset;}
 double sidePin()const{return sideNode*portScale+sidePinOffset;}
 double mainCurrent()const{return mainNode/load+95e-9*(mainNode-prevMain)/dt;}
 double sideCurrent()const{return sideNode/load+105e-9*(sideNode-prevSide)/dt;}
 // Original meter branch 2k series and 1k equivalent movement, 1.5V zener.
 // Estimate incremental output load without treating macromodel's supply
 // current source as physical quiescent rail current.
 double meterCurrent()const{return (buf-std::clamp(buf/3.,-1.5,.6))/2000.;}
};
}
