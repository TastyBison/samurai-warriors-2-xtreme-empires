#pragma once
#include <cmath>
#include <cstdint>

namespace sw2e::xl {
// Exact donor gate8813216C..881321C8. It uses a crossed integer frame
// and an inclusive [trigger,trigger+step] interval, unlike the strike gate.
inline bool OrbStrum(uint32_t flags, uint32_t trigger, float frame, float step) {
  return (flags & 8) && std::isfinite(frame) && std::isfinite(step) && step > 0 &&
         std::trunc(frame-step) != std::trunc(frame) &&
         frame >= float(trigger) && frame <= float(trigger)+step;
}
// XL8812BEF0 selects the move's skill variant from attack flags56;
// XL8812D9D8..8812DA70 gates and charges the Musou pool.
constexpr int SpecialMusouCost(uint32_t flags52, uint32_t flags56) {
  if (!(flags52 & 0x40)) return 0;
  return (flags56 & 0x10) ? 70 : (flags56 & 0x20) ? 90 : 40;
}
}
