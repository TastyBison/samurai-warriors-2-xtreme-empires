#pragma once
#include <cmath>
namespace sw4 {
// First native-renderer adaptation, not a decoded G1FX emitter simulation.
// Source action370/animation299 emits G1FX411 at frame33.
struct SmokeClock {
  float remaining{}, until_puff{};
  bool activated{};
  unsigned Advance(unsigned state,float frame,float step) {
    if (!std::isfinite(frame)||!std::isfinite(step)||frame<0||step<=0||step>10) return 0;
    if(state!=203 || frame<1) activated=false;
    if(state==203 && !activated && frame<=33 && frame+step>33) {
      // Provisional native adaptation: brief debris burst first, mist15
      // updates later. Donor emitter delay/lifetime remain to be decoded.
      activated=true;remaining=195;until_puff=15;
    }
    if(remaining<=0) return 0;
    unsigned puffs=0;
    const float elapsed=step<remaining?step:remaining;
    until_puff-=elapsed;
    while(until_puff<0) { ++puffs;until_puff+=15; }
    remaining-=elapsed;
    return puffs;
  }
};
}
