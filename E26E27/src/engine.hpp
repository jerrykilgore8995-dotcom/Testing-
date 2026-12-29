#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include "timing_network.hpp"
#include "dielectric.hpp"
#include "specimen_caps.hpp"
#include "vca_table.hpp"
#include "vca_side_table.hpp"
#include "vca_output_load.hpp"
#include "vca_mismatch_table.hpp"
#include "vca_mismatch_1pct_table.hpp"
#include "vca_mismatch_1to3pct_table.hpp"
#include "vca_primary_noise_rails_Matched.hpp"
#include "vca_primary_noise_rails_OnePct.hpp"
#include "vca_primary_noise_rails.hpp"
#include "vca_primary_control_Matched.hpp"
#include "vca_primary_control_OnePct.hpp"
#include "vca_primary_control.hpp"
#include "vca_primary_current_Matched.hpp"
#include "vca_primary_current_OnePct.hpp"
#include "vca_primary_current.hpp"
#include "sidechain_circuit.hpp"
#include "vca2181a.hpp"
namespace e26e27 {
inline double clamp(double x,double l,double h){return std::clamp(x,l,h);}
inline double db(double x){return 20*std::log10(std::max(1e-12,x));}
inline double amp(double x){return std::exp(x*0.1151292546497022842);}
inline double cubic(double a,double b,double c,double d,double t){return b+0.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));}
// All modes use the same nominal, unverified circuit parameters and signal/control boundary.
// 0: bicubic tabulated nonlinear transistor DC solve at 2x;
// 1: bilinear tabulation at 2x, BE timing; 2: bicubic at 4x.
struct Result{double vin,iout;};
template<int Mode,bool Side=false,int Mismatch=0>
Result table(double i,double ec,int unit=0,int specimen=Mismatch){
    
    double u=clamp((i+imax)*(ni-1)/(2*imax),0,ni-1.);
    double v=clamp((ec-cmin)*(nc-1)/(cmax-cmin),0,nc-1.);
    int a=std::min(int(u),ni-2),b=std::min(int(v),nc-2);
    double fu=u-a,fv=v-b;
    const auto& grid=specimen==3?vcaMismatch1to3PctTable[unit]:specimen==2?vcaMismatch1PctTable[unit]:specimen==1?vcaMismatchTable[unit]:(Side?vcaSideTable:vcaTable);
    auto get=[&](int y,int x,int k){return double(grid[std::clamp(y,0,nc-1)][std::clamp(x,0,ni-1)][k]);};
    auto interp=[&](int k){
        if constexpr(Mode!=1){
            auto row=[&](int y){return cubic(get(y,a-1,k),get(y,a,k),get(y,a+1,k),get(y,a+2,k),fu);};
            return cubic(row(b-1),row(b),row(b+1),row(b+2),fv);
        }else{
            auto row=[&](int y){return get(y,a,k)+(get(y,a+1,k)-get(y,a,k))*fu;};
            return row(b)+(row(b+1)-row(b))*fv;
        }
    };
    return {interp(0),interp(1)};
}

// A bounded charge-domain capacitor pair. For the matched opposing 10uF
// capacitors the quadratic coefficient cancels; the equivalent capacitance
// is 5uF and cubic coefficient scales by 1/4. Dielectric parameters are
// representative estimates, not measured SSL parts. No output waveshaper.
struct LoadPort {double g=-1.,h=0.;}; // current out of driver = g*V + h
struct Cap {
    double c=1e-6, esr=0, a2=0, a3=0, v=0, ic=0;
    DielectricMemory da{};
    bool physical=false,ta=false;
    double lossZ=0,lossG=0,lossV=0,lossI=0,lossR=0,lossTau=.001;
    void adoptState(const Cap& other){v=other.v;ic=other.ic;da.initial(v);lossV=lossR*other.lossI;lossI=other.lossI;}
    void configure(int type,double dt){
        physical=true;ta=type==1;
        // Series dispersive loss impedance R/(1+jw tau) alongside a
        // small high-frequency ESR and parallel dielectric relaxation.
        // Fit equivalent series capacitance at 120Hz and representative
        // tan(delta)=0.04 (below the listed maxima, not an exact vintage cap).
        double cn=c,w=2*3.141592653589793*120;
        lossTau=type==0?.001:.0005;
        da.configure(cn,type,dt);
        auto z=1./(std::complex<double>(0,w*cn*(ta?TantalumLaw::dq(2.2):1.))+da.admittance(w));
        double x=w*lossTau,rt=.04/(w*cn),it=-1/(w*cn);
        double scale=(it+x*(rt-esr))/(z.imag()+x*z.real());
        c=cn/std::max(.5,std::min(2.,scale));
        da.configure(c,type,dt);
        z=1./(std::complex<double>(0,w*c*(ta?TantalumLaw::dq(2.2):1.))+da.admittance(w));
        lossR=std::max(0.,(rt-esr-z.real())*(1+x*x));
        lossZ=lossR/(1+2*lossTau/dt);
        lossG=(2*lossTau/dt-1)/(1+2*lossTau/dt);
    }
    std::complex<double> impedance(double frequency,double bias=0.) const {
        const std::complex<double> j(0,2*3.141592653589793*frequency);
        return esr+lossR/(1.+j*lossTau)+1./(j*c*(ta?TantalumLaw::dq(bias):1.)+da.admittance(j.imag())+(ta?TantalumLaw::reverseG(bias):0.));
    }
    double charge(double w) const {return c*(ta?TantalumLaw::q(w):w*(1+w*(a2+a3*w)));}
    double dc(double w) const {return c*(ta?TantalumLaw::dq(w):1+2*a2*w+3*a3*w*w);}
    // Linearize this sample's exact implicit charge companion at its
    // previous dielectric voltage. The sending opamp sees this physical
    // admittance/history before solving its terminal. The nonlinear
    // capacitor state itself is then updated by current() below.
    LoadPort receivingLoad(double receivingVoltage,double resistance,double dt) const {
        double r=resistance+esr,lossH=0,g=0,h=0;
        if(physical){lossH=lossG*lossV+lossZ*lossI;r+=lossZ;g=da.conductance();h=da.history();}
        double dv=2*dc(v)/dt,rg=ta?TantalumLaw::reverseG(v):0.,ri=ta?TantalumLaw::reverseI(v):0.;
        double K=dv+g+rg,B=-(dv+rg)*v-ic-h+ri;
        double inv=1/(1+r*K);
        return {K*inv,(B-K*(receivingVoltage+lossH))*inv};
    }
    double current(double source,double resistance,double dt){
        double r=resistance+esr, k=2/dt, q0=charge(v), w=v;
        // Series loss companion is solved together with the actual load,
        // rather than a post-filter. DA cells and leakage are parallel
        // with the nonlinear dielectric charge state.
        double lossH=0,g=0,h=0;
        if(physical){lossH=lossG*lossV+lossZ*lossI;r+=lossZ;source-=lossH;g=da.conductance();h=da.history();}
        double invR=1/r;
        // Fully implicit local companion; source and actual receiving
        // impedance determine voltage-dependent charge and distortion.
        for(int j=0;j<3;++j){
            double rev=ta?TantalumLaw::reverseI(w):0.,revG=ta?TantalumLaw::reverseG(w):0.;
            double d=(-(w-source)*invR-k*(charge(w)-q0)+ic-g*w+h-rev)/(invR+k*dc(w)+g+revG);
            w+=d;if(std::abs(d)<1e-12)break;
        }
        ic=k*(charge(w)-q0)-ic;v=w;
        double i=(source-w)*invR;
        if(physical){da.commit(w);lossV=lossH+lossZ*i;lossI=i;}
        return i;
    }
};

// WIMA MKP 2 polypropylene-family reference, 20 C. Published data:
// DA 0.05%, Rins >100 Gohm, tan(delta) <=5e-4 at 1k and <=8e-4 at 10k.
// The manufacturer does not publish a nonlinear charge curve; voltage
// coefficient is described as negligible. Keep the film charge linear,
// model finite losses, and do not invent harmonic generation.
inline Cap mkpSidechainCap(double c,double dt){
    Cap a{};a.c=c;a.physical=true;
    constexpr double pi=3.14159265358979323846;
    constexpr double w1=2*pi*1000,w10=2*pi*10000;
    a.esr=.00045/(w10*c);
    a.lossTau=1./(2*pi*1500.);
    const double x=w1*a.lossTau;
    a.lossR=.00032*(1.+x*x)/(w1*c);
    a.lossZ=a.lossR/(1.+2*a.lossTau/dt);
    a.lossG=(2*a.lossTau/dt-1.)/(1.+2*a.lossTau/dt);
    a.da.leak=1./(2.e11);
    // Distribute the 0.05% soakage over passive relaxation branches;
    // individual time constants are estimates, not measured WIMA data.
    constexpr double fractions[]{.00015,.00010,.00025},taus[]{.001,.1,100.};
    for(int j=0;j<3;++j){auto& b=a.da.cells[j];b.c=c*fractions[j];b.tau=taus[j];}
    a.da.setDt(dt);
    return a;
}
// Exact trapezoidal Thevenin companion of a *linear* physical film cap.
// Series C18 remains its own implicit nonlinear charge solve. The same
// branch current passes through both, including ESR and relaxation loss.
struct FilmPort {double z,e,k,g,h,lossH;};
inline FilmPort filmPort(const Cap& a,double dt){
    const double k=2./dt,g=a.da.conductance(),h=a.da.history();
    const double lossH=a.lossG*a.lossV+a.lossZ*a.lossI;
    const double z0=1./(k*a.c+g);
    return {z0+a.esr+a.lossZ,(k*a.c*a.v+a.ic+h)*z0+lossH,k,g,h,lossH};
}
inline void commitFilm(Cap& a,const FilmPort& p,double i){
    const double w=(i+p.k*a.c*a.v+a.ic+p.h)/(p.k*a.c+p.g);
    a.ic=p.k*a.c*(w-a.v)-a.ic;a.v=w;
    a.da.commit(w);a.lossV=p.lossH+a.lossZ*i;a.lossI=i;
}
#include "crush.hpp"
inline LoadPort detectorSeriesLoad(const Cap& c18,const Cap& f,bool on,double recv,double r,double dt){
    if(!on)return c18.receivingLoad(recv,r,dt);
    const auto p=filmPort(f,dt);
    return c18.receivingLoad(recv+p.e,r+p.z,dt);
}
inline double detectorSeriesCurrent(Cap& c18,Cap& f,bool on,double source,double r,double dt){
    if(!on)return c18.current(source,r,dt);
    const auto p=filmPort(f,dt);
    const double i=c18.current(source-p.e,r+p.z,dt);
    commitFilm(f,p,i);return i;
}
inline constexpr double detectorHpfCaps[]{0.,270e-9,160e-9,110e-9};
struct DetectorCoupling {
    struct Branch{
        Cap vintage{6.8e-6,1.2,1.2e-3,1.75e-4},modern{},vintageFilm{},modernFilm{};
    };
    std::array<Branch,4> b{};
    void setup(int ch,double dt){
        auto& a=b[0];
        a.vintage.c*=c18Scale[ch];a.vintage.configure(1,dt);
        a.modern=Cap{};a.modern.c=6.8e-6;a.modern.esr=.15;a.modern.physical=true;a.modern.da.configure(a.modern.c,2,dt);
        for(int k=1;k<4;++k){
            b[k].vintage=a.vintage;b[k].modern=a.modern;
            b[k].vintageFilm=mkpSidechainCap(detectorHpfCaps[k],dt);
            b[k].modernFilm=b[k].vintageFilm;
        }
    }
    // Seed a newly active switch branch from the current charge voltages;
    // a short transition then interpolates two physical terminal solves.
    // This is pop suppression, not a literal model of a relay's charge
    // injection. Preserve the C18 state and gain-control envelope.
    void seed(int dst,int src,double dt){
        if(dst==src)return;
        auto& a=b[dst];const auto& z=b[src];
        a.vintage=z.vintage;a.modern=z.modern;
        auto init=[&](Cap& c,Cap& f,const Cap& oldF){
            if(dst==0 && src!=0){
                c.v+=oldF.v;c.da.initial(c.v); // preserve total series voltage
            }else if(dst!=0){
                f=mkpSidechainCap(detectorHpfCaps[dst],dt);
                if(src!=0)f.adoptState(oldF);
                else f.ic=c.ic; // zero film voltage; consistent initial current
            }
        };
        init(a.vintage,a.vintageFilm,z.vintageFilm);
        init(a.modern,a.modernFilm,z.modernFilm);
    }
    void adoptVoice(double old,double next,const std::array<double,4>& hp){
        if(old==next)return;
        for(int k=0;k<4;++k)if(hp[k]>0.){
            auto& a=b[k];
            if(old==0.){a.modern.adoptState(a.vintage);if(k)a.modernFilm=a.vintageFilm;}
            if(old==1.){a.vintage.adoptState(a.modern);if(k)a.vintageFilm=a.modernFilm;}
        }
    }
    LoadPort load(const std::array<double,4>& hp,double x,double recv,double r,double dt) const{
        auto endpoint=[&](int k){
            const auto& a=b[k];
            if(x<=0.)return detectorSeriesLoad(a.vintage,a.vintageFilm,k!=0,recv,r,dt);
            if(x>=1.)return detectorSeriesLoad(a.modern,a.modernFilm,k!=0,recv,r,dt);
            auto v=detectorSeriesLoad(a.vintage,a.vintageFilm,k!=0,recv,r,dt);
            auto m=detectorSeriesLoad(a.modern,a.modernFilm,k!=0,recv,r,dt);
            return LoadPort{v.g+(m.g-v.g)*x,v.h+(m.h-v.h)*x};
        };
        LoadPort sum{0.,0.};
        for(int k=0;k<4;++k){if(hp[k]==1.)return endpoint(k);if(hp[k]>0.){auto p=endpoint(k);sum.g+=hp[k]*p.g;sum.h+=hp[k]*p.h;}}
        return sum;
    }
    double current(const std::array<double,4>& hp,double x,double src,double r,double dt){
        auto endpoint=[&](int k){
            auto& a=b[k];
            if(x<=0.)return detectorSeriesCurrent(a.vintage,a.vintageFilm,k!=0,src,r,dt);
            if(x>=1.)return detectorSeriesCurrent(a.modern,a.modernFilm,k!=0,src,r,dt);
            double v=detectorSeriesCurrent(a.vintage,a.vintageFilm,k!=0,src,r,dt);
            return v+(detectorSeriesCurrent(a.modern,a.modernFilm,k!=0,src,r,dt)-v)*x;
        };
        double sum=0.;
        for(int k=0;k<4;++k){if(hp[k]==1.)return endpoint(k);if(hp[k]>0.)sum+=hp[k]*endpoint(k);}
        return sum;
    }
};

// Dominant-pole reduction of the named opamp with feedback impedance,
// finite output resistance, external load, input differential-pair
// transconductance, slew and output swing/current limits. NE5534 values
// from TI; the TL081 reduction uses period nominal data. This is not a
// transistor-for-transistor model of the IC or calibrated THD.
struct TIA {
    double rf,cf,load,gbw,slew,ro,maxI,vt;
    double u=0,fb=0,ic=0,vn=0,y=0;
    // Primary model: overload-state integration and vendor-macro output limits.
    double headroom=2.7; bool calibrated=false; int recovery=0;
    double openGain=100000.,prevDiff=0.,curvature=1.,jfLim=1.2016207;bool jfetInput=false;
    double step(double i,double dt,double positiveRail,double negativeRail,double offset=0,double injected=0,LoadPort receiving={}){
        const double lim=std::min(positiveRail-headroom, -negativeRail-headroom);
        // Substep the exit from saturation only. At 44.1k/4x the 5.67us
        // internal step is comparable to the measured 4–8us recovery.
        // The feedback network sees its own local state at <=0.75us.
        if(calibrated && dt>0.75e-6 && std::abs(y)>.975*lim && std::abs(i*rf)<.96*lim){
            int n=std::min(16,int(std::ceil(dt/.75e-6)));
            for(int k=0;k<n;++k)stepCore(i,dt/n,positiveRail,negativeRail,offset,injected,receiving);
            recovery=4;
            return y;
        }
        return stepCore(i,dt,positiveRail,negativeRail,offset,injected,receiving);
    }
    double diffLaw(double e,double& slope) const {
        if(calibrated&&jfetInput){
            // TL081 vendor macro PJF pair, 195uA tail, beta=270.1uA/V^2.
            const double lim=jfLim,cut=lim*.7071067811865475;
            double x=std::clamp(e,-cut,cut),r=x/lim,z=r*r;
            double k=std::sqrt(1-z);slope=std::abs(e)<cut?(1-2*z)/k:0.;
            return x*k;
        }
        if(calibrated){
            // NE5534 vendor emitter-degenerated differential pair; two
            // 329ohm emitters, 133uA tail. Use normalized implicit
            // input-voltage law e=2VT*atanh(d)+REE*Itail*d.
            constexpr double V=.0514+.043757;
            const double twoVT=.0514*curvature,re=V-twoVT;
            double t=e/V;
            if(std::abs(t)<.18){
                const double k=twoVT/(3*V);
                slope=1-3*k*t*t;return V*t*(1-k*t*t);
            }
            double x=std::clamp(std::tanh(t),-.99999999,.99999999);
            for(int n=0;n<3;n++){
                double g=twoVT/(1-x*x)+re;
                x=std::clamp(x+(e-twoVT*std::atanh(x)-re*x)/g,-.99999999,.99999999);
            }
            slope=V/(twoVT/(1-x*x)+re);return V*x;
        }
        double t=e/vt, f=std::abs(t)<.1?t*(1-t*t/3):std::tanh(t);
        slope=std::abs(t)<.1?1-t*t:1-f*f;return vt*f;
    }
    double stepCore(double i,double dt,double positiveRail,double negativeRail,double offset,double injected,LoadPort receiving){
        double lo=negativeRail+headroom,hi=positiveRail-headroom;
        // Trapezoidal integration rings when the feedback capacitor is
        // driven into saturation at a step much longer than Rf*Cf.
        // During large-signal overload, use a dissipative companion;
        // the normal small-signal response is unchanged.
        if(calibrated && (std::abs(i*rf)>std::min(hi,-lo)*.985 || std::abs(y)>std::min(hi,-lo)*.98))recovery=4;
        bool be=calibrated && recovery>0;
        if(recovery>0)--recovery;
        double gcap=(be?1.:2.)*cf/dt, g=1/rf+gcap, h=-gcap*fb-(be?0:ic);
        double w=(i-h)/g;
        double pole=2*3.14159265358979323846*gbw/openGain;
        // Trapezoidal dominant-pole integration preserves closed-loop Z
        // phase. Backward Euler is retained in overload and legacy models.
        double q=dt*pole*(calibrated&&!be?.5:1.);
        double a=q*openGain/(1+q),hist=u/(1+q);
        if(calibrated&&!be)hist=(1-q)*hist+a*prevDiff;
        
        double loadG=receiving.g>=0?receiving.g:1/load;
        double d=1+ro*loadG;
        double portI=i+injected-receiving.h;
        // Feedback/output equation solved using Newton on the differential
        // pair law. Limit input argument to avoid exponential overflow.
        double z=(hist+a*(offset-w)+ro*portI)/(d+a);
        for(int k=0;k<2;++k){
            double derivative=0.;
            double f=diffLaw(offset-z-w,derivative);
            double delta=(hist+a*f+ro*portI-d*z)/(d+a*derivative);
            z+=clamp(delta,-8.,8.);
        }
        double target=clamp(z*d-ro*portI,lo,hi);
        target=clamp(target,u-slew*dt,u+slew*dt);
        y=clamp((target+ro*portI)/d,lo,hi);
        const double outI=(target-y)/ro;
        if(std::abs(outI)>maxI){
            if(calibrated)y=clamp((std::copysign(maxI,outI)+portI)/std::max(1e-12,loadG),lo,hi);
            else y=target-std::copysign(maxI*ro,outI);
        }
        u=target;double ignored;prevDiff=diffLaw(offset-y-w,ignored);vn=y+w;fb=w;ic=gcap*fb+h;
        // prevent invalid state in a hard overload; summing node clamps
        // at the input protection region (the reduced model omits diode current).
        vn=clamp(vn,-2.,2.);
        return y;
    }
};
inline TIA ne5534(double rf,double cf,double load){return {rf,cf,load,10e6,6e6,50.,.038,.0514};}
inline TIA tl081(double rf,double cf,double load){return {rf,cf,load,3e6,13e6,100.,.025,.20};}
inline void configurePrimaryTIA(TIA& t,bool fet=false){
    // Vendor macro diode clamp (2.7 / 2.2 V plus forward junction)
    // reference saturation at actual stage loads and +/-17.88V rails.
    // Account for internal output resistance/current when setting the limit.
    t.headroom=fet?1.18:1.89;
    t.calibrated=true;t.jfetInput=fet;
    // Actual loaded macro fixture closed-loop Z, 20 Hz and 1 kHz.
    // Effective differential-pair curvature fit to the vendor K3 at
    // 5/10kHz, 8.707/13.798V peak at actual stage load; no output shaper.
    // Ro1=50 (NE5534) and 150 (TL081) in named vendor macros.
    if(fet){t.ro=150.;t.openGain=114320.;t.gbw=3.446e6;t.curvature=.9653;t.jfLim=1.2016207/std::sqrt(t.curvature);}
    else if(t.rf<20000.){t.openGain=61550.;t.gbw=9.234e6;t.curvature=.7700;}
    else{t.openGain=57350.;t.gbw=8.605e6;t.curvature=.6220;}
}
struct RC{
    double z=0,prev=0;
    double low(double x,double dt,double tau){
        double a=dt/(2*tau+dt); z=(1-2*a)*z+a*(x+prev);prev=x;return z;
    }
};
struct Random {
    uint32_t state=0x12345678u;
    double sample(){
        state^=state<<13;state^=state>>17;state^=state<<5;
        return (double(state)*2.3283064365386963e-10-.5)*3.4641016151377544;
    }
};
struct Supply {
    double phase=0,p18=17.88,n18=-17.88,p15=15.,n15=-15.,sine=0,negNoise=0,regP=0,regN=0;
    Random pRng{0x98ad73a1u},nRng{0x73af981bu};
    void step(double dt,double loadP,double loadN, bool noise,double vcP=-1.,double vcN=-1.){
        phase+=dt*2*3.14159265358979323846*60.;
        if(phase>6.283185307179586)phase-=6.283185307179586;
        // Representative 1mV RMS upstream ripple, not a measured console PSU.
        // Same rail state shared by detector/audio and both channels.
        double ac=noise?.00141421356*std::sin(phase*2):0;
        sine=noise?std::sin(phase):0;
        double a=dt/(dt+100e-6);
        p18+=a*(18.+ac-10.*loadP-p18);
        n18+=a*(-18.-ac+10.*loadN-n18);
        // Representative LM7815 / LM337 typical noise, separate shared rails.
        // 90uV RMS over 100kHz positive; 0.003% (450uV at 15V)
        // negative over 10Hz-10kHz. One-pole shaping, not measured spectra.
        double b=1.-std::exp(-dt*2*3.141592653589793*6366.);
        negNoise+=(noise?nRng.sample()*450e-6*std::sqrt((2-b)/b)-negNoise:-negNoise)*b;
        p15=15.+(p18-17.88)*.001-.05*(loadP-.012)+(noise?pRng.sample()*90e-6*std::sqrt(std::min(.5/dt,100000.)/100000.):0.);
        n15=-15.+(n18+17.88)*.001+.05*(loadN-.012)+negNoise;
        if(vcP>=0){
            // Separate regulator load from opamp supply current. 7815/LM337
            // nominal 15V at idle; 0.05 ohm incremental output impedance
            // (representative), 47uF regulator output reservoir. The four
            // rear/quad quiet VCAs contribute DC load but no signal current.
            const double zp=.05,zn=.05,cap=47e-6;
            const double ap=dt/(dt+zp*cap),an=dt/(dt+zn*cap);
            regP+=ap*(-zp*(vcP-.04019)-regP);
            regN+=an*( zn*(vcN-.03461)-regN);
            p15+=regP+zp*(loadP-.012);
            n15+=regN-zn*(loadN-.012);
        }
    }
};
inline double johnson(double r,double bw){return std::sqrt(4*1.380649e-23*298.15*r*bw);}

// Dynamic terminal solution derived from the 202C ngspice DC grid. The
// small AC correction is the low-frequency Taylor reduction of the
// separately solved small-signal reference (phase ~0.2 deg at 20k, unity).
// No device substitution or empirical extra saturation applied here.
using VcaWeights=std::array<double,4>;
inline constexpr int specimenIds[4]={3,2,0,4};
template<int Mode,bool Side=false,int Mismatch=0> struct VCA {
    int unit=0;
    double vin=0,prev=0,prev2=0,drawP=0,drawN=0;
    struct Terminal { double vin,x,drawP,drawN,ec; };
    Terminal solve(double current,double ec,double p15,double n15,double vo,int specimen) const{
        if constexpr(Mismatch==3) if(specimen==4){
            const int ss=Side?1:0;
            double u=clamp((current+.0012)/.0000075,0.,320.);
            int i=std::min(int(u),319);double f=u-i;
            auto eval=[&](const auto& a,double E,int z){
                double v=clamp((E+.75)/.025,0.,150.);int j=std::min(int(v),149);double g=v-j;
                auto get=[&](int jj,int ii){return a[std::clamp(jj,0,150)][std::clamp(ii,0,320)][z];};
                auto row=[&](int jj){return cubic(get(jj,i-1),get(jj,i),get(jj,i+1),get(jj,i+2),f);};
                return cubic(row(j-1),row(j),row(j+1),row(j+2),g);
            };
            // Modern parts use a buffered, low-Z 20/167.84 voltage adapter,
            // included in the coordinate of their SPICE terminal grids.
            double a=eval(xlogicGrid[ss],ec,0),x=eval(xlogicGrid[ss],ec,1);
            double ui=clamp((current+.0012)/.00015,0.,16.),ue=clamp((ec+.75)/.25,0.,15.);
            int ii=std::min(int(ui),15),jj=std::min(int(ue),14);
            double fi=ui-ii,fe=ue-jj;
            auto bilinear=[&](const auto& t,int z){
                double c=t[jj][ii][z]+fi*(t[jj][ii+1][z]-t[jj][ii][z]);
                double d=t[jj+1][ii][z]+fi*(t[jj+1][ii+1][z]-t[jj+1][ii][z]);return c+fe*(d-c);
            };
            const auto& r=xlogicRail[ss];const auto& t=xlogicLoad[ss];
            double dp=p15-15.,dn=n15+15.,dv=clamp(vo-(Side?0.:-.00022736),-.01,.01);
            return {a+bilinear(r,0)*dp+bilinear(r,2)*dn+bilinear(r,4)*dv,
                x+bilinear(r,1)*dp+bilinear(r,3)*dn+bilinear(r,5)*dv,
                bilinear(t,0),bilinear(t,1),ec};
        }
        double vin=0,drawP=0,drawN=0;
        if constexpr(Mismatch==3){
            // R13/R31 (909 ohms) driven from the 82E27 control output.
            // The DC EC command already includes the nominal port divider.
            // Signal-dependent port current produces local EC modulation;
            // use the actual specimen current relative to zero input.
            double u=clamp((current+.0012)/.0000375,0.,64.);
            double v=clamp((ec+.75)/.25,0.,15.);
            int i=std::min(int(u),63),j=std::min(int(v),14);
            double f=u-i,g=v-j;
            const auto& a=specimen==0?primaryControlMatched[unit]:specimen==2?primaryControlOnePct[unit]:primaryControl[unit];
            auto row=[&](int k){return cubic(a[k][std::max(0,i-1)],a[k][i],a[k][i+1],a[k][std::min(64,i+2)],f);};
            double di=row(j)+(row(j+1)-row(j))*g;
            ec+=di*(909.*800./(909.+800.));
        }
        Result q=table<Mode,Side,Mismatch>(clamp(current,-imax,imax),ec,unit,specimen);
        // Central differences from +/-0.1V SPICE supply sweep, 0..1V EC.
        // Small-signal rail coupling only; extrapolation beyond normal rails
        // is not supported. This produces signal dependent supply crosstalk.
        double dp=p15-15.,dn=n15+15.;
        double e=clamp(ec,0.,1.);
        vin=q.vin+(Side?.0244397:.0244444)*dp+(Side?.0002598:.0002563)*dn;
        double sens=(Side?5.18e-8:1.427e-8)*std::exp(-(Side?1.59:1.21)*std::max(0.,ec));
        double x=q.iout*(1+(Side?(-.0001305+.0007622*e):(.00004056-.00008515*e))*dp
               +(Side?(.000003674-.00001425*e):(.000001666+.000005794*e))*dn)
               +sens*dp+(Side?3.4e-10:3.4e-11)*dn;
        // Local terminal Jacobian extracted by +/-10mV perturbation of
        // the actual SPICE output pin. Receiver summing-node voltage is
        // relative to its nominal DC bias, preserving finite load coupling.
        double ui=clamp((current+.0012)/.00015,0.,16.),ue=clamp((ec+.75)/.25,0.,15.);
        int ii=std::min(int(ui),15),ee=std::min(int(ue),14);
        double fi=ui-ii,fe=ue-ee;
        const auto &g=specimen==3?voMismatch1to3Pct[unit]:specimen==2?voMismatch1Pct[unit]:specimen==1?voMismatch[unit]:(Side?vo_side:vo_main);
        auto deriv=[&](int k){double a=g[ee][ii][k]+fi*(g[ee][ii+1][k]-g[ee][ii][k]);double b=g[ee+1][ii][k]+fi*(g[ee+1][ii+1][k]-g[ee+1][ii][k]);return a+fe*(b-a);};
        if constexpr(Mismatch==3){
            // Replace nominal rail factors with local derivatives of this specimen.
            // Stay within the characterized operating region during hard overload:
            // the extreme DC grid can jump between transistor saturation branches.
            double ru=clamp(ui,2.,14.), re=clamp(ue,0.,15.);
            int ri=std::min(int(ru),15),rj=std::min(int(re),14);
            double rf=ru-ri,rg=re-rj;
            auto rail=[&](int k){
                const auto& t=specimen==0?primaryRailsMatched[unit]:specimen==2?primaryRailsOnePct[unit]:primaryRails[unit];
                double a=t[rj][ri][k]+rf*(t[rj][ri+1][k]-t[rj][ri][k]);
                double b=t[rj+1][ri][k]+rf*(t[rj+1][ri+1][k]-t[rj+1][ri][k]);
                return a+rg*(b-a);
            };
            auto load=[&](int k){
                const auto& t=specimen==0?primaryCurrentMatched[unit]:specimen==2?primaryCurrentOnePct[unit]:primaryCurrent[unit];
                double a=t[rj][ri][k]+rf*(t[rj][ri+1][k]-t[rj][ri][k]);
                double b=t[rj+1][ri][k]+rf*(t[rj+1][ri+1][k]-t[rj+1][ri][k]);
                return a+rg*(b-a);
            };
            drawP=load(0);drawN=load(1);
            vin=q.vin+rail(0)*dp+rail(2)*dn;
            x=q.iout+rail(1)*dp+rail(3)*dn;
        }
        double dv=clamp(vo,-.01,.01);
        vin+=deriv(0)*dv;
        x+=deriv(1)*dv;
        return {vin,x,drawP,drawN,ec};
    }
    double step(double current,double ec,double dt,double p15,double n15,double vo,int specimen=Mismatch,double blend=1.){
        Terminal q;
        if constexpr(Mismatch==3){
            if(blend<=0.)q=solve(current,ec,p15,n15,vo,3);
            else if(blend>=1.)q=solve(current,ec,p15,n15,vo,specimen);
            else{
                q=solve(current,ec,p15,n15,vo,3);
                const auto g=solve(current,ec,p15,n15,vo,specimen);
                q.vin+=(g.vin-q.vin)*blend;q.x+=(g.x-q.x)*blend;
                q.drawP+=(g.drawP-q.drawP)*blend;q.drawN+=(g.drawN-q.drawN)*blend;
                q.ec+=(g.ec-q.ec)*blend;
            }
        }else q=solve(current,ec,p15,n15,vo,Mismatch);
        vin=q.vin;drawP=q.drawP;drawN=q.drawN;ec=q.ec;
        double x=q.x;
        double delay=(Side?(2.47e-9+1.45e-9*std::max(0.,ec)*std::max(0.,ec)):(.72e-9+.30e-9*std::max(0.,ec)*std::max(0.,ec)))/dt;
        double boost=(ec<0?1.98e-14:(Side?8.84e-15:9.69e-15)/(1+std::max(0.,ec)))/(dt*dt);
        if constexpr(Mismatch==3) if(specimen==4 && blend>=1.){
            double e=clamp((ec+.75)/.25,0.,15.);int k=std::min(int(e),14);
            const auto& a=xlogicAC[Side?1:0];
            delay=(a[k][0]+(e-k)*(a[k+1][0]-a[k][0]))/dt;
            boost=(a[k][1]+(e-k)*(a[k+1][1]-a[k][1]))/(dt*dt);
        }
        double out=x-delay*(x-prev)-boost*(x-2*prev+prev2);
        prev2=prev;prev=x;
        return out;
    }
    double step(double current,double ec,double dt,double p15,double n15,double vo,const VcaWeights& w){
        if constexpr(Mismatch!=3) return step(current,ec,dt,p15,n15,vo);
        for(int k=0;k<4;++k)if(w[k]==1.)return step(current,ec,dt,p15,n15,vo,specimenIds[k],1.);
        Terminal q{};double delay=0,boost=0;
        for(int k=0;k<4;++k) if(w[k]>0.){
            const auto t=solve(current,ec,p15,n15,vo,specimenIds[k]);
            q.vin+=w[k]*t.vin;q.x+=w[k]*t.x;q.drawP+=w[k]*t.drawP;q.drawN+=w[k]*t.drawN;
            double e=t.ec,ee=std::max(0.,e);
            double d=Side?(2.47e-9+1.45e-9*ee*ee):(.72e-9+.30e-9*ee*ee);
            double b=e<0?1.98e-14:(Side?8.84e-15:9.69e-15)/(1+ee);
            if(k==3){
                double u=clamp((e+.75)/.25,0.,15.);int j=std::min(int(u),14);
                const auto& a=xlogicAC[Side?1:0];
                d=a[j][0]+(u-j)*(a[j+1][0]-a[j][0]);
                b=a[j][1]+(u-j)*(a[j+1][1]-a[j][1]);
            }
            delay+=w[k]*d/dt;boost+=w[k]*b/(dt*dt);
        }
        vin=q.vin;drawP=q.drawP;drawN=q.drawN;
        double x=q.x,out=x-delay*(x-prev)-boost*(x-2*prev+prev2);
        prev2=prev;prev=x;return out;
    }

};
inline double ratioDrive(double rectified,int ratio,double supply=12.){
    double current=rectified/20000.,b;
    if(ratio==0 || ratio==3){
        const double r40=ratio==3?120000.:270000.;
        const double r41=ratio==3?27000.:68000.;
        const double r44=3900000.,r45=620000.;
        b=-(current-supply/r44)/(1./1000000.+1./r40);
        // D7 nonlinear transition between ratio feedback branches.
        double v0=(b/r41+supply/r45)/(1./r41+1./r45);
        // Representative DSW junction at the actual branch current.
        double vf=.45;
        if(v0<-vf){
            const double k0=-vf/r41+(-vf-supply)/r45;
            b=-(current-supply/r44-k0)/(1./1000000.+1./r40+1./r41);
        }
    }else if(ratio==1)b=-(current-supply/1600000.)/(1./1000000.+1./510000.);
    else b=-(current-supply/1200000.)*1000000.;
    return clamp(-b,0.,14.);
}
inline constexpr double cvDivider=800./(800.+909.+4.*100.);
struct Parameters{
    double threshold=-26.,makeup=0.,blend=1.;int ratio=1,attack=3,release=4;
    bool bypass=false,noise=true,mix=false;
    int crushMode=0; double crushBlend=1.; // Off, 46%, 48%, 49% AC feedback
    int sidechainHPF=0; // 0 off, 1 60Hz, 2 100Hz, 3 150Hz.
    int vcaSpecimen=3; // 0 matched, 2 fixed 1%, 3 existing 1–3%, 4 single trimmed 2181A.
#ifdef E26_TEST_FIXED_CONTROL
    bool holdControl=false;
#endif
};

// Windowed-sinc 2x half-band FIR. Both polyphase branches have unity
// DC gain after upsampling; total group delay is 60 host samples.
// Fixed coefficients and state, no allocations or lookahead.
struct Halfband {
    static constexpr int N=121;
    std::array<double,N> h{};
    std::array<double,2*N> x{};
    int pos=0;
    void setup(){
        double g=0;
        for(int n=0;n<N;++n){int k=n-(N-1)/2;
            double w=.42-.5*std::cos(2*3.141592653589793*n/(N-1))+.08*std::cos(4*3.141592653589793*n/(N-1));
            h[n]=(k==0?.5:std::sin(3.14159265358979323846*k/2)/(3.14159265358979323846*k))*w;g+=h[n];
        }
        for(auto& v:h)v/=g;x={};pos=0;
    }
    double tick(double v){
        // Mirrored delay line removes 60 wrap branches per half-band
        // tick; four independent accumulation chains help CPU scheduling.
        x[pos]=x[pos+N]=v;
        const double* p=x.data()+pos+N;
        double a=0,b=0,c=0,d=0;
        for(int k=1;k<N;k+=8){
            a+=h[k]*p[-k];b+=h[k+2]*p[-k-2];
            c+=h[k+4]*p[-k-4];d+=h[k+6]*p[-k-6];
        }
        double y=(a+b)+(c+d)+h[(N-1)/2]*p[-(N-1)/2];
        if(++pos==N)pos=0;return y;
    }
};
template<int Mode,int Mismatch=0> class Engine{
    struct Channel {
        // Patch receiver and transmitter: matched reverse-series 10uF pair;
        // actual 30.1k/33p feedback, 47-ohm driver and shunt termination.
        Cap in{5e-6,1.6,0,4.4e-6},aCouple{2.2e-6,1.5,1.2e-4,1.75e-5},
            out{5e-6,1.6,0,4.4e-6};
        Cap cleanIn{},cleanA{},cleanOut{};
        // Linear companion of the audio path, independent of gain control.
        Cap dryIn{},dryA{},dryOut{},dryCleanIn{},dryCleanA{},dryCleanOut{};
        RC dryLP2{},dryLP3{},dryLP4{},dryBandwidth{};
        DetectorCoupling detectorCouple{};
        TIA t2=ne5534(30100,33e-12,1/(1./15000+1./94000)),
            t3=ne5534(15000,22e-12,1/(1./15000+1./30100)),
            t4=ne5534(30100,33e-12,10010),
            t5=tl081(33000,22e-12,10000);
        VCA<Mode,false,Mismatch> a;VCA<Mode,true,Mismatch> d;
        RC rect{},mixLF{},mixHF{};
        DetectorStage detector{};
        Random rng{};
        double drive=0,phasePrev=0,phaseOut=0;
    };
    std::array<Channel,2> c{};
    std::array<Halfband,2> up{},down{},up2{},down2{};
    std::array<std::array<float,90>,2> dry{};
    unsigned dryPos=0;
    double blendWet=1.;CrushStage crush{};
    ReleaseNetwork rel{4};Supply supply{};ControlStages controls{};
    int last=4;bool priming=false;
    VcaWeights weights{1.,0.,0.,0.},startWeights{1.,0.,0.,0.};
    int targetMode=0;double transition=1.;
    std::array<double,4> hpfWeights{1.,0.,0.,0.},hpfStart{1.,0.,0.,0.};
    int hpfTarget=0;double hpfTransition=1.;
    void updateHPF(int selection){
        const int desired=std::clamp(selection,0,3);
        if(priming){hpfWeights={};hpfWeights[desired]=1.;hpfTarget=desired;hpfTransition=1.;return;}
        if(hpfTarget!=desired){
            if(hpfWeights[desired]==0.){
                int src=int(std::max_element(hpfWeights.begin(),hpfWeights.end())-hpfWeights.begin());
                for(auto& a:c)a.detectorCouple.seed(desired,src,dt);
            }
            hpfStart=hpfWeights;hpfTarget=desired;hpfTransition=0.;
        }
        if(hpfTransition<1.){
            hpfTransition=std::min(1.,hpfTransition+dt/.01);
            for(int k=0;k<4;++k)hpfWeights[k]=(1.-hpfTransition)*hpfStart[k]+(k==hpfTarget?hpfTransition:0.);
        }
    }
    static double capCurrent(Cap& a,Cap& b,double w,double v,double r,double dt){
        if(w<=0.)return a.current(v,r,dt);if(w>=1.)return b.current(v,r,dt);
        double x=a.current(v,r,dt);return x+(b.current(v,r,dt)-x)*w;
    }
    static double dryCap(Cap& a,double source,double r,double dt){
        const auto p=filmPort(a,dt);
        const double i=(source-p.e)/(r+p.z);
        commitFilm(a,p,i);return i*r;
    }
    static double dryCap(Cap& a,Cap& b,double w,double source,double r,double dt){
        if(w<=0.)return dryCap(a,source,r,dt);
        if(w>=1.)return dryCap(b,source,r,dt);
        double v=dryCap(a,source,r,dt);return v+(dryCap(b,source,r,dt)-v)*w;
    }
    double dryReference(Channel& s,double v,double w){
        // Three coupling networks and their physical feedback RCs.
        // No detector, gain reduction, makeup, saturation, hum or noise.
        // Both branches share the same oversampling and output decimator.
        v=dryCap(s.dryIn,s.dryCleanIn,w,v,30100+47.*drive2,dt);
        v=s.dryLP2.low(v,dt,s.t2.rf*s.t2.cf);
        v=dryCap(s.dryA,s.dryCleanA,w,v,15000.,dt);
        v=s.dryLP3.low(v,dt,s.t3.rf*s.t3.cf);
        v=dryCap(s.dryOut,s.dryCleanOut,w,v,30100+47.*drive4,dt);
        v=s.dryLP4.low(v,dt,s.t4.rf*s.t4.cf);
        // Residual finite closed-loop amplifier bandwidth (aggregate, fitted to small-signal wet phase).
        return s.dryBandwidth.low(v,dt,0.08e-6)/peak;
    }
    static LoadPort capLoad(const Cap& a,const Cap& b,double w,double v,double r,double dt){
        if(w<=0.)return a.receivingLoad(v,r,dt);if(w>=1.)return b.receivingLoad(v,r,dt);
        auto x=a.receivingLoad(v,r,dt),y=b.receivingLoad(v,r,dt);
        return {x.g+(y.g-x.g)*w,x.h+(y.h-x.h)*w};
    }
    void updateVoicing(int specimen){
        int desired=specimen==4?3:specimen==0?2:specimen==2?1:0;
        const double old=weights[3];
        if(priming){weights={};weights[desired]=1.;targetMode=desired;transition=1.;}
        else{
            if(targetMode!=desired){startWeights=weights;targetMode=desired;transition=0.;}
            if(transition<1.){
                transition=std::min(1.,transition+dt/.01);
                for(int k=0;k<4;++k)weights[k]=(1.-transition)*startWeights[k]+(k==targetMode?transition:0.);
            }
        }
        double x=weights[3];if(x==old)return;
        for(int j=0;j<2;++j){
            auto& a=c[j];
            if(!priming){
                a.detectorCouple.adoptVoice(old,x,hpfWeights);
                if(old==0.){a.cleanIn.adoptState(a.in);a.cleanA.adoptState(a.aCouple);a.cleanOut.adoptState(a.out);a.dryCleanIn.adoptState(a.dryIn);a.dryCleanA.adoptState(a.dryA);a.dryCleanOut.adoptState(a.dryOut);}
                if(old==1.){a.in.adoptState(a.cleanIn);a.aCouple.adoptState(a.cleanA);a.out.adoptState(a.cleanOut);a.dryIn.adoptState(a.dryCleanIn);a.dryA.adoptState(a.dryCleanA);a.dryOut.adoptState(a.dryCleanOut);}
            }
            auto cf=[x](double base,double scale){return x==0.?base*scale:x==1.?base:base*(scale+(1.-scale)*x);};
            a.t2.cf=cf(33e-12,c7Scale[j]);a.t3.cf=cf(22e-12,c10Scale[j]);
            a.t4.cf=cf(33e-12,c15Scale[j]);a.t5.cf=cf(22e-12,c17Scale[j]);
        }
    }
    std::array<double,2> traceV{},tracePrev{};double groundI=0.;
    double dt=1./88200.,gr=0,thr=0,mk=0,sideEC=0,mainEC=0,bw=44100.;
    double nv2=0,nv3=0,nv4=0,nv5=0,nvca=0,nvaIn=0,nvdIn=0,sqrtBW=0;
    double vcaNoise(int unit,double ec) const{
        if constexpr(Mismatch==3){
            double e=clamp((ec+.75)/.25,0.,15.);
            int k=std::min(int(e),14);
            auto density=[&](const auto& n){return sqrtBW*(n[k]+(e-k)*(n[k+1]-n[k]));};
            auto n=[&](int k){return k==0?density(primaryNoise[unit]):k==1?density(primaryNoiseOnePct[unit]):k==2?density(primaryNoiseMatched[unit]):density(xlogicNoise[unit>=2?1:0]);};
            double result=0.;
            for(int k=0;k<4;++k){if(weights[k]==1.)return n(k);if(weights[k]>0.)result+=weights[k]*n(k);}
            return result;
        }else return nvca;
    }
    static constexpr double peak=8.7067;
    static constexpr double drive2=5000./5047.,drive4=15000./15047.;
    void tick(double& l,double& r,const Parameters& p){
        const double x[2]={l*peak,r*peak};
        if constexpr(Mismatch==3){updateHPF(p.sidechainHPF);updateVoicing(p.vcaSpecimen);}
        const double xWeight=Mismatch==3?weights[3]:0.;
        double reference[2]{};
        if constexpr(Mismatch==3){
            const double target=clamp(p.blend,0.,1.);
            // Ten millisecond bounded ramp, exact endpoints.
            if(priming)blendWet=target;
            else blendWet+=clamp(target-blendWet,-dt/.01,dt/.01);
            for(int j=0;j<2;++j)reference[j]=dryReference(c[j],x[j],xWeight);
        }
        const int ratio=std::clamp(p.ratio,0,3),rr=std::clamp(p.release,0,4);
        const double attack=attack_ohms[std::clamp(p.attack,0,5)];
        if(rr!=last){double s=rel.voltage();rel=ReleaseNetwork(rr);if constexpr(Mismatch==3)rel.configure(dt*.5,rr);rel.initial(s);last=rr;}
        mk+=(clamp(p.makeup,0.,15.)-mk)*std::min(1.,dt/.003);
        thr+=(clamp(p.threshold+26.,-15.,15.)-thr)*std::min(1.,dt/.003);
        const double thW=-12.*(10000./17800.)*(thr/15.);
        // D2/R16/D3 makeup reference and loaded pot, retaining supply voltage dependence.
        double wiper=mk/15.,mkR=25000.*wiper*(1-wiper);
        double gPot=1./25000.+wiper*wiper/(620000.+mkR);
        double iz=(supply.p18-.65-12.)/4700.-12.*gPot;
        double zener=12.+.05*std::log(std::max(1.e-6,iz)/.001);
        double mkPot=zener*wiper;
        if constexpr(Mismatch==3){
            controls.tick(rel.voltage(),thr,mkPot,mkR,supply.p18,supply.n18);
            sideEC=clamp(controls.sidePin(),cmin,cmax);
            mainEC=clamp(controls.mainPin(),cmin,cmax);
        }else{
            const double ctrlTarget=clamp(cvDivider*(rel.voltage()-100000./360000.*thW)+.001153,cmin,cmax);
            sideEC+=(ctrlTarget-sideEC)*dt/(dt+100.*100e-9);
        }
        double pLoad=.012,nLoad=.012,drive=0,vcP=0,vcN=0;
        if constexpr(Mismatch==3){
            // Incremental load at actual control output and meter nodes.
            for(double q:{controls.mainCurrent(),controls.sideCurrent(),controls.meterCurrent()}){
                pLoad+=std::max(0.,q);nLoad+=std::max(0.,-q);
            }
        }
        for(int j=0;j<2;++j){
            auto& s=c[j];
            // Johnson/amp input voltage equivalent referred to the physical
            // summing-current nodes; common rail ripple reaches the input
            // through nominal finite PSRR. No arbitrary output noise mix.
            double noise=p.noise?s.rng.sample():0.;
            double hum=(supply.p18+supply.n18)*.0001+(p.noise?2e-6*supply.sine:0.);
            double hum3=0,hum5=0;
            if constexpr(Mismatch==3){
                // independently measured vendor macro AC rail-to-output
                // transfer at 120Hz; use its low frequency coefficient.
                // Ground contribution remains a separate provisional estimate.
                double rp=supply.p18-17.88,rn=supply.n18+17.88;
                hum=-2.60325e-5*rp-2.60024e-5*rn;
                hum3=-7.94122e-6*rp-7.92622e-6*rn;
                hum5=1.59069e-5*rp+1.58739e-5*rn;
            }
            double vInput=x[j];
            if constexpr(Mismatch==3)if(p.noise)vInput+=2e-6*supply.sine;
            // Optional 82E26 mix-amplifier boundary. Its normalized linear
            // response from the separate transistor/NE5534 SPICE AC test
            // is approximately HP 2.4Hz, LP 106kHz, gain 15849/16000.
            // The mix bus source is an equivalent current; individual
            // console channel modules and mix-bus wiring are not modeled.
            if(p.mix){
                double m=vInput-s.mixLF.low(vInput,dt,1/(2*3.141592653589793*2.4));
                vInput=s.mixHF.low(m,dt,1/(2*3.141592653589793*106000.))*(15849./16000.);
            }
            double i2=capCurrent(s.in,s.cleanIn,xWeight,drive2*vInput-s.t2.vn,30100+47.*drive2,dt);
            // Representative parasitic between other card post trace and T2 summing
            // node. Coupling current follows the voltage difference/charge;
            // a causal one-internal-step approximation of mutual C.
            if constexpr(Mismatch==3)i2+=.015e-12*((traceV[1-j]-tracePrev[1-j]))/dt;
            LoadPort load2{};
            if constexpr(Mismatch==3){
                load2=capLoad(s.aCouple,s.cleanA,xWeight,s.a.vin,15000.,dt);
                load2.g+=1/94000.;load2.h-=s.d.vin/94000.;
            }
            double v2=s.t2.step(i2+noise*nv2,dt,supply.p18,supply.n18,hum,0.,load2);
            double iD=(v2-s.d.vin)/94000.;
            double d=s.d.step(iD+(p.noise && Mismatch==3?s.rng.sample()*nvdIn:0.),sideEC,dt,supply.p15,supply.n15,s.t5.vn,weights)+(p.noise?vcaNoise(j+2,sideEC)*s.rng.sample():0.);
            LoadPort load5{};
            if constexpr(Mismatch==3)load5=s.detectorCouple.load(hpfWeights,xWeight,s.detector.inputOffset,10000.,dt);
            double v5=s.t5.step(d+(p.noise?s.rng.sample()*nv5:0.),dt,supply.p18,supply.n18,hum5,0.,load5);
            if constexpr(Mismatch==3){
                double off=s.detector.inputOffset;
                double rectV=s.detectorCouple.current(hpfWeights,xWeight,v5-off,10000.,dt)*10000.+off;
                s.drive=s.detector.tick(rectV,ratio,supply.p18,supply.n18,dt);
            }else{
                double rectV=s.detectorCouple.current(hpfWeights,xWeight,v5,10000.,dt)*10000.;
                double rect=std::abs(rectV);
                double pole=1./(2*3.14159265358979323846*750000.);
                s.drive=ratioDrive(s.rect.low(rect,dt,pole),ratio);
                drive=std::max(drive,s.drive);
            }
            // Main path VCA input coupling and finite input terminal voltage.
            double ia=capCurrent(s.aCouple,s.cleanA,xWeight,v2-s.a.vin,15000.,dt);
            double oa=s.a.step(ia+(p.noise && Mismatch==3?s.rng.sample()*nvaIn:0.),mainEC,dt,supply.p15,supply.n15,s.t3.vn,weights)+(p.noise?vcaNoise(j,mainEC)*s.rng.sample():0.);
            LoadPort load3{};
            if constexpr(Mismatch==3){
                load3=capLoad(s.out,s.cleanOut,xWeight,s.t4.vn,30100+47.*drive4,dt);
                load3.g=1./15047.+drive4*drive4*load3.g;
                load3.h*=drive4;
            }
            double v3=s.t3.step(oa+(p.noise?s.rng.sample()*nv3:0.),dt,supply.p18,supply.n18,hum3,0.,load3);
            double i4=capCurrent(s.out,s.cleanOut,xWeight,drive4*v3-s.t4.vn,30100+47.*drive4,dt);
            double v4=s.t4.step(i4+(p.noise?s.rng.sample()*nv4:0.),dt,supply.p18,supply.n18,hum);
            (j==0?l:r)=v4*(10000./10010.)/peak;
            double loads[]={v2/13000.,v3/10000.,v4/10010.,v5/10000.};
            for(double q:loads){pLoad+=std::max(0.,q);nLoad+=std::max(0.,-q);}
            if constexpr(Mismatch==3){vcP+=s.a.drawP+s.d.drawP;vcN+=s.a.drawN+s.d.drawN;}
        }
        if constexpr(Mismatch==3){
            // Shared output return (estimated 20mOhm + 50nH, NOT measured
            // SSL layout). Both actual 10k output loads participate in
            // one implicit BE KCL solution, rather than adding a stereo mix.
            tracePrev=traceV;traceV={c[0].t4.y,c[1].t4.y};
            constexpr double load=10010.,R=.02,L=50e-9;
            double z=R+L/dt;
            double g=(-z*(traceV[0]+traceV[1])/load+L/dt*groundI)/(1+2*z/load);
            groundI=(traceV[0]+traceV[1]+2*g)/load;
            l+=g*(10000./load)/peak;r+=g*(10000./load)/peak;
        }
        bool charging=!priming;
#ifdef E26_TEST_FIXED_CONTROL
        charging=charging&&!p.holdControl;
#endif
        double cv=0.;
        if constexpr(Mismatch==3){
            // Detector/timing section runs at 8x; solve both diode-link
            // and dielectric companion systems at each true half step.
            for(int sub=0;sub<2;++sub){
                double h=dt*.5;
                auto port=rel.companion(h,Mode==1);
                double i=-port.e/(timing_shunt_ohms+port.z);
                if(charging){
                    auto bus=detectorBus(sub?c[0].drive:c[0].detector.midDriver,
                         sub?c[1].drive:c[1].detector.midDriver,port,attack,controls.inputBias(rel.voltage()));
                    i=bus.current;
                    nLoad+=.5*std::max(0.,bus.diodeSum);
                }
                cv=rel.commit(i,h,Mode==1);
            }
        }else{
            auto port=rel.companion(dt,Mode==1);
            double i=-port.e/(timing_shunt_ohms+port.z);
            if(charging){
                double freeV=port.e+port.z*i;
                if(drive>freeV){
                    double rd=clamp(.045/std::max(1e-8,(drive-freeV)/attack),15.,10000.);
                    double ra=attack+rd,g=1./ra+1./timing_shunt_ohms;
                    i=(drive/ra-g*port.e)/(1+g*port.z);
                }
            }
            cv=rel.commit(i,dt,Mode==1);
        }
        cv=clamp(cv,0.,14.);
        if constexpr(Mismatch!=3){
            double target=clamp(cvDivider*(cv-100000.*mkPot/(620000.+mkR))-.000678,cmin,cmax);
            mainEC+=(target-mainEC)*dt/(dt+100.*100e-9);
        }
        gr=cv*cvDivider*20.;
        if constexpr(Mismatch==3){
            supply.step(dt,pLoad,nLoad,p.noise,vcP,vcN);
            // Auxiliary FET after VCA and shared output return. No detector feedback.
            // Do not round-trip through volts when bypassed/zero blend.
            if((p.crushMode && p.crushBlend>0.) || crush.blend>0.){
                    double a=l*peak,b=r*peak;
                    crush.tick(a,b,p.crushMode,p.crushBlend,supply.p18,supply.n18,p.noise,priming);
                    if(crush.blend>0.){l=a/peak;r=b/peak;}
            }
            // Exact legacy wet output at 100%; never feed blend into detector.
            if(blendWet<=0.){l=reference[0];r=reference[1];}
            else if(blendWet<1.){l=reference[0]+(l-reference[0])*blendWet;r=reference[1]+(r-reference[1])*blendWet;}
        }else supply.step(dt,pLoad,nLoad,p.noise);
    }
public:
    static constexpr int substeps=Mode==2?4:2;
    static constexpr int latencySamples(){return Mode==2?90:60;}
    void reset(double rate){
        dt=1/(rate*substeps);bw=rate*substeps/2.;gr=thr=mk=mainEC=sideEC=0;
        weights={1.,0.,0.,0.};startWeights=weights;targetMode=0;transition=1.;
        hpfWeights={1.,0.,0.,0.};hpfStart=hpfWeights;hpfTarget=0;hpfTransition=1.;blendWet=1.;crush.setup(dt);
        c={};traceV={};tracePrev={};groundI=0.;for(int j=0;j<2;++j){c[j].a.unit=j;c[j].d.unit=j+2;if constexpr(Mismatch==3){configurePrimaryTIA(c[j].t2);configurePrimaryTIA(c[j].t3);configurePrimaryTIA(c[j].t4);configurePrimaryTIA(c[j].t5,true);
            auto& a=c[j];const auto ip=pairCharge(10e-6,inputPairScale[j],j?1:-1),op=pairCharge(10e-6,outputPairScale[j],j?-1:1);
            a.in.c=ip.c;a.in.a2=ip.a2;a.in.a3=ip.a3;a.out.c=op.c;a.out.a2=op.a2;a.out.a3=op.a3;
            a.aCouple.c*=c9Scale[j];a.detectorCouple.setup(j,dt);
            a.t2.cf*=c7Scale[j];a.t3.cf*=c10Scale[j];a.t4.cf*=c15Scale[j];a.t5.cf*=c17Scale[j];
            a.in.configure(0,dt);a.aCouple.configure(0,dt);
            a.out.configure(0,dt);a.detector.setup(dt);
            auto clean=[&](Cap& p,double cap,double esr){p=Cap{};p.c=cap;p.esr=esr;p.physical=true;p.da.configure(cap,2,dt);};
            clean(a.cleanIn,5e-6,.1);clean(a.cleanOut,5e-6,.1);clean(a.cleanA,2.2e-6,.2);
            auto linear=[](Cap& to,const Cap& from){to=from;to.a2=to.a3=0.;to.ta=false;};
            linear(a.dryIn,a.in);linear(a.dryA,a.aCouple);linear(a.dryOut,a.out);
            linear(a.dryCleanIn,a.cleanIn);linear(a.dryCleanA,a.cleanA);linear(a.dryCleanOut,a.cleanOut);
        }}c[1].rng.state=0x98f172b1;rel=ReleaseNetwork(4);if constexpr(Mismatch==3)rel.configure(dt*.5,4);last=4;supply={};if constexpr(Mismatch==3)controls.setup(dt);
        for(auto& f:up)f.setup();for(auto& f:down)f.setup();for(auto& f:up2)f.setup();for(auto& f:down2)f.setup();dry={};dryPos=0;
        nv2=std::hypot(johnson(30100,bw),4e-9*std::sqrt(bw))/30100;
        nv3=std::hypot(johnson(15000,bw)/15000,.6e-12*std::sqrt(bw));
        nv4=nv2;nv5=johnson(33000,bw)/33000;
        nvca=3e-10*std::sqrt(bw/20000.);
        if constexpr(Mismatch==3){
            sqrtBW=std::sqrt(bw);
            // Johnson noise from BOTH 30.1k feedback/input resistors and
            // the 10k/10k noninverting divider, with noise gain = 2.
            // 4 nV/sqrt(Hz), 0.6 pA/sqrt(Hz): NE5534 typical 1kHz.
            constexpr double kt4=4*1.380649e-23*298.15,en=4e-9,in=.6e-12;
            nv2=nv4=std::sqrt(bw*(kt4*2/30100.+4*(kt4*5000+en*en+in*in*5000*5000)/(30100.*30100.)+in*in));
            nv3=std::sqrt(bw*(kt4/15000.+(kt4*470+en*en+in*in*470*470)/(15000.*15000.)+in*in));
            // TL081 typical midband voltage noise 18 nV/sqrt(Hz);
            // detector input JFET current noise is small relative to R32.
            nv5=std::sqrt(bw*(kt4/33000.+(kt4*470+18e-9*18e-9)/(33000.*33000.)));
            nvaIn=std::sqrt(bw*kt4/15000.);
            nvdIn=std::sqrt(bw*kt4/94000.);
        }
    }
    // Power-on DC settling outside the audio callback. Keep the timing
    // capacitor discharged while analog coupling nodes reach bias.
    void prime(const Parameters& params){
        if constexpr(Mismatch){
            auto p=params;p.noise=false;priming=true;
            thr=clamp(p.threshold+26.,-15.,15.);mk=clamp(p.makeup,0.,15.);
            for(int i=0;i<int(.5/dt);++i){double l=0,r=0;tick(l,r,p);}
            priming=false;
        }
    }
    double reduction()const{return gr;}
#ifdef E26_TEST_COMPONENTS
    const CrushStage& crushForTest()const{return crush;}
#endif
#ifdef E26_TEST_COMPONENTS
    // Diagnostics, excluded from normal plugin builds.
    std::array<double,10> componentVoltages() const{
        const auto& s=c[0];
        return {s.in.v,s.aCouple.v,s.detectorCouple.b[hpfTarget].vintage.v,s.out.v,s.t2.y,s.t3.y,s.t4.y,s.t5.y,
                rel.capacitor_voltage(0),last==4?rel.capacitor_voltage(1):0.};
    }
    std::array<double,6> detectorVoltagesForTest() const{
        return {c[0].detector.rect,c[1].detector.rect,
                c[0].drive,c[1].drive,rel.voltage(),sideEC};
    }
    void linearizeSignalCapsForTest(){
        for(auto& ch:c){for(auto* cap:{&ch.in,&ch.aCouple,&ch.out}){cap->a2=0;cap->a3=0;cap->ta=false;}for(auto& b:ch.detectorCouple.b){b.vintage.a2=0;b.vintage.a3=0;b.vintage.ta=false;}}
    }
#endif
    void process(float& l,float& r,const Parameters& p){
        double a=l,b=r,dL=l,dR=r;
        dL=dry[0][dryPos];dR=dry[1][dryPos];dry[0][dryPos]=l;dry[1][dryPos]=r;
        if(++dryPos==latencySamples())dryPos=0;
        for(int i=0;i<2;++i){
            double aa=up[0].tick(i==0?2*l:0),bb=up[1].tick(i==0?2*r:0);
            if constexpr(Mode==2){
                double decA=0,decB=0;
                for(int j=0;j<2;++j){
                    double u=up2[0].tick(j==0?2*aa:0),v=up2[1].tick(j==0?2*bb:0);
                    tick(u,v,p);
                    double da=down2[0].tick(u),dbb=down2[1].tick(v);
                    if(j==0){decA=da;decB=dbb;}
                }
                aa=decA;bb=decB;
            }else tick(aa,bb,p);
            double da=down[0].tick(aa),dbb=down[1].tick(bb);
            if(i==0){a=da;b=dbb;}
        }
        l=float(p.bypass?dL:a);r=float(p.bypass?dR:b);
    }
};
}
