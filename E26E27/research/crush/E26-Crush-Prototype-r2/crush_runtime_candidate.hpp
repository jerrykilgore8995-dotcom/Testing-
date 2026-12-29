#pragma once
// Research candidate only. Loaded DC lookup derived by ngspice; cap charge
// not included. Real-time integration requires verification of residuals,
// physical detector/amps/noise and actual decimation.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <vector>
#include <stdexcept>
namespace crush_r2 {
struct CellTable {
    uint32_t nx{},nc{};double x0{},dx{},c0{},dc{};
    std::vector<float> cells;
    void load(const char* path){
        std::ifstream f(path,std::ios::binary);
        auto read=[&](auto& v){f.read(reinterpret_cast<char*>(&v),sizeof(v));};
        read(nx);read(nc);read(x0);read(dx);read(c0);read(dc);
        if(!f||nx!=1281||nc!=103||x0!=-10.||dx!=.015625||c0!=-1.275||dc!=.005)throw std::runtime_error("unexpected Crush table");
        cells.resize(size_t(nx)*nc*3);f.read(reinterpret_cast<char*>(cells.data()),cells.size()*sizeof(float));
        if(!f)throw std::runtime_error("truncated Crush table");
    }
    static double cubic(double a,double b,double c,double d,double t){
        return b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));
    }
    double value(int mode,double x,double cv) const {
        const double u=std::clamp((x-x0)/dx,0.,double(nx-1)),v=std::clamp((cv-c0)/dc,0.,double(nc-1));
        const int j=std::min(int(u),int(nx)-2),k=std::min(int(v),int(nc)-2);
        const double a=u-j,b=v-k;
        const float* base=cells.data()+size_t(mode-1)*nx*nc;
        auto row=[&](int r){const float* p=base+size_t(std::clamp(r,0,int(nc)-1))*nx;
            auto at=[&](int i){return p[std::clamp(i,0,int(nx)-1)];};
            return cubic(at(j-1),at(j),at(j+1),at(j+2),a);
        };
        return cubic(row(k-1),row(k),row(k+1),row(k+2),b);
    }
};
struct Pole {
    double y=0.,prev=0.,a=0.;
    void setup(double rate,double tau){y=prev=0.;a=1./(1.+2.*rate*tau);}
    double low(double x){y=(1.-2.*a)*y+a*(x+prev);prev=x;return y;}
    double high(double x){return x-low(x);}
};
struct Channel {
    Pole hp1,hp2,sc,pre,de,tilt;
    void setup(double rate){
        hp1.setup(rate,10000.*120e-9);hp2.setup(rate,10000.*120e-9);sc.setup(rate,10000.*82e-9);
        pre.setup(rate,5000.*18e-9);de.setup(rate,20000.*9e-9);
        tilt.setup(rate,(2200.*10000./12200.)*33e-9);
    }
    double band(double x){return hp2.high(hp1.high(x));}
    double drive(double b){return .26*(2.*b-pre.low(b));}
    double finish(double x,double d,double driven){
        const double residual=(d-driven)/.26;
        const double sum=x+.5*(residual+de.low(residual));
        return 1.22*sum-.22*tilt.low(sum);
    }
};
struct Stage {
    const CellTable& table;
    std::array<Channel,2> c{};
    double env{},lastI{},k{},rate{},blend{},trim=2.;
    explicit Stage(const CellTable& t):table(t){}
    void reset(double fs,int initialMode=2,double initialBlend=0.){
        rate=fs;k=2.*100e-9*fs;env=lastI=0.;blend=initialBlend;trim=initialMode;
        for(auto& ch:c)ch.setup(fs);
    }
    double detector(double rect){
        constexpr double release=1./1e6,attack=1./3310.;
        const double rhs=k*env+lastI;
        double next=rhs/(k+release);
        if(rect>next)next=(rhs+attack*rect)/(k+release+attack);
        next=std::max(0.,next);lastI=k*(next-env)-lastI;env=next;
        return std::clamp(-1.27+.1425*std::max(env-.1,0.),-1.27,-.771515613);
    }
    // dt = existing internal 4x sample interval; input/output actual volts.
    // Independent stereo channels and a shared max-rectifier envelope.
    // Analog switch trim and wet mix slew in 10ms. Mode 0 is hard off
    // at the completed fade; mode changes preserve all physical states.
    void tick(double& l,double& r,int mode,double targetBlend){
        double x[2]={l,r},b[2]{},dr[2]{};
        const double target=mode==0?0.:std::clamp(targetBlend,0.,1.);
        double step=1./(rate*.01);
        blend+=std::clamp(target-blend,-step,step);
        if(mode!=0)trim+=std::clamp(double(std::clamp(mode,1,3))-trim,-2.*step,2.*step);
        double rect=0.;
        for(int j=0;j<2;++j){b[j]=c[j].band(x[j]);rect=std::max(rect,std::abs(c[j].sc.high(b[j])));dr[j]=c[j].drive(b[j]);}
        const double cv=detector(rect);
        for(int j=0;j<2;++j){
            int m=std::clamp(int(trim),1,3);
            double d=table.value(m,dr[j],cv);
            if(m<3 && trim>m)d+=(trim-m)*(table.value(m+1,dr[j],cv)-d);
            const double wet=c[j].finish(x[j],d,dr[j]);
            // Interpolate only if engaged; raw path gets exactly its old value.
            if(blend>=1.)(j==0?l:r)=wet;
            else if(blend>0.)(j==0?l:r)=x[j]+blend*(wet-x[j]);
        }
    }
};
}
