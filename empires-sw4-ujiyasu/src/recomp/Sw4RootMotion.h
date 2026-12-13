#pragma once
#include <algorithm>
#include <cmath>
#include <vector>
#include <span>
#include <bit>
#include <cstdint>

namespace sw4 {
struct Point { float x{}, z{}; };
struct Travel { unsigned state{}; float duration{}; std::vector<Point> points; };
inline bool DecodeTravel(std::span<const uint8_t> bytes,std::vector<Travel>& output) {
  output.clear();
  if(bytes.size()<12 || bytes.size()>65536) return false;
  auto u32=[&](size_t p){return uint32_t(bytes[p])<<24|uint32_t(bytes[p+1])<<16|uint32_t(bytes[p+2])<<8|bytes[p+3];};
  auto f32=[&](size_t p){return std::bit_cast<float>(u32(p));};
  const unsigned count=u32(8);
  if(u32(0)!=0x5357524d || (u32(4)!=1 && u32(4)!=2) || !count || count>128) return false;
  std::vector<Travel> parsed;size_t at=12;
  for(unsigned i=0;i<count;++i) {
    if(at+8>bytes.size()) return false;
    unsigned state=unsigned(bytes[at])<<8|bytes[at+1],n=unsigned(bytes[at+2])<<8|bytes[at+3];
    float duration=f32(at+4);at+=8;
    if(state>=290 || (!parsed.empty() && state<=parsed.back().state) || n<2 || n>512 || !(duration>0&&duration<10) || at+n*8>bytes.size()) return false;
    Travel curve{state,duration,{}};
    for(unsigned j=0;j<n;++j,at+=8) {
      Point p{f32(at),f32(at+4)};
      // Source hyper799 travels1036.61 units. Preserve the full authored
      // curve; the previous1000-unit limit rejected every attack's travel.
      if(!std::isfinite(p.x)||!std::isfinite(p.z)||std::abs(p.x)>2048||std::abs(p.z)>2048) return false;
      curve.points.push_back(p);
    }
    parsed.push_back(std::move(curve));
  }
  if(at!=bytes.size()) return false;
  output=std::move(parsed);return true;
}
inline Point Sample(const Travel& curve, float frame) {
  if (curve.points.size()<2 || !(curve.duration>0) || !std::isfinite(frame)) return {};
  const float t=std::clamp(frame/(curve.duration*60.f),0.f,1.f)*(curve.points.size()-1);
  const unsigned i=std::min(unsigned(t),unsigned(curve.points.size()-2));
  const float f=t-i;const auto a=curve.points[i],b=curve.points[i+1];
  return {a.x+(b.x-a.x)*f,a.z+(b.z-a.z)*f};
}
inline Point Delta(const Travel& curve,float frame,float step,float yaw) {
  if (!(step>0) || step>10 || !std::isfinite(step) || !std::isfinite(yaw)) return {};
  const auto a=Sample(curve,frame),b=Sample(curve,frame+step);
  const float x=b.x-a.x,z=b.z-a.z,c=std::cos(yaw),s=std::sin(yaw);
  return {c*x+s*z,-s*x+c*z};
}
}
