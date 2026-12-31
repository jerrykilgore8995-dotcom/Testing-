#pragma once
#include "audio_reduced_solver.hpp"
#include "control_fit.hpp"
#include "audio_transfer_fit.hpp"
#include "dense_timing.hpp"
namespace native1176 {
class Solver {
 AudioSolver audio;
 const DenseTiming& dense;
 double rate,attack=1,release=0,releaseTau=.0563567,releaseScale=1.0;
 double cachedEnv=-1.,cachedLevel=-40.,cachedTarget=0,cachedMappedTarget=0,cachedAttackAlpha=1.,cachedReleaseLevel=1e9,cachedReleaseAlpha=0,cachedAudioReleaseAlpha=0;
 double noiseScale=0;
 double cvState=0,audioState=0,halfPeak=0,priorHalfPeak=0,env=0,priorSec=0,peakLevel=-40.;
 int halfSamples=0,lastHalfSamples=1,ratioIndex=0;
 bool gainReduction=true,noise=false;
 uint32_t random=0x78be4591u;double noiseHP=0,noiseLP=0,noiseAlpha=0,noiseHighAlpha=0;
 static constexpr double qbias=-2.00480433477;
 // Loaded transformer secondary/input amplitude measured at the reference pad.
 static constexpr double levelReferencePeak=.775*1.4142135623730951*.2506;
 static double clamp(double x,double lo,double hi){return std::min(hi,std::max(lo,x));}
 static double lerp(double a,double b,double f){return a+f*(b-a);}
 static int ix(int ratio,bool all){return all?4:(ratio==4?0:ratio==8?1:ratio==12?2:3);}
 static double cvTarget(int ratio,double l){
  double s=clamp((l+40)*10,0,600);int i=std::min(599,int(s));return lerp(fit::cv[ratio*601+i],fit::cv[ratio*601+i+1],s-i);
 }
 static double mappedTarget(int ratio,double raw){
   double u=clamp(raw*200,0,1100);int i=std::min(1099,int(u));
   return lerp(fit::audioMap[ratio*1101+i],fit::audioMap[ratio*1101+i+1],u-i);
 }
 static double table3(const float* src,int ri,double l,double a,double r,int nr){
  double u=clamp((l+20)*2,0,80),v=clamp(a*20,0,20),w=clamp(r*(nr-1),0,nr-1);
  int i=std::min(79,int(u)),j=std::min(19,int(v)),k=std::min(nr-2,int(w));
  double uf=u-i,vf=v-j,wf=w-k;
  auto get=[&](int x,int y,int z){return src[(((ri*81+x)*21+y)*nr+z)];};
  double x0=lerp(lerp(get(i,j,k),get(i,j,k+1),wf),lerp(get(i,j+1,k),get(i,j+1,k+1),wf),vf);
  double x1=lerp(lerp(get(i+1,j,k),get(i+1,j,k+1),wf),lerp(get(i+1,j+1,k),get(i+1,j+1,k+1),wf),vf);
  return lerp(x0,x1,uf);
 }
 void resetControl(){cvState=audioState=env=halfPeak=priorHalfPeak=priorSec=0;halfSamples=0;lastHalfSamples=1;peakLevel=-40.;cachedEnv=-1.;cachedReleaseLevel=1e9;audio.setDriveVoltage(qbias);}
 double noiseSample(){
   random^=random<<13;random^=random>>17;random^=random<<5;
   double u=(double(random)/4294967296.-.5)*3.464101615;
   // Aggregate output-noise first candidate, separately calibrated against
   // the physical SPICE PSD. No claim of per-device stochastic parity.
   double w=u*noiseScale;
   noiseHP+=noiseHighAlpha*(w-noiseHP);noiseLP+=noiseAlpha*(w-noiseHP-noiseLP);
   return noiseLP;
 }
 public:
 explicit Solver(double sr):audio(sr),dense(DenseTiming::instance()),rate(sr){
  noiseAlpha=1-std::exp(-2*3.141592653589793*20000/rate);
  noiseHighAlpha=1-std::exp(-2*3.141592653589793*20/rate);noiseScale=.775*std::pow(10.,-74.05795/20.)*std::sqrt(rate/40000.);
 }
 void setRecoveryScale(double x){releaseScale=clamp(x,.4,1);cachedReleaseLevel=1e9;}
 void setC1Mode(int m){(void)m;} // production candidate: original C1-on audio only
 void setControls(double input,double output,double a,double r,int ratio,bool gr=true,bool all=false){
   attack=clamp(a,0,1);release=clamp(r,0,1);ratioIndex=ix(ratio,all);gainReduction=gr;cachedEnv=-1.;cachedReleaseLevel=1e9;
   const double tail=5e6*(1-release);releaseTau=.22e-6*(5e6*release+tail*270000/(tail+270000));
   audio.setControls(input,output,a,r,ratio,gr,all);
 }
 bool initializeControls(double input,double output,double a,double r,int ratio,bool gr=true,bool all=false){
  setControls(input,output,a,r,ratio,gr,all);resetControl();return audio.initializeControls(input,output,a,r,ratio,gr,all);
 }
 bool prepareSwitchPlans(double input,double output,double a,double r,int ratio,bool gr=true,bool all=false){
  setControls(input,output,a,r,ratio,gr,all);resetControl();return audio.prepareSwitchPlans(input,output,a,r,ratio,gr,all);
 }
 double process(double input){
   // Independent detector target fitted from closed-loop C1-open measurements.
   // Observe the circuit secondary (before Q1), so actual input transformer
   // loading and pad position determine drive. The rectifying control amp's
   // physical input port load is still present in the audio nodal network.
   double sec=audio.secondary(),absSec=std::abs(sec);
   ++halfSamples;
   if((sec>=0)!=(priorSec>=0)){
     if(halfSamples>1){priorHalfPeak=halfPeak;lastHalfSamples=halfSamples;}
     halfPeak=0;halfSamples=0;
   }
   priorSec=sec;halfPeak=std::max(halfPeak,absSec);
   if(halfSamples>std::min(int(rate*.1),std::max(8,2*lastHalfSamples))){
     priorHalfPeak*=std::max(0.,1.-1./(.0005*rate));halfPeak=std::max(absSec,halfPeak*std::max(0.,1.-1./(.0005*rate)));
   }
   env=std::max(halfPeak,priorHalfPeak);
   // Exact cache of repeated table coordinates: no change to the fitted law.
   if(env!=cachedEnv){
      cachedEnv=env;cachedLevel=20*std::log10(std::max(1e-12,env/levelReferencePeak));
      cachedTarget=gainReduction?cvTarget(ratioIndex,cachedLevel):0.;
      cachedMappedTarget=mappedTarget(ratioIndex,cachedTarget);
      double tau=std::max(2e-6,((dense.valid()?dense.value(true,ratioIndex,cachedLevel,attack,release):table3(fit::attackUs,ratioIndex,cachedLevel,attack,release,5))-10.)*1e-6);
      cachedAttackAlpha=1-std::exp(-1/(rate*tau));
   }
   double target=cachedTarget;
   if(target>=cvState){
      peakLevel=cachedLevel;
      cvState+=cachedAttackAlpha*(target-cvState);audioState+=cachedAttackAlpha*(cachedMappedTarget-audioState);
   }else{
      if(peakLevel!=cachedReleaseLevel){
        cachedReleaseLevel=peakLevel;
        const double tau=releaseTau*(dense.valid()?dense.value(false,ratioIndex,peakLevel,attack,release):table3(fit::releaseResidual,ratioIndex,peakLevel,attack,release,21));
        const double sat=1.-(1.-releaseScale)*release;
        cachedReleaseAlpha=1-std::exp(-1/(rate*tau));
        cachedAudioReleaseAlpha=1-std::exp(-1/(rate*tau*sat));
      }
      cvState+=cachedReleaseAlpha*(target-cvState);
      if(cachedMappedTarget<audioState)audioState+=cachedAudioReleaseAlpha*(cachedMappedTarget-audioState);
      else audioState=cachedMappedTarget;
   }
   // Integrate the calibrated physical gate-voltage domain, not the raw
   // state followed by a nonlinear map. The latter distorted 63% recovery.
   audio.setDriveVoltage(qbias+audioState);
   double y=audio.process(input);
   return noise?y+noiseSample():y;
 }
 double cv()const{return qbias+cvState;}
 double audioControl()const{return qbias+audioState;}
 double gate()const{return audio.gate();}
 double nodeVoltage(int n)const{return audio.nodeVoltage(n);}
 double secondary()const{return audio.secondary();}
 double preamp()const{return audio.preamp();}
 void enableNoise(bool e){noise=e;}
 double meterVolts()const{return 3900.*9.927236447904545e-5*std::exp(-std::max(0.,cvState)*20);}
 void setFactorAge(int n){audio.setAudioFactorAge(n);}
 void changeRate(double sr){rate=sr;audio.changeRate(sr);noiseAlpha=1-std::exp(-2*3.141592653589793*20000/rate);noiseHighAlpha=1-std::exp(-2*3.141592653589793*20/rate);noiseScale=.775*std::pow(10.,-74.05795/20.)*std::sqrt(rate/40000.);cachedEnv=-1;cachedReleaseLevel=1e9;}
 bool fullGridLoaded()const{return dense.valid();}
 int fails()const{return audio.fails();}
 int fallbacks()const{return audio.fallbacks();}
 int iters()const{return audio.iters();}
};
}
