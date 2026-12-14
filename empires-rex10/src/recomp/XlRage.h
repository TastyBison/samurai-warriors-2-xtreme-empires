#pragma once
#include <cstdint>
#include <unordered_map>

namespace sw2e::xl {
// XL actor+1116 is absent in Empires; never write it into native actors.
class RageTimers {
 public:
  bool Active(uint32_t actor) const {
    const auto it = ticks_.find(actor);
    return it != ticks_.end() && it->second != 0;
  }
  bool Activate(uint32_t actor, uint32_t motion, uint32_t state,
                uint32_t flags, float trigger, float frame, float step) {
    if (!actor || ((motion != 112 || state != 203) && (motion != 114 || state != 240)) || !(flags & 8) ||
        !(step > 0 && frame <= trigger && trigger < frame + step)) return false;
    ticks_[actor] = 1800;
    return true;
  }
  bool Tick(uint32_t actor) {
    const auto it = ticks_.find(actor);
    if (it == ticks_.end()) return false;
    if (--it->second != 0) return false;
    ticks_.erase(it);
    return true;
  }
  void Reset(uint32_t actor) { ticks_.erase(actor); }
 private:
  std::unordered_map<uint32_t, uint32_t> ticks_;
};
constexpr float kRageDamage = 1.6f;
constexpr float kNativePassiveDamage = 1.2f;
}  // namespace sw2e::xl
