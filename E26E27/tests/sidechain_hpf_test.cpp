#include "../src/engine.hpp"
#include <cstdio>
#include <iostream>
#include <iomanip>
#include <cmath>
#include <cstdlib>
using namespace e26e27;
static void check(bool good,const char* msg){if(!good){std::cerr<<msg<<'\n';std::exit(1);}}
constexpr double pi=3.14159265358979323846,rate=44100.,dt=1./(4*rate),R=10000.;
static double corner(const Cap& a,const Cap& b,bool on){
    auto gain=[&](double f){return std::abs(R/(R+a.impedance(f)+(on?b.impedance(f):std::complex<double>{})));};
    double lo=.1,hi=1000.;for(int k=0;k<64;++k){double md=(lo+hi)*.5;if(gain(md)<1./std::sqrt(2.))lo=md;else hi=md;}return (lo+hi)*.5;
}
static double db20(double x){return 20*std::log10(std::max(1e-30,x));}
struct Tone {double gain,thd;};
static Tone tone(Cap a,Cap b,bool on,double f,double amp){
    // Coherent 0.5s window after 0.5s settling, exact nonlinear charge
    // companion and series film at actual 4x44.1k; resistor voltage.
    double ar[21]{},ai[21]{};const int N=int(.5/dt);
    for(int n=0;n<2*N;++n){
        double angle=2*pi*f*n*dt,src=amp*std::sin(angle);
        double y=R*detectorSeriesCurrent(a,b,on,src,R,dt);
        if(n>=N) {
            double c=std::cos(angle),s=std::sin(angle),cr=c,si=s;
            for(int k=1;k<=20;++k){ar[k]+=y*cr;ai[k]+=y*si;double re=cr*c-si*s;si=si*c+cr*s;cr=re;}
        }
    }
    double fund=std::hypot(ar[1],ai[1]),dist=0.;
    for(int k=2;k<=20;++k)dist+=ar[k]*ar[k]+ai[k]*ai[k];
    return {db20(2*fund/(N*amp)),100*std::sqrt(dist)/fund};
}
static double engineGR(int mode,int hp,int hz){
    Engine<2,3> e;Parameters p;p.threshold=-28;p.attack=4;p.release=4;p.ratio=1;p.noise=false;p.vcaSpecimen=mode;p.sidechainHPF=hp;
    e.reset(rate);e.prime(p);double sum=0;
    for(int n=0;n<44100;++n){
        float l=.34f*float(std::sin(2*pi*hz*n/rate)),r=l;e.process(l,r,p);
        check(std::isfinite(l)&&std::isfinite(r)&&std::isfinite(e.reduction()),"Nonfinite dynamic output");
        if(n>=33075)sum+=e.reduction();
    }
    return sum/11025.;
}
int main(){
    std::cout<<std::setprecision(9);
    std::cout<<"FILM,cap_nF,f_Hz,ESR_ohm,tan_delta,series_ESR_ohm\n";
    for(int k=1;k<4;++k){
        auto f=mkpSidechainCap(detectorHpfCaps[k],dt);
        for(double hz:{1000.,10000.}){
            auto z=f.impedance(hz);double loss=z.real()/-z.imag();
            check(loss<(hz==1000?.0005:.0008),"Film dissipation exceeds WIMA bound");
            std::cout<<"FILM,"<<f.c*1e9<<','<<hz<<','<<z.real()<<','<<loss<<','<<f.esr<<'\n';
        }
    }
    std::cout<<"CIRCUIT,mode,channel,hpf,corner_hz,corner_minus5pct_hz,corner_plus5pct_hz,gain_at_label_dB,gain_analytic_dB,THD100Hz_pct\n";
    for(int mode:{3,2,4})for(int ch=0;ch<2;++ch){
        DetectorCoupling d;d.setup(ch,dt);
        for(int k=0;k<4;++k){
            auto& t=d.b[k];const auto& a=mode==4?t.modern:t.vintage;const auto& b=mode==4?t.modernFilm:t.vintageFilm;
            double fc=corner(a,b,k!=0),lo=fc,hi=fc,labels[]{2.,60.,100.,150.};double hz=labels[k];
            if(k){lo=corner(a,mkpSidechainCap(b.c*.95,dt),true);hi=corner(a,mkpSidechainCap(b.c*1.05,dt),true);check(std::abs(fc/hz-1)<.035,"Nominal corner outside allowed tolerance");}
            else check(fc>2.1&&fc<2.6,"Original C18 corner changed");
            auto measured=tone(a,b,k!=0,hz,.01);auto analytic=db20(std::abs(R/(R+a.impedance(hz)+(k?b.impedance(hz):std::complex<double>{}))));
            check(std::abs(measured.gain-analytic)<.04,"Discrete nonlinear companion does not match passive AC network");
            auto th=tone(a,b,k!=0,100.,1.737);
            std::cout<<"CIRCUIT,"<<mode<<','<<ch<<','<<k<<','<<fc<<','<<lo<<','<<hi<<','<<measured.gain<<','<<analytic<<','<<th.thd<<'\n';
        }
    }
    std::cout<<"DYNAMIC,mode,hpf,GR_50Hz_dB,GR_1000Hz_dB\n";
    for(int mode:{3,2,4}){
        double previous=1e9,baseline=0.;
        for(int k=0;k<4;++k){double lo=engineGR(mode,k,50),hi=engineGR(mode,k,1000);
            if(k==0)baseline=hi;
            check(lo<previous,"Increasing HPF did not reduce bass-triggered GR");
            check(std::abs(hi-baseline)<.5,"HPF unexpectedly changed high-frequency compression");
            previous=lo;std::cout<<"DYNAMIC,"<<mode<<','<<k<<','<<lo<<','<<hi<<'\n';
        }
    }
    // Simultaneous rapid switching of HPF and voicing with active envelope.
    Engine<2,3> e;Parameters p;p.threshold=-28;p.attack=4;p.release=4;p.noise=false;
    e.reset(rate);e.prime(p);
    double maxStep=0,grStep=0,lastGR=0.;float last=0.;
    for(int n=0;n<44100;++n){
        if(n>=5000&&n<10000&&n%31==0){p.sidechainHPF=(n/31)%4;p.vcaSpecimen=(n/31)%3==0?3:(n/31)%3==1?2:4;}
        if(n==15000){p.sidechainHPF=3;p.vcaSpecimen=4;}
        if(n==25000){p.sidechainHPF=1;p.vcaSpecimen=2;}
        if(n==35000){p.sidechainHPF=0;p.vcaSpecimen=3;}
        float l=.22f*float(std::sin(2*pi*80*n/rate))+.16f*float(std::sin(2*pi*1000*n/rate)),r=l;
        e.process(l,r,p);
        check(std::isfinite(l)&&std::isfinite(r)&&std::isfinite(e.reduction()),"Nonfinite rapid switching");
        if(n>0){maxStep=std::max(maxStep,double(std::abs(l-last)));grStep=std::max(grStep,std::abs(e.reduction()-lastGR));}
        last=l;lastGR=e.reduction();
    }
    check(maxStep<.2&&grStep<.3,"HPF switch discontinuity");
    std::cout<<"SWITCH,max_sample_step,max_GR_step_dB\nSWITCH,"<<maxStep<<','<<grStep<<'\n';
    std::cerr<<"PASS: WIMA reference bounds, 24 circuit corners, coherent companion, dynamic bass rejection, rapid switching\n";
}
