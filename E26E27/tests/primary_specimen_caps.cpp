#include "../src/engine.hpp"
#include <iostream>
#include <iomanip>
using namespace e26e27;
int main(){
 std::cout<<"channel,part,nominal_effective_F,specimen_effective_F,main_C_F,ESR_ohm,loss_R_ohm,loss_tau_s,leak_S,a2,a3,TA,DA1_C,DA1_tau,DA2_C,DA2_tau,DA3_C,DA3_tau\n"<<std::setprecision(14);
 for(int j=0;j<2;++j){
  auto ip=pairCharge(10e-6,inputPairScale[j],j?1:-1),op=pairCharge(10e-6,outputPairScale[j],j?-1:1);
  Cap caps[]={{ip.c,1.6,ip.a2,ip.a3},{2.2e-6*c9Scale[j],1.5,1.2e-4,1.75e-5},{6.8e-6*c18Scale[j],1.2,.0012,.000175},{op.c,1.6,op.a2,op.a3}};
  const char* names[]={"input_pair","C9","C18","output_pair"};double nom[]={5e-6,2.2e-6,6.8e-6,5e-6};
  for(int i=0;i<4;++i){Cap& a=caps[i];double spec=a.c;a.configure(i==2?1:0,1./176400);
   std::cout<<(j?"R":"L")<<","<<names[i]<<","<<nom[i]<<","<<spec<<","<<a.c<<","<<a.esr<<","<<a.lossR<<","<<a.lossTau<<","<<a.da.leak<<","<<a.a2<<","<<a.a3<<","<<a.ta;
   for(auto& b:a.da.cells)std::cout<<","<<b.c<<","<<b.tau;
   std::cout<<"\n";
  }
 }
}
