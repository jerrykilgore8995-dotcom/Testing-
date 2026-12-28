#include "../src/engine.hpp"
#include <complex>
#include <iostream>
#include <iomanip>
using namespace e26e27;
constexpr double fs=176400,pi=3.141592653589793;
int main(){
 std::cout<<std::setprecision(10)<<"load_ohm,freq_Hz,source_AC_peak_V,bias_V,dielectric_min_V,dielectric_max_V,diff_C_at_bias_pct_of_zero,reverse_leak_peak_uA,load_output_THD_pct,K2_pct,K3_pct\n";
 for(double resistance:{680.,10000.})for(double f:{20.,100.,1000.})for(double v:{.03,.1,.5,4.242640687})for(double bias:{0.,.25,1.,2.2,5.}){
  Cap c{6.8e-6,1.2,.0012,.000175};c.configure(1,1/fs);c.v=bias/(1+resistance*c.da.leak);c.da.initial(c.v);std::array<std::complex<double>,11> h{};
  double lo=1e100,hi=-1e100,leak=0;int n=int(fs*.1),settle=int(fs*.9);
  for(int i=0;i<settle+n;++i){
   double th=2*pi*f*i/fs,y=resistance*c.current(bias+v*sin(th),resistance,1/fs);
   if(i>=settle){lo=std::min(lo,c.v);hi=std::max(hi,c.v);leak=std::max(leak,std::abs(TantalumLaw::reverseI(c.v)));
    for(int k=1;k<=10;++k)h[k]+=y*std::polar(2./n,-k*th);}
  }
  double sum=0;for(int k=2;k<=10;k++)sum+=norm(h[k]);
  std::cout<<resistance<<","<<f<<","<<v<<","<<bias<<","<<lo<<","<<hi<<","<<100*TantalumLaw::dq(bias)<<","<<1e6*leak<<","<<100*sqrt(sum)/abs(h[1])<<","<<100*abs(h[2]/h[1])<<","<<100*abs(h[3]/h[1])<<"\n";
 }
}
