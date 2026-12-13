#pragma once
#include <cstdint>

namespace sw2e::xl {
constexpr bool MusouMotion(uint32_t motion, bool gracia) {
  return motion == 104 || motion == 105 || motion == 112 || motion == 113 ||
         (gracia && motion == 114);
}
// XL88180DD0..88180DE8 / Empires821B067C..821B0690. Relocation
// changes recipe IDs, but must not erase the level-dependent selection.
constexpr uint32_t MusouRecipeSource(uint32_t source, uint32_t level) {
  if (source < 69 || source > 74) return UINT32_MAX;
  return source == 69 || source == 72 ? source + (level > 2 ? 2 : level) : source;
}
}
