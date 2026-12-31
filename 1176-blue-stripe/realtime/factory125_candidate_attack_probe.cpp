#include "native_mna.hpp"
#include <iostream>
#include <memory>
#include <cmath>
#include <iomanip>
using namespace native1176;
int main(int argc,char**argv){
 if(argc!=8)return 2;
 int ratio=atoi(argv[1]);double in=atof(argv[2]),a=atof(argv[3]),r=atof(argv[4]),hi=atof(argv[5]),fs=atof(argv[6]);bool gr=atoi(argv[7]);
 auto ptr=std::make_unique<Solver>(fs);auto&s=*ptr;
 if(!s.initializeControls(in,.025,a,r,ratio?ratio:4,gr,ratio==0))return 3;
 int ip=0;while(ip<Nnode&&std::string(names[ip])!="INP")++ip; if(ip==Nnode)return 5; int before=s.fails();std::cout<<std::setprecision(12)<<"time,y,inp\n";
 for(int i=0;i<int(.03*fs);i++){
  double t=i/fs;double h=t>=.005?hi:0.;
  double v=s.process(h*std::sin(2*3.141592653589793*20000*t));std::cout<<t<<','<<v<<','<<s.nodeVoltage(ip)<<'\n';
 }
 std::cerr<<"failures="<<s.fails()-before<<" retries="<<s.fallbacks()<<"\n";return s.fails()>before?4:0;
}
