#include "../src/engine.hpp"
#include <iostream>
#include <cmath>
#include <vector>
using namespace e26e27;
int main(){
  constexpr int fs=176400;constexpr double pi=3.14159265358979323846;
  std::cout<<"mode,attack_ms_90pct,release_ms_90pct,low_cv,high_cv,solver_failures\n";
  for(int m=1;m<=3;++m){CrushStage s;s.setup(1./fs,0);std::vector<double> cv;cv.reserve(fs);
    for(int i=0;i<fs;++i){double dbu=i<fs*.25||i>=fs*.5?4.:12.;double a=.775*std::sqrt(2)*std::pow(10.,dbu/20)*std::sin(2*pi*1000*i/fs),b=a;
      s.tick(a,b,m,1,17.88,-17.88,false,i==0);cv.push_back(s.detector.cv);}
    auto mean=[&](int t){double out=0;for(int i=t-fs/100;i<t;++i)out+=cv[i];return out/(fs/100);};
    double low=mean(fs/4),high=mean(fs/2),rel=mean(fs);
    int attack=0,release=0;for(int i=fs/4;i<fs/2;++i)if(cv[i]>=low+.9*(high-low)){attack=i-fs/4;break;}
    for(int i=fs/2;i<fs;++i)if(cv[i]<=rel+.1*(high-rel)){release=i-fs/2;break;}
    std::cout<<m<<','<<1000.*attack/fs<<','<<1000.*release/fs<<','<<low<<','<<high<<','<<s.ch[0].fet.failures+s.ch[1].fet.failures<<'\n';
  }
}
