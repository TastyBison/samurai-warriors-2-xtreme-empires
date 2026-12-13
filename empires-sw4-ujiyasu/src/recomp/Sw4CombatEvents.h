#pragma once
#include <array>
#include <cmath>

namespace sw4 {
// Native True endings prepend219->220->221->200, or222->223->224->202.
// Ujiyasu's unique ending replaces that stock swing sequence.
inline unsigned UniqueMusouEnding(unsigned native_choice) {
  return native_choice==219?200:native_choice==222?202:native_choice;
}
struct GunEvent {unsigned state;float frame;};
// The active Musou already supplies the setup pose. Play540/544 immediately
// as its finish; source540 FX814/815 begins at120. Loop projectile timing
// remains a native adaptation of source243/244 event beats.
inline constexpr float TrueMusouReleaseFrame=120.f;
inline bool TrueMusouRelease(float frame) {
  return std::isfinite(frame) && frame>=TrueMusouReleaseFrame;
}
inline constexpr std::array<GunEvent,4> GunShots{{{212,18.f},{213,28.f},{200,120.f},{202,120.f}}};
inline unsigned GunShotMask(unsigned state,float frame,float step) {
  if (!std::isfinite(frame) || !std::isfinite(step) || frame<0 || !(step>0) || step>10) return 0;
  unsigned mask=0;
  for(unsigned i=0;i<GunShots.size();++i)
    if(state==GunShots[i].state && frame<=GunShots[i].frame && frame+step>GunShots[i].frame) mask|=1u<<i;
  return mask;
}
}
