#include "../src/engine.hpp"
#include <complex>
#include <iostream>
#include <iomanip>
using namespace e26e27;
constexpr double pi=3.14159265358979323846,fs=176400;
int main(){
 const char* names[]={"T2","T3","T4","T5"};
 std::cout<<"stage,load_ohm,Hz,kind,command_peak_V_or_A,output_peak_V,THD_pct,K2_pct,K3_pct,Zreal_ohm,Zimag_ohm\n"<<std::setprecision(11);
 for(int j=0;j<4;++j)for(double f:{20.,100.,1000.,5000.,10000.,20000.})for(double v:{0.,1.736,8.707,13.798}){
   std::array<TIA,4> stages={ne5534(30100,33e-12,1/(1./15000+1./94000)),ne5534(15000,22e-12,1/(1./15000+1./30100)),ne5534(30100,33e-12,10010),tl081(33000,22e-12,10000)};
   TIA a=stages[j];configurePrimaryTIA(a,j==3);
   std::array<std::complex<double>,11> h{};
   // integer 0.1s acquisition intervals: all tones coherent at fs.
   int n=int(fs*.1);
   for(int i=0;i<2*n;++i){
     double th=2*pi*f*i/fs,x=sin(th);
     double y=a.step(v?(-v/a.rf*x):0,1/fs,17.88,-17.88,0.,v?0:.001*x);
     if(i>=n)for(int k=1;k<=10 && k*f<fs/2;++k)h[k]+=y*std::polar(2./n,-k*th);
   }
   double sum=0;for(int k=2;k<=10;++k)sum+=std::norm(h[k]);
   auto z=h[1]*std::complex<double>(0,1000);
   std::cout<<names[j]<<","<<a.load<<","<<f<<","<<(v?"THD":"Z")<<","<<(v?v:.001)<<","<<std::abs(h[1])<<","<<100*sqrt(sum)/std::abs(h[1])<<","<<100*std::abs(h[2]/h[1])<<","<<100*std::abs(h[3]/h[1])<<","<<(v?0:z.real())<<","<<(v?0:z.imag())<<"\n";
 }
}
