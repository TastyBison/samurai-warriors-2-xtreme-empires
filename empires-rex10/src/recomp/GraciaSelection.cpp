#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/AdditionalOfficerSlots.h"
#include "recomp/XlExtended.h"
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <cstring>
#include <rex/cvar.h>

REXCVAR_DEFINE_BOOL(sw2e_xl_test_all_six,false,"SM2/XL",
                    "Expose all six XL officers for the isolated combat test");

namespace sw2e::hooks {bool GuestRangeIsCommitted(uint8_t*,uint32_t,size_t,bool);}
namespace {
thread_local bool all_officers{};
constexpr uint32_t kCategory=2; // Native English G-I name bucket: Gracia.
}
// Add to final named-character buckets, not the415-entry source list.
// Extra officers coexist with all400 stock and15 custom officers. Test-only
// entries retain native identity/unlock data and respect deployment exclusions.
void sw2e_gracia_selection_bucket(PPCRegister& state) {
  if(!all_officers || !sw2e::officers::ExtraRecord()) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  const uint32_t s=state.u32;
  if(!sw2e::hooks::GuestRangeIsCommitted(base,s,25072,true)) return;
  const uint32_t excluded=REX_LOAD_U32(s+23404);
  if(excluded>415) return;
  for(uint32_t officer:{416u,417u,92u,93u}) {
    const bool test_officer=officer==92 || officer==93;
    if(test_officer ? !REXCVAR_GET(sw2e_xl_test_all_six) : !sw2e::officers::ExtraRecord(officer)) continue;
    const uint32_t category=test_officer?6:kCategory; // Sasaki/Shibata: S-T-U.
    bool skip=false;
    for(uint32_t i=0;i<excluded;++i) skip|=REX_LOAD_U32(s+21744+i*4)==officer;
    const uint32_t count_address=s+108+category*4;
    const uint32_t table=s+152+category*415*4;
    const uint32_t count=REX_LOAD_U32(count_address);
    if(count>=415) continue;
    for(uint32_t i=0;i<count;++i) skip|=REX_LOAD_U32(table+i*4)==officer;
    if(skip) continue;
    REX_STORE_U32(table+count*4,officer);REX_STORE_U32(count_address,count+1);
  }
}
void sw2e_gracia_named_class(PPCCRRegister& condition,PPCRegister& officer) {
  if(sw2e::officers::ExtraRecord(officer.u32) ||
     (REXCVAR_GET(sw2e_xl_test_all_six) && (officer.u32==92 || officer.u32==93))) {
    condition.lt=true;condition.eq=false;condition.gt=false;
  }
}
extern "C" REX_FUNC(sub_822D8AC8) {
  static uint32_t observed{};
  if(sw2e::officers::ExtraRecord() && observed++<16)
    REXLOG_WARN("SM2 Gracia selection builder: mode={} selected={}",ctx.r3.u32,ctx.r4.u32);
  const bool previous=all_officers;all_officers=true;
  __imp__sub_822D8AC8(ctx,base);all_officers=previous;
  static uint32_t test_traces{};
  if(test_traces++<4) {
    PPCContext probe=ctx;sub_8221FE48(probe,base);
    const uint32_t s=probe.r3.u32+11376;
    if(sw2e::hooks::GuestRangeIsCommitted(base,s,25072,false)) {
      uint32_t present=0;
      const uint32_t count=REX_LOAD_U32(s+108+6*4);
      for(uint32_t i=0;i<count && i<415;++i) {
        const uint32_t id=REX_LOAD_U32(s+152+6*415*4+i*4);
        if(id==92)present|=1;if(id==93)present|=2;
      }
      REXLOG_WARN("SM2 XL test roster: enabled={} Kojiro={} Katsuie={} ST-count={}",
                  REXCVAR_GET(sw2e_xl_test_all_six),bool(present&1),bool(present&2),count);
    }
  }
}
extern "C" REX_FUNC(sub_822CED40) {
  if(ctx.r3.u32==595 && sw2e::officers::ExtraRecord()) {ctx.r3.u64=kCategory;return;}
  if(ctx.r3.u32==596 && sw2e::officers::ExtraRecord(417)) {ctx.r3.u64=kCategory;return;}
  __imp__sub_822CED40(ctx,base);
}
namespace {
bool GraciaText(PPCContext& ctx,uint8_t* base,bool paired) {
  const uint32_t marker=ctx.r4.u32;
  const uint32_t officer=marker==32766?416:marker==32765?417:415;
  const char* text=officer==416?"Gracia":"Yoshimoto Imagawa";
  if(officer==415 || (paired && ctx.r5.u32!=marker) || !sw2e::officers::ExtraRecord(officer)) return false;
  const uint32_t output=ctx.r3.u32;
  const size_t bytes=std::strlen(text)+1;
  if(!sw2e::hooks::GuestRangeIsCommitted(base,output,bytes,true)) return false;
  std::memcpy(base+output,text,bytes);return true;
}
}
extern "C" REX_FUNC(sub_821A7A98) {
  if(GraciaText(ctx,base,true)) return;__imp__sub_821A7A98(ctx,base);
}
extern "C" REX_FUNC(sub_821A78A0) {
  if(GraciaText(ctx,base,false)) return;__imp__sub_821A78A0(ctx,base);
}
extern "C" REX_FUNC(sub_821A79C8) {
  if(GraciaText(ctx,base,false)) return;__imp__sub_821A79C8(ctx,base);
}

// Reverse lookup must include the new unitbase without scanning past the stock pool.
extern "C" REX_FUNC(sub_82193020) {
  if(ctx.r3.u32==595 && sw2e::officers::ExtraRecord()) {ctx.r3.u64=416;return;}
  if(ctx.r3.u32==596 && sw2e::officers::ExtraRecord(417)) {ctx.r3.u64=417;return;}
  __imp__sub_82193020(ctx,base);
}

#include "recomp/TerritorySetup.inc"
#include "recomp/ExtraCampaignImport.inc"

#include "recomp/CampaignBattleEligibility.inc"
