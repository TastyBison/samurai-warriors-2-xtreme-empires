#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include "recomp/AdditionalOfficerSlots.h"
#include <fstream>
#include <vector>
#include <cstring>
#include <array>

namespace {
thread_local uint32_t battle_plate{};
uint32_t Plate(uint32_t officer) {
  static const auto ids = [] {
    std::array<uint32_t,4> result{};
    std::array<uint8_t,20> bytes{};
    std::ifstream file("mods/xl-roster/portrait-plate-ids.bin",std::ios::binary);
    const unsigned entries=sw2e::officers::YoshimotoEnabled()?4:sw2e::officers::GraciaEnabled()?3:2;
    if (!file.read(reinterpret_cast<char*>(bytes.data()),4+entries*4) || std::memcmp(bytes.data(),"XLPT",4)) return result;
    for (uint32_t i=0;i<entries;++i) {
      const auto* p=bytes.data()+4+i*4;
      result[i]=uint32_t(p[0])<<24 | uint32_t(p[1])<<16 | uint32_t(p[2])<<8 | p[3];
      if (result[i]<3549 || result[i]>4000) return std::array<uint32_t,4>{};
    }
    return result;
  }();
  return officer==596 && sw2e::officers::YoshimotoEnabled() ? ids[3] : officer==221 ? ids[0] : officer==169 ? ids[1] : officer==595 && sw2e::officers::GraciaEnabled() ? ids[2] : 0;
}
uint32_t StrategyPortraits() {
  static const uint32_t result=[] {
    std::ifstream file("mods/xl-roster/strategy-portraits-xl.tl",std::ios::binary|std::ios::ate);
    if(!file) file=std::ifstream("mods/xl-roster/strategy-portraits.tl",std::ios::binary|std::ios::ate);
    constexpr size_t legacy_bytes=32+2*(36+512*512)+12;
    constexpr size_t expanded_bytes=48+4*(36+512*512)+36;
    if(!file) return 0u;
    const unsigned count=file.tellg()==std::streampos(expanded_bytes)?4:file.tellg()==std::streampos(legacy_bytes)?2:0;
    if(!count) return 0u;
    const size_t expected=count==4?expanded_bytes:legacy_bytes;
    std::vector<uint8_t> bytes(expected);file.seekg(0);
    file.read(reinterpret_cast<char*>(bytes.data()),bytes.size());
    const uint8_t header[]={0,3,0x3b,0x59,0,0,0,uint8_t(count),0,0,0,16};
    if(!file || std::memcmp(bytes.data(),header,sizeof(header))) return 0u;
    const uint32_t address=REX_KERNEL_MEMORY()->SystemHeapAlloc(uint32_t(bytes.size()));
    if(address) std::memcpy(REX_KERNEL_MEMORY()->virtual_membase()+address,bytes.data(),bytes.size());
    return address;
  }();
  return result;
}
uint32_t Portraits() {
  static const uint32_t result = [] {
    std::ifstream file("mods/xl-roster/portraits.tl", std::ios::binary | std::ios::ate);
    if (!file || file.tellg()<=0 || file.tellg()>std::streampos(1000000)) return 0u;
    std::vector<uint8_t> bytes(static_cast<size_t>(file.tellg()));
    file.seekg(0);file.read(reinterpret_cast<char*>(bytes.data()),bytes.size());
    const uint8_t header[] = {0,3,0x3B,0x59,0,0,0,uint8_t(sw2e::officers::YoshimotoEnabled()?16:sw2e::officers::GraciaEnabled()?12:8),0,0,0,16};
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
// Territory/strategy portrait tiles use a second native atlas through822D0258
// and direct draws in822F8AE8/822F8E40 (ruler/selected-fief summaries).
// Its822CF618 lookup maps imported bodies >=57 to Yukimura. Replace both the
// atlas and tile index at this one audited draw call; coordinates stay native.
void sw2e_xl_menu_portrait(PPCRegister& atlas,PPCRegister& tile,PPCRegister& officer) {
  if(!sw2e::xl::Extended()) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  int character=-1;
  if(officer.u32==416 && sw2e::officers::ExtraRecord(416)) character=2;
  if(officer.u32==417 && sw2e::officers::ExtraRecord(417)) character=3;
  const uint32_t pool=REX_LOAD_U32(0x825D20A4);
  if(officer.u32<415 && pool) {
    const uint32_t unit=REX_LOAD_U16(pool+officer.u32*156);
    if(unit==221) character=0;
    if(unit==169) character=1;
  }
  if(character<0) return;
  if(const uint32_t portraits=Portraits()) {
    atlas.u64=portraits;tile.u64=character*4;
    static uint32_t seen{};
    const uint32_t bit=1u<<character;
    if(!(seen&bit)) {seen|=bit;REXLOG_WARN("SM2 XL menu portrait: officer={} tile={} private atlas={:#x}",officer.u32,tile.u32,portraits);}
  }
}
int sw2e_strategy_xl_character(uint32_t,unsigned);
void sw2e_xl_strategy_portrait(PPCRegister& atlas,PPCRegister& first,PPCRegister& second,
                              PPCRegister& unit,PPCRegister& side) {
  const int character=sw2e_strategy_xl_character(unit.u32,side.u32);
  if(character<0 || !sw2e::xl::Extended()) return;
  if(const uint32_t portraits=StrategyPortraits()) {
    auto* base=REX_KERNEL_MEMORY()->virtual_membase();
    if(unsigned(character)>=REX_LOAD_U32(portraits+4)) return;
    atlas.u64=portraits;first.u64=second.u64=character;
  }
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
  const uint32_t portraits = sw2e::xl::Extended() && (body == 66 || body == 67 || (body==68 && sw2e::officers::GraciaEnabled()) || (body==69 && sw2e::officers::YoshimotoEnabled())) ? Portraits() : 0;
  if (!portraits) { __imp__sub_822A2108(ctx,base); return; }
  constexpr uint32_t atlas_global = 0x82868B80 + 760;
  const uint32_t original = REX_LOAD_U32(atlas_global);
  const uint32_t expression = (ctx.r4.u32 >> 8) & 3;
  ctx.r4.u64 = (expression<<8) | (body-66);
  REX_STORE_U32(atlas_global,portraits);
  __imp__sub_822A2108(ctx,base);
  REX_STORE_U32(atlas_global,original);
  static uint32_t seen{};
  const uint32_t bit = 1u << (body-66);
  if (!(seen & bit)) { seen |= bit; REXLOG_WARN("SM2 XL portrait: body={} expression={} private atlas={:#x}",body,expression,portraits); }
}
