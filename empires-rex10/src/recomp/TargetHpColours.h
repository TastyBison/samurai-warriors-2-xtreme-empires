#pragma once

#include <cstdint>

namespace sw2e::hud {

// Packed PS2-style RGBAQ used by the game's HUD command stream. Empires
// sub_822BB100 writes these two enemy tints; XL sub_882609B0 uses the brighter
// counterparts. Preserve Q and leave every unrelated colour unchanged.
constexpr uint64_t XlTargetHpColour(uint64_t rgbaq) {
  const uint32_t rgba = uint32_t(rgbaq);
  uint32_t replacement = rgba;
  if (rgba == 0x9C272460) replacement = 0x4E4E49C0;  // Current health.
  if (rgba == 0x50272460) replacement = 0x284E49C0;  // Delayed damage trail.
  return (rgbaq & 0xFFFFFFFF00000000ull) | replacement;
}

static_assert(XlTargetHpColour(0x3F8000009C272460ull) == 0x3F8000004E4E49C0ull);
static_assert(XlTargetHpColour(0x3F80000050272460ull) == 0x3F800000284E49C0ull);
static_assert(XlTargetHpColour(0x3F8000009C276060ull) == 0x3F8000009C276060ull);
static_assert(XlTargetHpColour(0x400000009C272460ull) == 0x400000004E4E49C0ull);

}  // namespace sw2e::hud
