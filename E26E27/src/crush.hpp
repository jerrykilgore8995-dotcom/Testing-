#pragma once
// Included inside e26e27, after the shared film-cap companion definitions.
// Original auxiliary VCR circuit, not a reconstruction of Smart C2.
// All signals in physical volts, all state preallocated, no output waveshaper.
struct CrushFilmRC {
    Cap cap{};double r=10000.,kC=0,z0=0,inv=0;
    void setup(double c,double resistance,double dt){
        cap=mkpSidechainCap(c,dt);r=resistance;kC=2*cap.c/dt;
        z0=1./(kC+cap.da.conductance());inv=1./(r+z0+cap.esr+cap.lossZ);
    }
    double low(double x,double /*dt*/){
        // Algebraic hoisting of the *same* linear film companion: preserve
        // all three dielectric-memory cells, leakage and series loss.
        double hist=kC*cap.v+cap.ic+cap.da.history();
        double lossH=cap.lossG*cap.lossV+cap.lossZ*cap.lossI;
        double i=(x-(hist*z0+lossH))*inv,w=(i+hist)*z0;
        cap.ic=kC*(w-cap.v)-cap.ic;cap.v=w;
        cap.da.commit(w);cap.lossV=lossH+cap.lossZ*i;cap.lossI=i;
        return x-r*i;
    }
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
    double previousCv=-1.27,previousFeedback=.48,dxDrive=.65,dyDrive=.312,dxBias=0.,dyBias=1.;
    void setup(double mismatch=0.){
        *this={};vto=-1.25*(1+mismatch);beta=.00104*(1-mismatch);
        g=vto-.02;previousCv=g;double c;CrushJunction::depletion(g,3.58e-12,3.99,qgs,c);qgd=qgs;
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
        // Jacobian predictor reuses the prior converged local operating point.
        // This reduces Newton work at the 16x host-rate cell interval.
        double dv=drive-prevDrive,dc=cv-previousCv+(feedback-previousFeedback)*d;
        double x=clamp(d+dv*dxDrive+dc*dxBias,-12.,12.),y=g+dv*dyDrive+dc*dyBias;
        y=std::min(y,std::min(.55,x+.55));prevDrive=drive;previousCv=cv;previousFeedback=feedback;
        double q1=0,q2=0,err=0;bool converged=false;
        const double irs=1/rs,irg=1/rg;
        for(int k=0;k<10;++k){
            double i,id,ig,a,ap,b,bp;
            channel(x,y,i,id,ig);junction(y,qgs,dt,a,ap,q1);junction(y-x,qgd,dt,b,bp,q2);
            const double f1=(x-drive)*irs+i-b,f2=(y-cv-feedback*x)*irg+a+b;
            err=std::max(std::abs(f1),std::abs(f2));
            if(err<2e-11){converged=true;break;}
            const double A=irs+id+bp,B=ig-bp,C=-feedback*irg-bp,D=irg+ap+bp,det=A*D-B*C;
            if(!(std::abs(det)>1e-18))break;
            const double invdet=1./det;
            dxDrive=D*irs*invdet;dyDrive=-C*irs*invdet;dxBias=-B*irg*invdet;dyBias=A*irg*invdet;
            double dx=(-f1*D+B*f2)*invdet,dy=(C*f1-A*f2)*invdet;
            // p-n forward limit prevents an exponential overflow on overload.
            double scale=std::min(1.,2./std::max(2.,std::abs(dx)));
            if(y>.25&&dy>0)scale=std::min(scale,.10/dy);
            if(y-x>.25&&dy-dx>0)scale=std::min(scale,.10/(dy-dx));
            x+=scale*dx;y+=scale*dy;y=std::min(y,std::min(.68,x+.68));
        }
        residual=err;if(err>1e-7)++failures;
        if(converged){qgs=q1;qgd=q2;}
        else{double cc;CrushJunction::depletion(y,3.58e-12,3.99,qgs,cc);CrushJunction::depletion(y-x,3.58e-12,3.99,qgd,cc);}
        d=x;g=y;return d;
    }
};
// Stereo diode-OR: each full-wave precision rectifier has a finite
// buffer, then two physical 1N4148s drive one 3.3k attack resistor.
// Active feedback compensates the diode forward drop; the two junction
// currents and storage charges solve at the common link, not a max-only
// ideal switch. Shared 100n MKP and 1M release.
struct CrushDetector {
    Cap cap{};CrushAmp comp[2]{};double storedCharge=0,env=0,cv=-1.27,invDen=0,z=0,Rt=0,invRt=0,logTerm=0;
    void setup(double dt){
        *this={};cap=mkpSidechainCap(100e-9,dt);for(auto& a:comp)a.setup(dt,1.,10000.);
        double zp=filmPort(cap,dt).z;invDen=1./(1+zp/1e6);z=zp*invDen;
        Rt=3300.+detectorRs+z;invRt=1./Rt;logTerm=std::log(Rt*detectorIs/detectorNvt);
    }
    static void junctionSum(double v,double delta,double weight,double last,double dt,double& i,double& slope,double& charge){
        // Identical diodes share the same link voltage. KCL needs only the
        // sum of junction currents/charges; evaluate both depletion charges
        // and one exponential for the common forward junction.
        constexpr double c0=4e-12,pb=.7,tt=4e-9;
        double c1,c2,q1,q2;CrushJunction::depletion(v,c0,pb,q1,c1);CrushJunction::depletion(v-delta,c0,pb,q2,c2);
        double high=v<-.8?0.:std::exp(clamp(v/detectorNvt,-40.,25.));
        double low=0.;
        if(v-delta>=-.8){
            // Preserve original numerical limits in saturation.
            low=(v/detectorNvt<=25.)?high*weight:std::exp(clamp((v-delta)/detectorNvt,-40.,25.));
        }
        double dc=detectorIs*(high+low-2.),gd=detectorIs*(high+low)/detectorNvt;
        charge=q1+q2+tt*dc;i=dc+(charge-last)/dt;slope=gd+(c1+c2+tt*gd)/dt;
    }
    double tick(double l,double r,double dt,double p,double n){
        auto port=filmPort(cap,dt);constexpr double release=1e6;
        double e=port.e*invDen;
        double mx=std::max(l,r),diff=std::abs(l-r),w=std::exp(-diff/detectorNvt);
        double wanted=std::max(0.,(mx-e)*invRt);
        // Feedback across the physical forward junction, including current
        // division when equal; no threshold loss assumed for a precision peak.
        double vf=wanted>0.?detectorNvt*std::log1p(wanted/(detectorIs*(1+w))):0.;
        double a=comp[0].tick(l+vf,p,n),b=comp[1].tick(r+vf,p,n);
        mx=std::max(a,b);diff=std::abs(a-b);w=std::exp(-diff/detectorNvt);
        double s=mx+detectorNvt*std::log1p(w);
        double i=detectorNvt*invRt*lambertWLog(logTerm+(s-e+2*Rt*detectorIs)/detectorNvt)-2*detectorIs;
        // Implicit link voltage including BOTH depletion/diffusion charges.
        // Sum of branch charges is the sufficient state of this common-link
        // circuit; the two physical depletion voltages are still evaluated.
        double charge=0,cur=0,slope=0;bool converged=false;
        for(int k=0;k<3;++k){
            junctionSum(mx-e-Rt*i,diff,w,storedCharge,dt,cur,slope,charge);
            double delta=(cur-i)/(1+Rt*slope);
            if(std::abs(delta)<1e-12){converged=true;break;}
            i+=delta;
        }
        if(!converged)junctionSum(mx-e-Rt*i,diff,w,storedCharge,dt,cur,slope,charge);
        storedCharge=charge;
        env=e+z*i;commitFilm(cap,port,i-env/release);
        cv=clamp(-1.27+.1425*std::max(env-.1,0.),-1.27,-.771515613);
        return cv;
    }
};
// Local numerical anti-alias layer, not an alternative FET model.
// 4x existing internal rate = 16x host. All four substeps use the full
// implicit 2N5457 KCL solve and actual junction charge. 8-tap causal
// fractional-delay interpolation (regularized least squares, unity DC).
// Minimum-phase FIR rejects images around the 4x core sampling multiples.
// Recombine the instantaneous small-signal conductance with the filtered
// *nonlinear difference*: subtraction/re-addition avoids delaying the
// main linear attenuation or the original VCA path. The high-frequency
// nonlinear difference has the intended finite filter phase response.
// Reproduce coefficients with tests/crush_aa_coefficients.py.
struct CrushFetAA {
    static constexpr int os=4, taps=21, nt=8;
    inline static constexpr double fir[taps]={ 0.0016221108720850779,0.0086824728748649601,0.02699266033271806,0.061136756459090356,0.10966452495742568,0.16190494034394431,0.20003465482653268,0.20695199648733045,0.17594046388131662,0.11573033974358581,0.046967686786370727,-0.0081885882242413079,-0.036727643061276641,-0.039288464201687225,-0.026482365907861773,-0.010975189645153616,-0.00065303540718830786,0.0029425857215518532,0.0025187858475145528,0.0010467177115755808,0.00017858960150206386 };
    inline static constexpr double interp[os][nt]={ {0.093544113349236901,1.1541600756981238,-0.34995566580047505,0.070031058351975761,0.11568432219797115,-0.13585435968353754,0.065142319516567099,-0.012751863629861955},{0.26647752429337307,1.1395616964647926,-0.62725954363067571,0.21781157413699392,0.11615941611556489,-0.19291558857736635,0.10076364153072172,-0.020598720333404239},{0.55549925698834135,0.80887826534763985,-0.59716022209297703,0.2583394270018361,0.06541046216933051,-0.1627005697678291,0.090932089286813705,-0.019198708933155697},{1,0,0,0,0,0,0,0} };
    double x[nt]{},q[2*taps]{},prevCv=-1.27,prevFb=.48;int pos=0;
    double run(CrushFet& fet,double drive,double midCv,double cv,double fb,double dt,double rs,double rg){
        for(int k=nt-1;k>0;--k)x[k]=x[k-1];x[0]=drive;
        double gain=0.;
        for(int i=0;i<os;++i){
            double v=0;for(int k=0;k<nt;++k)v+=interp[i][k]*x[k];
            double u=i<2?prevCv+(midCv-prevCv)*(i+1)/2.:midCv+(cv-midCv)*(i-1)/2.;
            double f=prevFb+(fb-prevFb)*(i+1)/os;
            gain=1./(1.+2*.00104*rs*std::max(u+1.25,0.));
            double d=fet.tick(v,u,f,dt/os,rs,rg);
            // Preserve instantaneous linear attenuation, low-pass only nonlinear
            // difference. No delay on the original audio signal.
            q[pos]=q[pos+taps]=d-gain*v;
            if(++pos==taps)pos=0;
        }
        prevCv=cv;prevFb=fb;
        double res=0;const double* p=q+pos+taps-1;
        for(int k=0;k<taps;++k)res+=fir[k]*p[-k];
        return gain*drive+res;
    }
};

struct CrushChannel {
    CrushFilmRC hp1,hp2,sc,pre,de,tilt;
    CrushAmp a1,a2,det,driveAmp,residualAmp,out;
    CrushFet fet{};CrushFetAA aa{};double rs=1000.,rg=10000.,fbOffset=0.,band=0,driver=0,drain=0;
    uint32_t rng=0x23451234u;double noiseV=0.,scHistory[CrushFetAA::nt]{};double scMid=0.,scNow=0.;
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
        a1.setup(dt);a2.setup(dt);det.setup(dt*.5,1.);driveAmp.setup(dt,2.,1000.);
        residualAmp.setup(dt,2.);out.setup(dt,1.22);
        rng+=uint32_t(ch)*0x32651423u;
        // Equivalent Johnson and TL081 input noise, independent per channel.
        // Referred to the actual FET divider driver; no output noise injection.
        noiseV=std::sqrt((4*1.380649e-23*298.15*11000+3*18e-9*18e-9)/(2*dt))*.26;
    }
    void sense(double x,double dt,double p,double n,bool noise){
        band=a2.tick(hp2.high(a1.tick(hp1.high(x,dt),p,n),dt),p,n);
        // Oversample the signed sidechain before the full-wave rectifier.
        // Otherwise its even-order products can already fold at 4x.
        scNow=sc.high(band,dt);
        for(int j=CrushFetAA::nt-1;j>0;--j)scHistory[j]=scHistory[j-1];scHistory[0]=scNow;
        scMid=0.;for(int j=0;j<CrushFetAA::nt;++j)scMid+=CrushFetAA::interp[1][j]*scHistory[j];
        driver=driveAmp.tick(.26*(2*band-pre.low(band,dt)),p,n);
        if(noise){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;driver+=(double(rng)*2.3283064365386963e-10-.5)*3.4641016151377544*noiseV;}
    }
    double rectify(bool mid,double p,double n){return std::max(0.,det.tick(std::abs(mid?scMid:scNow),p,n));}
    double finish(double x,double midCv,double cv,double fb,double dt,double p,double n){
        drain=aa.run(fet,driver,midCv,cv,fb+fbOffset,dt,rs,rg);
        double residual=(drain-driver)/.26;
        double sum=x+residualAmp.tick(.5*(residual+de.low(residual,dt)),p,n);
        return out.tick(1.22*sum-.22*tilt.low(sum,dt),p,n);
    }
};
struct CrushStage {
    CrushChannel ch[2]{};CrushDetector detector{};double dt=1./176400.,blend=0,fb=.48,matching=1.;
    bool running=false;
    static double feedback(int mode){return mode==1?.46:mode==3?.49:.48;}
    void setup(double h,double tolerance=1.){dt=h;blend=0;fb=.48;matching=tolerance;running=false;detector.setup(h*.5);for(int j=0;j<2;++j)ch[j].setup(h,j,tolerance);}
    void tick(double& l,double& r,int mode,double targetBlend,double p,double n,bool noise,bool prime=false){
        const double target=mode?clamp(targetBlend,0.,1.):0.,step=dt/.01;
        if(prime){blend=target;fb=feedback(mode);}
        else{blend+=clamp(target-blend,-step,step);if(mode)fb+=clamp(feedback(mode)-fb,-.03*step,.03*step);}
        if(blend<=0.&&target<=0.){running=false;return;}
        if(!running){
            // Reinitialize stale charge on a cold re-enable; fade the branch
            // over 10ms, much longer than attack and audio HPF time constants.
            // Release state is never changed while the branch is audible.
            detector.setup(dt*.5);for(int j=0;j<2;++j)ch[j].setup(dt,j,matching);
            running=true;
        }
        ch[0].sense(l,dt,p,n,noise);ch[1].sense(r,dt,p,n,noise);
        double midCv=detector.tick(ch[0].rectify(true,p,n),ch[1].rectify(true,p,n),dt*.5,p,n);
        double cv=detector.tick(ch[0].rectify(false,p,n),ch[1].rectify(false,p,n),dt*.5,p,n);
        double x=ch[0].finish(l,midCv,cv,fb,dt,p,n),y=ch[1].finish(r,midCv,cv,fb,dt,p,n);
        if(blend>=1.){l=x;r=y;}else if(blend>0.){l+=blend*(x-l);r+=blend*(y-r);}
    }
};
