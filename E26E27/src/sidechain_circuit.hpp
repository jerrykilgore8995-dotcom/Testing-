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
 if(x< -20.)return std::exp(x);
 double w=x>1.?x-std::log(x):std::exp(x);
 // Solve w+ln(w)=x; positive branch, with bounded Newton correction.
 for(int k=0;k<4;++k){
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
struct DetectorStage {
 std::array<TwoPole,4> dynamics{};
 double driver=0,rect=0,inputOffset=0,t6=0,d4=0,previousDriver=0;
 int last=-1;
 double x1=0,x2=0,x3=0,midDriver=0;
 TwoPole preDynamics;
 void setup(double dt){
   const double a[4][3]={{1.21906,1.21891,.00008179},{.535242,2.212007,.000001},{2.00599096,9.53236187,7.89953466},{.763914,.764406,.00028868}};
   for(int i=0;i<4;++i){dynamics[i].setup(dt*.5,a[i][0]*1e-6,a[i][1]*1e-6,a[i][2]*1e-6);dynamics[i].initial(detectorCurve(0,i).driver);}
   preDynamics.setup(dt*.5,22.61998262e-6,2.09142132e-6,21.93914702e-6);preDynamics.initial(0);
   last=-1;driver=rect=inputOffset=t6=d4=previousDriver=x1=x2=x3=midDriver=0;
 }
 double tick(double voltage,int ratio,double p18,double n18,double dt){
   auto d=detectorCurve(voltage,ratio);
   if(last!=ratio){dynamics[ratio].initial(d.driver);previousDriver=d.driver;last=ratio;preDynamics.initial(voltage);x1=x2=x3=voltage;}
   // Causal cubic reconstruction at the midpoint of the last signed
   // input interval, then solve both half steps. This avoids rectifying
   // and linearly interpolating an already nonlinear waveform.
   double midpoint=(5*voltage+15*x1-5*x2+x3)/16.;
   x3=x2;x2=x1;x1=voltage;
   // 10:1 reference has a strongly nonlinear closed-loop bandwidth:
   // identify a pole before its diode-feedback transfer, not merely
   // after rectification, from multi-amplitude SPICE transients.
   double a=ratio==2?preDynamics.tick(midpoint):midpoint;
   double b=ratio==2?preDynamics.tick(voltage):voltage;
   midDriver=dynamics[ratio].tick(detectorCurve(a,ratio).driver);
   double y=dynamics[ratio].tick(ratio==2?detectorCurve(b,ratio).driver:d.driver);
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
