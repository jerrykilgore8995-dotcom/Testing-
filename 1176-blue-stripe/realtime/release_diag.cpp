#define main factory_main
#include "factory_meter_timing.cpp"
#undef main
#include <numeric>
struct Point {double ms,cv,gate,c1,c22,irect,iR,iGate,out,in,sec,grn;};
int main(int argc,char**argv){
 double knob=atof(argv[1]), rpot=atof(argv[2]),r57=atof(argv[3]),shunt=atof(argv[4]);bool zero=atoi(argv[5]);
 Config c{20,2000,knob,.93,.156,2*peak(-10)};
 // Tune the 10dB meter/cell reference at each hardware variant, not a forced CV.
 double last_i=0,lastg=0,gr=0;R a{},off{};int fail=0;
 for(int j=0;j<6;j++){
   a=level(c,true,-10,knob>.5?5.:2.);off=measure(c,false,c.gen,1.);
   gr=off.cell-a.cell;fail+=a.fail+off.fail;
   cerr<<"cal,i="<<c.in<<",gr="<<gr<<",out="<<a.out<<endl;
   if(abs(gr-10)<.07)break;
   double slope=j?(gr-lastg)/(c.in-last_i):12.;
   double step=clamp((10-gr)/max(5.,slope),-.12,.12);
   last_i=c.in;lastg=gr;c.in=clamp(c.in+step,.5,.9999);
 }
 c.out=clamp(c.out*pow(10.,(10-a.out)/20),.01,.99);
 a=level(c,true,-10,knob>.5?6.:2.);off=measure(c,false,c.gen,1.);
 gr=off.cell-a.cell;
 auto s=setup(c,sr,1,true);int f0=s->fails();
 constexpr int w=441;int pre=6*sr;
 double cv0=0,g0=0,c10=0,c220=0;IQ preout,prec, preg;
 for(int k=0;k<pre;k++){double ph=2*pi*2000*k/sr;double v=s->process(c.gen*sin(ph));if(k>=pre-w){cv0+=s->cv()/w;g0+=s->nodeVoltage(37)/w;c10+=(s->nodeVoltage(34)-s->nodeVoltage(35))/w;c220+=s->nodeVoltage(38)/w;preout.add(v,ph);prec.add(s->nodeVoltage(24),ph);preg.add(s->nodeVoltage(33),ph);}}
 vector<Point> pts;double amp=zero?0:c.gen*.1;
 double Rupper=max(.001,rpot*knob),Rlower=max(.001,rpot*(1-knob));
 double Reff=Rupper+1./(1./Rlower+1./r57);
 double cvsum=0,gatesum=0,c1=0,c22=0,irect=0,ir=0,ig=0; IQ y,x,sc,gn;
 for(int k=0;k<15*sr;k++){
   double ph=2*pi*2000*k/sr;double v=s->process(amp*sin(ph));
   cvsum+=s->cv()/w;gatesum+=s->nodeVoltage(37)/w;c1+=(s->nodeVoltage(34)-s->nodeVoltage(35))/w;c22+=s->nodeVoltage(38)/w;
   // No C27 is fitted in these release variant runs, so the resistor current equals detector injection.
   irect+=(s->nodeVoltage(139)-s->nodeVoltage(142))*(1./620+1./25000)/w;
   ir+=(s->cv()-s->nodeVoltage(109))*(1./Reff+(shunt>0?1./shunt:0))/w;
   ig+=(s->cv()-s->nodeVoltage(37))/560000./w;
   y.add(v,ph);x.add(s->nodeVoltage(2),ph);sc.add(s->nodeVoltage(24),ph);gn.add(s->nodeVoltage(33),ph);
   if((k+1)%w==0){pts.push_back({1000*(k+1-w*.5)/sr,cvsum,gatesum,c1,c22,irect,ir,ig,y.amp(),x.amp(),sc.amp(),gn.amp()});cvsum=gatesum=c1=c22=irect=ir=ig=0;y=x=sc=gn=IQ{};}
 }
 double cvf=0,yf=0,cf=0;int n=0;for(auto p:pts)if(p.ms>14500){cvf+=p.cv;yf+=p.out;cf+=p.c1;n++;}cvf/=n;yf/=n;cf/=n;
 vector<pair<double,double>> env,cve;
 for(auto p:pts){env.push_back({p.ms,p.out});cve.push_back({p.ms,(p.cv-cv0)/(cvf-cv0)});}
 cout<<setprecision(9)<<"DIAG,rel="<<knob<<",zero="<<zero<<",Rpot="<<rpot<<",R57="<<r57<<",shunt="<<shunt<<",input_knob="<<c.in<<",output_knob="<<c.out<<",pre_GR="<<gr<<",pre_output="<<db(preout.amp())<<",CV_start="<<cv0<<",CV_final="<<cvf<<",C1_start="<<c10<<",C1_final="<<cf<<",CV63_ms="<<crossing(cve,.63)<<",audio63_final_ms="<<(zero?0:crossing(env,.63*yf))<<",final_peak_V="<<yf<<",failed="<<s->fails()-f0+fail+a.fail+off.fail<<endl;
 ofstream csv("report/nodes.csv");csv<<"ms,cv,gate,c1_v,c22_v,rectifier_inject_A,release_drain_A,gate_branch_A,output_peak_V,input_peak_V,sec_peak_V,grn_peak_V\n";
 for(auto p:pts)csv<<p.ms<<","<<p.cv<<","<<p.gate<<","<<p.c1<<","<<p.c22<<","<<p.irect<<","<<p.iR<<","<<p.iGate<<","<<p.out<<","<<p.in<<","<<p.sec<<","<<p.grn<<"\n";
}
