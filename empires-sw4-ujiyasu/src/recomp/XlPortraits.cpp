#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include <fstream>
#include <vector>
#include <cstring>
#include <array>

namespace {
thread_local uint32_t battle_plate{};
uint32_t Plate(uint32_t officer) {
  static const auto ids = [] {
    std::array<uint32_t,2> result{};
    std::array<uint8_t,12> bytes{};
    std::ifstream file("mods/xl-roster/portrait-plate-ids.bin",std::ios::binary);
    if (!file.read(reinterpret_cast<char*>(bytes.data()),bytes.size()) || std::memcmp(bytes.data(),"XLPT",4)) return result;
    for (uint32_t i=0;i<2;++i) {
      const auto* p=bytes.data()+4+i*4;
      result[i]=uint32_t(p[0])<<24 | uint32_t(p[1])<<16 | uint32_t(p[2])<<8 | p[3];
      if (result[i]<3549 || result[i]>4000) return std::array<uint32_t,2>{};
    }
    return result;
  }();
  return officer==221 ? ids[0] : officer==169 ? ids[1] : 0;
}
uint32_t Portraits() {
  static const uint32_t result = [] {
    std::ifstream file("mods/xl-roster/portraits.tl", std::ios::binary | std::ios::ate);
    if (!file || file.tellg() != std::streampos(131524)) return 0u;
    std::vector<uint8_t> bytes(131524);
    file.seekg(0);file.read(reinterpret_cast<char*>(bytes.data()),bytes.size());
    const uint8_t header[] = {0,3,0x3B,0x59,0,0,0,8,0,0,0,16};
    if (!file || std::memcmp(bytes.data(),header,sizeof(header))) return 0u;
    const uint32_t allocation = REX_KERNEL_MEMORY()->SystemHeapAlloc(static_cast<uint32_t>(bytes.size()));
    if (allocation) std::memcpy(REX_KERNEL_MEMORY()->virtual_membase()+allocation,bytes.data(),bytes.size());
    return allocation;
  }();
  return result;
}
}
void sw2e_xl_battle_plate(PPCRegister& file_index) {
  if (battle_plate) file_index.u64=battle_plate;
}
extern "C" REX_FUNC(sub_822A3248) {
  const auto incoming=ctx;
  uint32_t plate=0;
  if (sw2e::xl::Extended()) {
    sub_821618D8(ctx,base);
    plate=Plate(ctx.r3.u32);
  }
  ctx=incoming;
  const uint32_t previous=battle_plate;
  battle_plate=plate;
  __imp__sub_822A3248(ctx,base);
  battle_plate=previous;
  if (plate) REXLOG_WARN("SM2 XL HUD portrait plate: archive={}",plate);
}
extern "C" REX_FUNC(sub_822A2108) {
  // Native common portrait setup takes bodyID in low8 and expression in high8.
  // Imported body IDs otherwise fall through its >=57 path to Yukimura.
  const uint32_t body = ctx.r4.u32 & 255;
  if (sw2e::xl::Extended() && body == 65) {
    // Body-only experiment keeps the existing generic Ujiyasu portrait.
    ctx.r4.u64 = (ctx.r4.u32 & ~255u) | 32;
    __imp__sub_822A2108(ctx,base);
    return;
  }
  const uint32_t portraits = sw2e::xl::Extended() && (body == 66 || body == 67) ? Portraits() : 0;
  if (!portraits) { __imp__sub_822A2108(ctx,base); return; }
  constexpr uint32_t atlas_global = 0x82868B80 + 760;
  const uint32_t original = REX_LOAD_U32(atlas_global);
  const uint32_t expression = (ctx.r4.u32 >> 8) & 3;
  ctx.r4.u64 = (expression<<8) | (body == 66 ? 0 : 1);
  REX_STORE_U32(atlas_global,portraits);
  __imp__sub_822A2108(ctx,base);
  REX_STORE_U32(atlas_global,original);
  static uint32_t seen{};
  const uint32_t bit = 1u << (body-66);
  if (!(seen & bit)) { seen |= bit; REXLOG_WARN("SM2 XL portrait: body={} expression={} private atlas={:#x}",body,expression,portraits); }
}
