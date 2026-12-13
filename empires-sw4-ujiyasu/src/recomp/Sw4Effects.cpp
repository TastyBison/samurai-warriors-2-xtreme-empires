#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include "recomp/Sw4Effects.h"
#include "recomp/Sw4Smoke.h"
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <array>
#include <bit>
#include <cstring>
#include <fstream>
#include <unordered_map>
#include <vector>

namespace {
uint32_t SmokeTexture(uint8_t* base) {
  static const uint32_t address=[&] {
    std::ifstream f("mods/xl-roster/sw4-smoke.g1t",std::ios::binary|std::ios::ate);
    if(!f || f.tellg()<std::streampos(36) || f.tellg()>std::streampos(1048576)) return 0u;
    std::vector<uint8_t> b(static_cast<size_t>(f.tellg()));f.seekg(0);
    if(!f.read(reinterpret_cast<char*>(b.data()),b.size()) || std::memcmp(b.data(),"G1TG0040",8)) return 0u;
    auto u32=[&](unsigned p){return uint32_t(b[p])<<24|uint32_t(b[p+1])<<16|uint32_t(b[p+2])<<8|b[p+3];};
    if(u32(8)!=b.size() || u32(12)!=24 || u32(16)!=1 || u32(20)!=2 || u32(24)!=4) return 0u;
    const uint32_t a=REX_KERNEL_MEMORY()->SystemHeapAlloc(static_cast<uint32_t>(b.size()));
    if(a) std::memcpy(base+a,b.data(),b.size());
    REXLOG_WARN("SW4 smoke texture: private112={:#x}, bytes={}",a,b.size());
    return a;
  }();
  return address;
}
struct Cloud { sw4::SmokeClock clock;std::array<float,4> position{}; };
std::unordered_map<uint32_t,Cloud> clouds;
}

// Keep private textures out of the fixed stock111-entry pointer cache.
extern "C" REX_FUNC(sub_821BF490) {
  if(ctx.r3.u32==112 && sw2e::xl::Extended()) {ctx.r3.u64=SmokeTexture(base);return;}
  __imp__sub_821BF490(ctx,base);
}

void sw4::ResetSmoke(uint32_t actor) { clouds.erase(actor); }
void sw4::UpdateSmoke(PPCContext& ctx,uint8_t* base,uint32_t actor,float step) {
  if(!sw2e::xl::Extended() || REX_LOAD_U32(actor+988)!=65) return;
  const uint32_t motion=REX_LOAD_U32(actor+980),control=REX_LOAD_U32(actor+1248);
  if(!motion||!control||REX_LOAD_U8(motion+28)!=114) return;
  const float frame=std::bit_cast<float>(REX_LOAD_U32(actor+1260));
  const float yaw=std::bit_cast<float>(REX_LOAD_U32(actor+84));
  const float x=std::bit_cast<float>(REX_LOAD_U32(actor+64));
  const float y=std::bit_cast<float>(REX_LOAD_U32(actor+68));
  const float z=std::bit_cast<float>(REX_LOAD_U32(actor+72));
  if(!std::isfinite(x)||!std::isfinite(y)||!std::isfinite(z)||!std::isfinite(yaw)) return;
  auto& cloud=clouds[actor];const bool was_active=cloud.clock.activated;
  const unsigned puffs=cloud.clock.Advance(REX_LOAD_U16(control),frame,step);
  const bool deployed=!was_active && cloud.clock.activated;
  if(deployed) {
    cloud.position={x+std::sin(yaw)*120.f,y+10.f,z+std::cos(yaw)*120.f,1.f};
    REXLOG_WARN("SW4 smoke adaptation: actor={:#x}, source411 at animation frame33",actor);
  }
  if((!puffs && !deployed) || !SmokeTexture(base)) return;
  static const uint32_t scratch=REX_KERNEL_MEMORY()->SystemHeapAlloc(16);
  if(!scratch) return;
  for(unsigned i=0;i<4;++i) REX_STORE_U32(scratch+i*4,std::bit_cast<uint32_t>(cloud.position[i]));
  const auto saved=ctx;
  if(deployed) {
    // Native127 uses stone fragments50 plus grey impact dust32. This is a
    // temporary native visual adaptation, not the decoded SW4 destruction FX.
    ctx.r3.u64=127;ctx.r4.u64=scratch;ctx.r5.u64=0;ctx.r6.u64=0;
    sub_821B6BE0(ctx,base);
  }
  for(unsigned i=0;i<puffs;++i) {
    ctx=saved;ctx.r3.u64=418;ctx.r4.u64=scratch;ctx.r5.u64=0;ctx.r6.u64=0;
    sub_821B6BE0(ctx,base); // transient spawn copies the position into its own node
  }
  ctx=saved;
}
