#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include "recomp/NewOfficerWeapons.h"
#include "recomp/AdditionalOfficerSlots.h"
#include <cstring>

namespace {
thread_local bool toshiie_move_list=false;
bool IsToshiie(PPCContext& ctx,uint8_t* base,uint32_t officer) {
  if(!sw2e::xl::Extended() || officer>=415) return false;
  const auto incoming=ctx;ctx.r3.u64=officer;sub_821618D8(ctx,base);
  const bool result=ctx.r3.u32==221 || sw2e::edit::CustomMotion(ctx.r3.u32,base)==112;ctx=incoming;return result;
}
uint32_t BuffDescription() {
  static const uint32_t text=[] {
    // Exact English XL string at880189E8, also confirmed by the user's XL UI.
    constexpr char description[]="Increase attack strength";
    auto* memory=REX_KERNEL_MEMORY();
    const uint32_t address=memory->SystemHeapAlloc(sizeof(description));
    if(address) std::memcpy(memory->virtual_membase()+address,description,sizeof(description));
    return address;
  }();return text;
}
}

extern "C" REX_FUNC(sub_8232CFC8) {
  // Native type0=Charge,1=Normal,2=Special. Its private-motion fallback
  // returns0, incorrectly labelling Toshiie as Charge (also used in stats).
  if(ctx.r3.u32==416 && sw2e::officers::ExtraRecord()) {ctx.r3.u64=2;return;}
  if(ctx.r3.u32>=400 && ctx.r3.u32<415 && sw2e::xl::Extended()) {
    const auto incoming=ctx;sub_821618D8(ctx,base);
    const uint32_t motion=sw2e::edit::CustomMotion(ctx.r3.u32,base);ctx=incoming;
    if(motion==114) {ctx.r3.u64=2;return;}
  }
  if(IsToshiie(ctx,base,ctx.r3.u32)) {ctx.r3.u64=1;return;}
  __imp__sub_8232CFC8(ctx,base);
}
extern "C" REX_FUNC(sub_822334C8) {
  // Native special-description lookup has no entry for imported motion112.
  // Return native weapon-buff/horse IDs; the first string is scoped below
  // to Toshiie's exact XL wording. Other characters retain the native table.
  if(sw2e::xl::Extended() && ctx.r3.u32==112 && ctx.r4.u32<2) {
    ctx.r3.u64=ctx.r4.u32?1:5;return;
  }
  __imp__sub_822334C8(ctx,base);
}
extern "C" REX_FUNC(sub_822901F8) {
  const bool previous=toshiie_move_list;
  toshiie_move_list=IsToshiie(ctx,base,ctx.r7.u32);
  __imp__sub_822901F8(ctx,base);
  toshiie_move_list=previous;
}
void sw2e_xl_special1_text(PPCRegister& pointer) {
  if(toshiie_move_list && BuffDescription()) pointer.u64=BuffDescription();
}

namespace sw2e::xl {
void ProbeMoveList(PPCContext& ctx,uint8_t* base) {
  if(!Extended()) return;
  const auto incoming=ctx;
  constexpr uint32_t pool_global=0x825D20A4;
  const uint32_t original=REX_LOAD_U32(pool_global);
  const uint32_t fixture=REX_KERNEL_MEMORY()->SystemHeapAlloc(416*156);
  if(!fixture) return;
  std::memset(base+fixture,0,416*156);
  REX_STORE_U16(fixture+400*156,221);REX_STORE_U32(pool_global,fixture);
  uint32_t passed=0;
  // Preserve the complete native growth byte, including the skill bit.
  // Never replace a levelled character's chart with the level1 screenshot.
  for(uint32_t growth=0;growth<14;++growth) {
    REX_STORE_U8(fixture+400*156+84,growth);
    ctx=incoming;ctx.r3.u64=400;sub_8232CFC8(ctx,base);
    if(ctx.r3.u32==1) ++passed;
    ctx=incoming;ctx.r3.u64=400;sub_821628F0(ctx,base);
    if(ctx.r3.u32==growth) ++passed;
  }
  REX_STORE_U32(pool_global,original);
  for(uint32_t special=0;special<2;++special) {
    ctx=incoming;ctx.r3.u64=112;ctx.r4.u64=special;sub_822334C8(ctx,base);
    if(ctx.r3.u32==(special?1:5)) ++passed;
  }
  PPCRegister text{};text.u64=0x82031694;
  toshiie_move_list=true;sw2e_xl_special1_text(text);
  if(text.u32 && !std::strcmp(reinterpret_cast<char*>(base+text.u32),"Increase attack strength")) ++passed;
  toshiie_move_list=false;text.u64=0x82031694;sw2e_xl_special1_text(text);
  if(text.u32==0x82031694) ++passed;
  ctx=incoming;
  if(passed==32) REXLOG_WARN("SM2 XL Toshiie move-list probe: PASS 32/32 Normal type, growth preservation and special-description cases");
  else REXLOG_ERROR("SM2 XL Toshiie move-list probe: FAIL {}/32",passed);
}
}
