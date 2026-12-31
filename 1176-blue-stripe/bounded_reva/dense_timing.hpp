#pragma once
#include <array>
#include <algorithm>
#include <vector>
#include <fstream>
#include <cstdlib>
#include <memory>
#include <cstdint>
#include <cstring>
#include <cmath>
#if defined(_WIN32) && defined(REVA_DENSE_RESOURCE)
#define NOMINMAX
#include <windows.h>
#endif
namespace native1176 {
class DenseTiming {
 static constexpr uint64_t count=5ull*401*101*101;
 std::vector<uint16_t> owned;
 const uint16_t* codes=nullptr;
 std::array<float,65536> attack{},release{};
 DenseTiming(){
  // All allocation and binary loading is performed at prepare/construction,
  // never during audio processing. Resource is immutable and shared.
  for(int i=0;i<65536;++i){attack[i]=float(3*std::exp(i/65535.*std::log(1000.)));release[i]=float(.25*std::exp(i/65535.*std::log(16.)));}
#if defined(_WIN32) && defined(REVA_DENSE_RESOURCE)
  HMODULE module=nullptr;static const int anchor=0;
  if(GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,reinterpret_cast<LPCSTR>(&anchor),&module)){
    auto res=FindResourceA(module,MAKEINTRESOURCEA(176),RT_RCDATA);
    if(res){auto data=static_cast<const unsigned char*>(LockResource(LoadResource(module,res)));auto size=SizeofResource(module,res);
      uint64_t n=0;if(data&&size==16+count*4&&std::memcmp(data,"REVA20M1",8)==0){std::memcpy(&n,data+8,8);if(n==count)codes=reinterpret_cast<const uint16_t*>(data+16);}}
  }
#endif
  if(!codes)if(const char* path=std::getenv("REVA_TIMING_TABLE")){
    std::ifstream f(path,std::ios::binary);char magic[8];uint64_t n=0;f.read(magic,8);f.read(reinterpret_cast<char*>(&n),8);
    if(f&&std::memcmp(magic,"REVA20M1",8)==0&&n==count){owned.resize(count*2);f.read(reinterpret_cast<char*>(owned.data()),count*4);if(f)codes=owned.data();else owned.clear();}
  }
 }
 public:
 static const DenseTiming& instance(){static const DenseTiming t;return t;}
 bool valid()const{return codes!=nullptr;}
 double value(bool attackMode,int ri,double level,double a,double r)const{
   auto clamp=[](double x,double h){return std::max(0.,std::min(h,x));};
   double u=clamp((level+20)*10,400),v=clamp(a*100,100),w=clamp(r*100,100);
   int i=std::min(399,int(u)),j=std::min(99,int(v)),k=std::min(99,int(w));
   double p=u-i,q=v-j,z=w-k;
   auto lerp=[](double a,double b,double t){return a+t*(b-a);};
   auto at=[&](int x,int y,int z0){uint64_t pos=((uint64_t(ri)*401+x)*101+y)*101+z0;return attackMode?attack[codes[pos]]:release[codes[count+pos]];};
   return lerp(lerp(lerp(at(i,j,k),at(i,j,k+1),z),lerp(at(i,j+1,k),at(i,j+1,k+1),z),q),lerp(lerp(at(i+1,j,k),at(i+1,j,k+1),z),lerp(at(i+1,j+1,k),at(i+1,j+1,k+1),z),q),p);
 }
};
}
