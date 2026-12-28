#include "../src/engine.hpp"
#include <iostream>
#include <array>
#include <cmath>
using namespace e26e27;
int main(){
 std::cout<<"stage,sign,rate_Hz,baseline_V,clipped_V,recovery_us,max_abs_summing_node_V\n";
 const char* names[]={"T2","T3","T4","T5"};
 for(double rate:{176400.,20000000.})for(int j=0;j<4;j++)for(int s:{1,-1}){
   const std::array<TIA,4> stages={ne5534(30100,33e-12,1/(1./15000+1./94000)),ne5534(15000,22e-12,1/(1./15000+1./30100)),ne5534(30100,33e-12,10010),tl081(33000,22e-12,10000)};
   TIA a=stages[j];configurePrimaryTIA(a,j==3);double dt=1/rate;
   // Match the independently solved current-source fixture (sign convention).
   double base=0,clip=0,node=0;int lastbad=-1;
   int n=int(.001*rate);
   for(int k=0;k<3*n;k++){
     double i=-s*(k>=n&&k<2*n?20.:1.)/a.rf;
     double y=a.step(i,dt,17.88,-17.88);
     if(k==n-1)base=y;
     if(k==2*n-1)clip=y;
     node=std::max(node,std::abs(a.vn));
     if(k>=2*n && std::abs(y-base)>.01)lastbad=k-2*n;
   }
   std::cout<<names[j]<<","<<s<<","<<rate<<","<<base<<","<<clip<<","<<(lastbad+1)*dt*1e6<<","<<node<<"\n";
 }
}
