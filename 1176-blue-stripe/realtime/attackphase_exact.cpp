#define main factory_main
#include "factory_meter_timing.cpp"
#undef main
int main(int argc,char**argv){
 double knob=atof(argv[1]);int points=atoi(argv[2]);double rate=705600.;Config c{20,2000,0,.930786133,.154785156,2*peak(-10)};
 // Independently calibrate 20:1 at 2kHz, 10dB GR for each component version.
 c=calibrate(20,2000,0,10);auto a=level(c,true,-10,1);auto off=measure(c,false,c.gen,1);double gr=off.cell-a.cell;
 // Actual 20kHz terminal amplitude, high-rate steady reference.
 Config b=c;b.f=20000;auto m=level(b,true,-10,1);
 // Calibrate terminal amplitude at this diagnostic sample rate, not 88.2 kHz.
 double refamp=0,terminal=0;int steadyFails=0;
 for(int pass=0;pass<3;pass++){
   auto s=setup(b,rate,1,true);
   IQ ref,rin;int total=.35*rate,last=.03*rate;
   for(int k=0;k<total;k++){double ph=2*pi*20000*k/rate;double y=s->process(b.gen*sin(ph));if(k>=total-last){ref.add(y,ph);rin.add(s->nodeVoltage(2),ph);}}
   refamp=ref.amp();terminal=db(rin.amp());steadyFails+=s->fails();
   if(abs(terminal+10)<.015||pass==2)break;
   b.gen*=pow(10.,(-10-terminal)/20);
 }
 const int n=lround(rate*.0025);
 vector<double> en(n),cv(n),gate(n),in(n);vector<vector<double>> wave(points,vector<double>(n));int fail=0;
 for(int j=0;j<points;j++){
   auto s=setup(b,rate,knob,true);double phase=2*pi*j/points;int f0=s->fails();
   // Dark initial DC state represents fully recovered, separately from repeat-burst checks.
   for(int k=0;k<n;k++){double p=2*pi*20000*k/rate+phase;double y=s->process(b.gen*sin(p));wave[j][k]=y;en[k]+=2*y*y/points;in[k]+=2*pow(s->nodeVoltage(2),2)/points;cv[k]+=s->cv()/points;gate[k]+=s->nodeVoltage(37)/points;}
   fail+=s->fails()-f0;
 }
 int imax=0;for(int k=1;k<.0002*rate;k++)if(en[k]>en[imax])imax=k;
 double t5=nan(""),t10=nan(""),tCross=nan(""),tStable=nan("");
 for(int k=imax+1;k<n;k++){double amp=sqrt(en[k]);
 if(!isfinite(tCross)&&amp<=refamp)tCross=(k-imax)*1e6/rate;
 if(!isfinite(t10)&&abs(amp-refamp)<=.10*refamp)t10=(k-imax)*1e6/rate;
 if(!isfinite(t5)&&abs(amp-refamp)<=.05*refamp)t5=(k-imax)*1e6/rate;
 if(!isfinite(tStable)&&k+int(rate*.00005)<n){bool yes=true;for(int j=k;j<k+int(rate*.00005);j++)if(abs(sqrt(en[j])-refamp)>.05*refamp){yes=false;break;}if(yes)tStable=(k-imax)*1e6/rate;}
 }
 ofstream f("report/attack_phase.csv");f<<"us,output_phase_rms_envelope_peak_V,input_phase_rms_envelope_peak_V,CV_avg,gate_avg";for(int j=0;j<points;j++)f<<",phase_"<<j;f<<"\n";
 for(int k=0;k<n;k++){f<<k*1e6/rate<<","<<sqrt(en[k])<<","<<sqrt(in[k])<<","<<cv[k]<<","<<gate[k];for(int j=0;j<points;j++)f<<","<<wave[j][k];f<<"\n";}
 cout<<setprecision(9)<<"PHASE_ATTACK,knob="<<knob<<",phases="<<points<<",sample_us="<<1e6/rate<<",GR="<<gr<<",output2k="<<a.out<<",terminal20k="<<terminal<<",ref_peak="<<refamp<<",leading_peak="<<sqrt(en[imax])<<",peak_us="<<imax*1e6/rate<<",first_ref_cross_us="<<tCross<<",10pct_band_us="<<t10<<",5pct_band_us="<<t5<<",5pct_sustained_50us="<<tStable<<",failed="<<fail+steadyFails+cal_fail+a.fail+off.fail+m.fail<<endl;
}
