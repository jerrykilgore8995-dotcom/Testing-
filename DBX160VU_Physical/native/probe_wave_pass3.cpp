#ifdef PASS3
#include "Circuit_pass3.hpp"
#else
#include "Circuit.hpp"
#endif
#include <cmath>
#include <iostream>
#include <iomanip>
int main(){
 mkii::native::Solver s; if(!s.prepare(176400.))return 2;
 std::cout<<std::setprecision(17);
 for(int i=0;i<1764;i++){double u=.01*std::sin(2*3.141592653589793*1000*i/176400.);double y=s.step(u,1.228,4,0);if(!std::isfinite(y))return 3;std::cout<<y<<'\n';}
 return s.failures()?1:0;
}
