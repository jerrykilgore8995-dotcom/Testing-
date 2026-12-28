#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include "timing_network.hpp"
#include "vca_table.hpp"
namespace e26e27 {
inline double clamp(double x,double l,double h){return std::clamp(x,l,h);}
inline double db(double x){return 20*std::log10(std::max(1e-12,x));}
inline double amp(double x){return std::exp(x*0.1151292546497022842);}
inline double cubic(double a,double b,double c,double d,double t){return b+0.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));}
// All modes use the same unverified nominal hardware and signal/control boundary.
// 0: bicubic tabulated nonlinear transistor DC solve; 1: bilinear tabulation;
// 2: ideal matched translinear exponential + nominal input impedance.
struct Result{double vin,iout;};
template<int Mode>
Result table(double i,double ec){
    if constexpr (Mode==2) return {0.,i*amp(-20*ec)};
    double u=clamp((i+imax)*(ni-1)/(2*imax),0,ni-1.);
    double v=clamp((ec-cmin)*(nc-1)/(cmax-cmin),0,nc-1.);
    int a=std::min(int(u),ni-2),b=std::min(int(v),nc-2);
    double fu=u-a,fv=v-b;
    auto get=[&](int y,int x,int k){return double(vcaTable[std::clamp(y,0,nc-1)][std::clamp(x,0,ni-1)][k]);};
    auto interp=[&](int k){
        if constexpr(Mode==0){
            auto row=[&](int y){return cubic(get(y,a-1,k),get(y,a,k),get(y,a+1,k),get(y,a+2,k),fu);};
            return cubic(row(b-1),row(b),row(b+1),row(b+2),fv);
        }else{
            auto row=[&](int y){return get(y,a,k)+(get(y,a+1,k)-get(y,a,k))*fu;};
            return row(b)+(row(b+1)-row(b))*fv;
        }
    };
    return {interp(0),interp(1)};
}
template<int Mode>
double vca(double v,double ec,double rin,double rf){
    // Feed resistor solved against computed finite input voltage, not a
    // synthetic distortion curve. Fixed-point iteration bounded for realtime.
    double i=clamp(v/rin,-imax,imax);
    if constexpr(Mode!=2){
        for(int k=0;k<4;++k){auto q=table<Mode>(i,ec);i=clamp((v-q.vin)/rin,-imax,imax);}
    }
    return table<Mode>(i,ec).iout*rf;
}
struct RC{
    double z=0, prev=0;
    double low(double x,double dt,double tau){
        double a=dt/(2*tau+dt); z=(1-2*a)*z+a*(x+prev);prev=x;return z;
    }
    double high(double x,double dt,double tau){return x-low(x,dt,tau);}
};
struct Parameters{
    double threshold=-10.,makeup=0.;int ratio=1,attack=3,release=4;
    bool bypass=false;
};
template<int Mode>
class Engine{
    ReleaseNetwork rel{4};
    int last=4;
    double dt=1./44100., gr=0., mk=0., thr=-10.;
    std::array<RC,2> audioIn{},audioOut{},detectorIn{},detectorOut{},audioHF{},detectorHF{};
    std::array<double,2> prev{};
public:
    static constexpr int substeps=Mode==0?4:Mode==1?2:1;
    void reset(double rate){
        dt=1./(rate*substeps); rel=ReleaseNetwork(4);last=4;gr=mk=0.;thr=-10.;
        audioIn={};audioOut={};detectorIn={};detectorOut={};audioHF={};detectorHF={};prev={};
    }
    double reduction()const{return gr;}
    void process(float& l,float& r,const Parameters& p){
        const int rr=std::clamp(p.release,0,4);
        if(rr!=last){double state=rel.voltage();rel=ReleaseNetwork(rr);rel.initial(state);last=rr;}
        double vv[2]={l,r},out[2]{};
        const double ratio=std::array<double,3>{2,4,10}[std::clamp(p.ratio,0,2)];
        const double ra=attack_ohms[std::clamp(p.attack,0,5)];
        // Nominal convention: 0 dBFS = +18 dBu. Actual console source routing
        // and detector summing/ratio bias need full 82E26 validation.
        constexpr double peak=8.7067;
        for(int j=0;j<substeps;++j){
            double blend=(j+1.)/substeps;
            mk+=(p.makeup-mk)*std::min(1.,dt/.003);
            thr+=(p.threshold-thr)*std::min(1.,dt/.003);
            double detector[2];
            for(int c=0;c<2;++c){
                double x=(prev[c]+(vv[c]-prev[c])*blend)*peak;
                double d=detectorIn[c].high(x,dt,47000*10e-6); // coupling assumption
                // A2 sidechain VCA at unity for this interim detector interface.
                d=vca<Mode>(d,0.,47000,33000);
                d=detectorHF[c].low(d,dt,33000*22e-12);
                d=detectorOut[c].high(d,dt,20000*6.8e-6);
                // INTERIM ideal rectifier & ratio mapping, not the full 82E26
                // rectifier/CA324/control voltage feedback circuit.
                const double level=db(std::abs(d)/peak * 47000./33000.*std::sqrt(1.0));
                detector[c]=std::max(0.,(level-thr)*(1.-1./ratio))*.05;
            }
            // Ideal precision-diode OR: one-way charge via actual attack R,
            // separate two diode inputs, release network with actual R13 load.
            // Voltage is sign-inverted positive representation of negative SSL bus.
            const double drive=std::max(detector[0],detector[1]);
            const bool be=(Mode==1);
            auto port=rel.companion(dt,be);
            double current=-port.e/(timing_shunt_ohms+port.z);
            double freeV=port.e+port.z*current;
            if(drive>freeV){
                const double g=1./ra+1./timing_shunt_ohms;
                current=(drive/ra-g*port.e)/(1+g*port.z);
            }
            double cv=clamp(rel.commit(current,dt,be),0.,3.);
            gr=cv*20.;
        }
        const double ec=clamp(gr*.05-mk*.05,cmin,cmax);
        const double audioDt=dt*substeps;
        // Audio path evaluated at the host rate; detector substeps are NOT
        // audio oversampling. This avoids interpolation/box-filter HF droop.
        for(int c=0;c<2;++c){
            double x=audioIn[c].high(vv[c]*peak,audioDt,15000*2.2e-6);
            double y=vca<Mode>(x,ec,15000,15000);
            y=audioHF[c].low(y,audioDt,15000*22e-12);
            y=audioOut[c].high(y,audioDt,.1);
            out[c]=y/peak;
        }
        prev={vv[0],vv[1]};
        if(!p.bypass){l=float(out[0]);r=float(out[1]);}
    }
};
}
