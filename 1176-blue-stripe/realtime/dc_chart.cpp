#include "native_mna.hpp"
#include <iostream>
#include <iomanip>
#include <memory>
#include <array>
using namespace native1176;
int main(){
  auto p=std::make_unique<Solver>(88200);auto&s=*p;
  if(!s.initializeControls(.8275,.08,1,0,20,true)){std::cerr<<"init failed\n";return 2;}
  std::array<double,N> mean{};
  for(int i=0;i<88200;i++){
    s.process(0);
    if(i>=70560)for(int k=1;k<Nnode;++k)mean[k]+=s.nodeVoltage(k);
  }
  struct Ref{const char*name;int node;double ref;};
  const Ref values[]={{"Q2_G",47,2.34},{"Q2_D",48,6.94},{"Q2_S",49,4.79},{"Q3_B",48,6.94},{"Q3_C",53,15.70},{"Q3_E",54,6.36},
  {"Q4_G",67,1.91},{"Q4_D",69,13.38},{"Q4_S",70,4.32},{"Q5_B",75,3.23},{"Q5_C",71,24.81},{"Q5_E",79,2.68},{"Q6_B",79,2.68},{"Q6_C",62,27.25},{"Q6_E",63,2.15},
  {"Q7_B",131,4.48},{"Q7_C",132,14.83},{"Q7_E",133,3.94},{"Q8_B",132,14.83},{"Q8_C",7,29.97},{"Q8_E",137,14.2},{"Q9_B",141,3.43},{"Q9_C",143,16.93},{"Q9_E",144,2.85},{"Q10_B",143,16.93},{"Q10_C",7,29.97},{"Q10_E",147,16.35},
  {"Q12_B",164,-.79},{"Q12_C",167,9.86},{"Q12_E",168,-1.48},{"Q13_B",172,-.85},{"Q13_C",171,10.13},{"Q13_E",173,-1.43}};
  std::cout<<std::setprecision(8)<<"point,node,hardware_dc_v,model_dc_v,signed_error_pct\n";
  for(auto r:values){double v=mean[r.node]/17640;std::cout<<r.name<<','<<r.node<<','<<r.ref<<','<<v<<','<<100*(v-r.ref)/std::abs(r.ref)<<'\n';}
  std::cerr<<"failures="<<s.fails()<<" fallbacks="<<s.fallbacks()<<'\n';return s.fails()?3:0;
}
