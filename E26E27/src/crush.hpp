#pragma once
// Included inside e26e27, after the shared film-cap companion definitions.
// Original auxiliary VCR circuit, not a reconstruction of Smart C2.
// All signals in physical volts, all state preallocated, no output waveshaper.
struct CrushFilmRC {
    Cap cap{};double r=10000.;
    void setup(double c,double resistance,double dt){cap=mkpSidechainCap(c,dt);r=resistance;}
    double low(double x,double dt){auto p=filmPort(cap,dt);double i=(x-p.e)/(r+p.z);commitFilm(cap,p,i);return x-r*i;}
    double high(double x,double dt){return x-low(x,dt);}
};
// Reduced TL081 macro: finite DC gain, dominant closed-loop pole, output
// resistance under feedback, current and swing limits, slew rate. FOH
// integration evaluates the fast pole without a stiff explicit step.
// Parameters shared with configurePrimaryTIA; support stages are new loads.
struct CrushAmp {
    double y=0,prev=0,e=0,b=1,f=1,g=1,slew=0,limit=0;
    void setup(double dt,double noiseGain=1.,double load=10000.){
        double tau=noiseGain/(2*3.14159265358979323846*3.446e6);
        e=std::exp(-dt/tau);b=1-e;f=1-tau/dt*b;
        double loop=114320./noiseGain;
        g=(loop/(1+loop))*load/(load+150./(1+loop));
        slew=13e6*dt;limit=.025*load;y=prev=0.;
    }
    double tick(double target,double p,double n){
        target*=g;double next=e*y+b*prev+f*(target-prev);prev=target;
        y=clamp(y+clamp(next-y,-slew,slew),std::max(n+1.18,-limit),std::min(p-1.18,limit));
        return y;
    }
};
struct CrushJunction {
    // Reverse-bias depletion charge; continuous forward extension above FC.
    static void depletion(double v,double c0,double pb,double& q,double& c){
        if(v<.5*pb){double s=std::sqrt(1-v/pb);q=2*c0*v/(1+s);c=c0/s;}
        else{constexpr double root=.7071067811865475244;double t=v-.5*pb;
            q=2*c0*pb*(1-root)+c0/root*(t+t*t/(2*pb));c=c0/root*(1+t/pb);}
    }
};
// InterFET CTC-023 2N5457 NJF SPICE model, including reverse operation.
// VTO=-1.25, BETA=1.04m, LAMBDA=.0308, CGD=CGS=3.58p, PB=3.99, IS=95.6f.
// Implicit drain/gate KCL; gate stopper, channel, junction conduction and
// BE junction charge all participate in the solve. Gate cap has a <100ns
// time constant; BE is intentionally used for this stiff local subnetwork.
struct CrushFet {
    double vto=-1.25,beta=.00104,d=0,g=-1.27,qgs=0,qgd=0,residual=0,prevDrive=0;
    unsigned failures=0;
    void setup(double mismatch=0.){
        *this={};vto=-1.25*(1+mismatch);beta=.00104*(1-mismatch);
        g=vto-.02;double c;CrushJunction::depletion(g,3.58e-12,3.99,qgs,c);qgd=qgs;
    }
    static void junction(double v,double last,double dt,double& i,double& slope,double& q){
        double c;CrushJunction::depletion(v,3.58e-12,3.99,q,c);
        constexpr double is=95.6e-15,vt=.0258649;
        double z=v<-.6?0.:std::exp(clamp(v/vt,-40.,35.));
        i=is*(z-1)+(q-last)/dt+1e-12*v;slope=is*z/vt+c/dt+1e-12;
    }
    void channel(double d0,double g0,double& i,double& id,double& ig)const{
        const bool reverse=d0<0.;const double v=std::abs(d0),u=g0-(reverse?d0:0.)-vto;
        if(u<=0.){i=id=ig=0.;return;}
        const double a=1+.0308*v;
        double j,jd,jg;
        if(v<u){j=beta*a*(2*u-v)*v;jd=beta*(.0308*(2*u-v)*v+a*2*(u-v));jg=2*beta*a*v;}
        else{j=beta*a*u*u;jd=beta*.0308*u*u;jg=2*beta*a*u;}
        if(reverse){i=-j;id=jd+jg;ig=-jg;}else{i=j;id=jd;ig=jg;}
    }
    double tick(double drive,double cv,double feedback,double dt,double rs=1000.,double rg=10000.){
        // Individual gate DC trim tracks specimen VTO/beta; feedback ratio
        // is unchanged. At small drain voltage this matches conductance.
        cv=vto+(cv+1.25)*(.00104/beta);
        double x=clamp(d+(drive-prevDrive)*.65,-12.,12.),y=cv+feedback*x;
        y=std::min(y,std::min(.55,x+.55));prevDrive=drive;
        double q1=0,q2=0,err=0;
        const double irs=1/rs,irg=1/rg;
        for(int k=0;k<10;++k){
            double i,id,ig,a,ap,b,bp;
            channel(x,y,i,id,ig);junction(y,qgs,dt,a,ap,q1);junction(y-x,qgd,dt,b,bp,q2);
            const double f1=(x-drive)*irs+i-b,f2=(y-cv-feedback*x)*irg+a+b;
            err=std::max(std::abs(f1),std::abs(f2));
            if(err<2e-11)break;
            const double A=irs+id+bp,B=ig-bp,C=-feedback*irg-bp,D=irg+ap+bp,det=A*D-B*C;
            if(!(std::abs(det)>1e-18))break;
            double dx=(-f1*D+B*f2)/det,dy=(C*f1-A*f2)/det;
            // p-n forward limit prevents an exponential overflow on overload.
            double scale=std::min(1.,2./std::max(2.,std::abs(dx)));
            if(y>.25&&dy>0)scale=std::min(scale,.10/dy);
            if(y-x>.25&&dy-dx>0)scale=std::min(scale,.10/(dy-dx));
            x+=scale*dx;y+=scale*dy;y=std::min(y,std::min(.68,x+.68));
        }
        residual=err;if(err>1e-7)++failures;
        double cc;CrushJunction::depletion(y,3.58e-12,3.99,qgs,cc);CrushJunction::depletion(y-x,3.58e-12,3.99,qgd,cc);
        d=x;g=y;return d;
    }
};
// Stereo diode-OR: each full-wave precision rectifier has a finite
// buffer, then two physical 1N4148s drive one 3.3k attack resistor.
// Active feedback compensates the diode forward drop; the two junction
// currents and storage charges solve at the common link, not a max-only
// ideal switch. Shared 100n MKP and 1M release.
struct CrushDetector {
    Cap cap{};CrushAmp comp[2]{};double q[2]{},env=0,cv=-1.27;
    void setup(double dt){
        *this={};cap=mkpSidechainCap(100e-9,dt);for(auto& a:comp)a.setup(dt,1.,10000.);
    }
    static void junction(double v,double last,double dt,double& i,double& slope,double& charge){
        constexpr double c0=4e-12,pb=.7,tt=4e-9;
        double c;CrushJunction::depletion(v,c0,pb,charge,c);
        const double ex=v<-.8?0.:std::exp(clamp(v/detectorNvt,-40.,25.));
        double dc=detectorIs*(ex-1),gd=detectorIs*ex/detectorNvt;
        charge+=tt*dc;i=dc+(charge-last)/dt;slope=gd+(c+tt*gd)/dt;
    }
    double tick(double l,double r,double dt,double p,double n){
        auto port=filmPort(cap,dt);constexpr double release=1e6,R=3300.+detectorRs;
        double den=1+port.z/release,e=port.e/den,z=port.z/den,Rt=R+z;
        double mx=std::max(l,r),diff=std::abs(l-r),w=std::exp(-diff/detectorNvt);
        double wanted=std::max(0.,(mx-e)/Rt);
        // Feedback across the physical forward junction, including current
        // division when equal; no threshold loss assumed for a precision peak.
        double vf=detectorNvt*std::log1p(wanted/(detectorIs*(1+w)));
        double a=comp[0].tick(l+vf,p,n),b=comp[1].tick(r+vf,p,n);
        mx=std::max(a,b);diff=std::abs(a-b);w=std::exp(-diff/detectorNvt);
        double s=mx+detectorNvt*std::log1p(w);
        double i=detectorNvt/Rt*lambertWLog(std::log(Rt*detectorIs/detectorNvt)+(s-e+2*Rt*detectorIs)/detectorNvt)-2*detectorIs;
        // Implicit link voltage including both depletion/diffusion charges.
        for(int k=0;k<3;++k){
            double ia,ib,ga,gb,qa,qb;
            junction(a-e-Rt*i,q[0],dt,ia,ga,qa);junction(b-e-Rt*i,q[1],dt,ib,gb,qb);
            double delta=(ia+ib-i)/(1+Rt*(ga+gb));i+=delta;
            if(std::abs(delta)<1e-12)break;
        }
        double ia,ib,ga,gb;
        junction(a-e-Rt*i,q[0],dt,ia,ga,q[0]);junction(b-e-Rt*i,q[1],dt,ib,gb,q[1]);
        env=e+z*i;commitFilm(cap,port,i-env/release);
        cv=clamp(-1.27+.1425*std::max(env-.1,0.),-1.27,-.771515613);
        return cv;
    }
};
struct CrushChannel {
    CrushFilmRC hp1,hp2,sc,pre,de,tilt;
    CrushAmp a1,a2,det,driveAmp,residualAmp,out;
    CrushFet fet{};double rs=1000.,rg=10000.,fbOffset=0.,band=0,driver=0,drain=0;
    uint32_t rng=0x23451234u;double noiseV=0.;
    void setup(double dt,int ch,double tolerance=1.){
        *this={};
        // Pair selected then DC-trimmed. Assumed matched specimen spread:
        // VTO, beta +/-0.25%; 0.5% pair-selected MKP, 0.05% resistors;
        // gate ratio matched to 0.01 percentage point. Not hardware data.
        double m=(ch?1.:-1.)*tolerance,cs=1+.0025*m,rr=1+.00025*m;
        hp1.setup(120e-9*cs,10000.*rr,dt);hp2.setup(120e-9/cs,10000./rr,dt);
        sc.setup(82e-9*cs,10000.*rr,dt);pre.setup(18e-9*cs,5000.*rr,dt);
        de.setup(9e-9*cs,20000.*rr,dt);tilt.setup(33e-9/cs,2200.*10000./12200.*rr,dt);
        rs=1000.*rr;rg=10000./rr;fbOffset=.00005*m;fet.setup(.0025*m);
        a1.setup(dt);a2.setup(dt);det.setup(dt,1.);driveAmp.setup(dt,2.,1000.);
        residualAmp.setup(dt,2.);out.setup(dt,1.22);
        rng+=uint32_t(ch)*0x32651423u;
        // Equivalent Johnson and TL081 input noise, independent per channel.
        // Referred to the actual FET divider driver; no output noise injection.
        noiseV=std::sqrt((4*1.380649e-23*298.15*11000+3*18e-9*18e-9)/(2*dt))*.26;
    }
    double sense(double x,double dt,double p,double n,bool noise){
        band=a2.tick(hp2.high(a1.tick(hp1.high(x,dt),p,n),dt),p,n);
        double rect=det.tick(std::abs(sc.high(band,dt)),p,n);
        driver=driveAmp.tick(.26*(2*band-pre.low(band,dt)),p,n);
        if(noise){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;driver+=(double(rng)*2.3283064365386963e-10-.5)*3.4641016151377544*noiseV;}
        return std::max(0.,rect);
    }
    double finish(double x,double cv,double fb,double dt,double p,double n){
        drain=fet.tick(driver,cv,fb+fbOffset,dt,rs,rg);
        double residual=(drain-driver)/.26;
        double sum=x+residualAmp.tick(.5*(residual+de.low(residual,dt)),p,n);
        return out.tick(1.22*sum-.22*tilt.low(sum,dt),p,n);
    }
};
struct CrushStage {
    CrushChannel ch[2]{};CrushDetector detector{};double dt=1./176400.,blend=0,fb=.48,matching=1.;
    bool running=false;
    static double feedback(int mode){return mode==1?.46:mode==3?.49:.48;}
    void setup(double h,double tolerance=1.){dt=h;blend=0;fb=.48;matching=tolerance;running=false;detector.setup(h);for(int j=0;j<2;++j)ch[j].setup(h,j,tolerance);}
    void tick(double& l,double& r,int mode,double targetBlend,double p,double n,bool noise,bool prime=false){
        const double target=mode?clamp(targetBlend,0.,1.):0.,step=dt/.01;
        if(prime){blend=target;fb=feedback(mode);}
        else{blend+=clamp(target-blend,-step,step);if(mode)fb+=clamp(feedback(mode)-fb,-.03*step,.03*step);}
        if(blend<=0.&&target<=0.){running=false;return;}
        if(!running){
            // Reinitialize stale charge on a cold re-enable; fade the branch
            // over 10ms, much longer than attack and audio HPF time constants.
            // Release state is never changed while the branch is audible.
            detector.setup(dt);for(int j=0;j<2;++j)ch[j].setup(dt,j,matching);
            running=true;
        }
        double a=ch[0].sense(l,dt,p,n,noise),b=ch[1].sense(r,dt,p,n,noise);
        double cv=detector.tick(a,b,dt,p,n);
        double x=ch[0].finish(l,cv,fb,dt,p,n),y=ch[1].finish(r,cv,fb,dt,p,n);
        if(blend>=1.){l=x;r=y;}else if(blend>0.){l+=blend*(x-l);r+=blend*(y-r);}
    }
};
