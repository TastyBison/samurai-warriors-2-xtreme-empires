// Territory editor has a different roster from Free Mode. Keep stock list
// storage intact; only its eligibility bytes and final selector are extended.
namespace {
constexpr uint32_t kTerritoryState=0x82750CA8;
uint32_t TerritoryStorage() {
  static const uint32_t address=REX_KERNEL_MEMORY()->SystemHeapAlloc(420+417*4+417*4);
  return address;
}
void TerritoryFlags(PPCRegister& pointer) {
  if(sw2e::officers::GraciaEnabled() && pointer.u32==kTerritoryState+151)
    if(const uint32_t address=TerritoryStorage()) pointer.u64=address;
}
}
#include "recomp/TerritorySetupHooks.inc"

extern "C" REX_FUNC(sub_82224B98) {
  __imp__sub_82224B98(ctx,base);
  if(!sw2e::officers::GraciaEnabled()) return;
  const uint32_t flags=TerritoryStorage();if(!flags) return;
  for(uint32_t officer:{416u,417u}) {
    const uint32_t record=sw2e::officers::ExtraRecord(officer);
    const bool available=record && REX_LOAD_U8(record+81)==0 &&
      ((REX_LOAD_U8(record+80)&127)==1 || (REX_LOAD_U8(record+80)&127)==2);
    REX_STORE_U8(flags+officer,available);
    if(available) REX_STORE_U32(kTerritoryState+7220,REX_LOAD_U32(kTerritoryState+7220)+1);
  }
}
extern "C" REX_FUNC(sub_823022C0) {
  // Only the general/lord choice built by the territory editor. Lieutenant
  // selection and unrelated officer selectors retain their original rules.
  if(sw2e::officers::GraciaEnabled() && uint32_t(ctx.lr)==0x822264F0 &&
     ctx.r4.u32==kTerritoryState+5548 && REX_LOAD_U8(kTerritoryState+148)<=3) {
    const uint32_t storage=TerritoryStorage();
    if(storage) {
      const uint32_t output=storage+420;uint32_t count=0;
      for(uint32_t i=0;i<415;++i) {
        const uint32_t id=REX_LOAD_U32(ctx.r4.u32+i*4);
        if(id<415 && REX_LOAD_U8(storage+id)) {REX_STORE_U32(output+4*count,id);++count;}
      }
      for(uint32_t id:{416u,417u})
        if(sw2e::officers::ExtraRecord(id) && REX_LOAD_U8(storage+id))
          {REX_STORE_U32(output+4*count,id);++count;}
      ctx.r4.u64=output;ctx.r5.u64=count;
    }
  }
  __imp__sub_823022C0(ctx,base);
}

namespace {thread_local uint32_t territory_query{};}
extern "C" REX_FUNC(sub_821668E8) {
  const uint32_t caller=uint32_t(ctx.lr),channel=ctx.r3.u32;
  const uint32_t predicate=ctx.r4.u32,arg1=ctx.r5.u32,arg2=ctx.r6.u32;
  const bool sorted=ctx.r7.u32!=0;
  territory_query=0;
  __imp__sub_821668E8(ctx,base);
  // Reopening/removing editor assignments must find the added generals too.
  const bool setup=caller==0x82224ED4 || caller==0x82224FC8 || caller==0x82227314 ||
                   caller==0x82227450 || caller==0x8222A890;
  // These native predicates enumerate stationed officers or a faction's active
  // generals. The station menu and scene casting use them too, not the editor
  // callers above. Keep their stock result storage/capacity, and evaluate the
  // original predicate for each separate extra record.
  bool campaign=false;
  switch(predicate) {
    case 0x821669D0:case 0x82166AA8:case 0x82166B60:case 0x82166BD0:
    case 0x82166C20:case 0x82166C88:case 0x82166CD8:case 0x82166D90:
    case 0x82166DE0:case 0x82166E30:case 0x82166E98:case 0x82166F00:
    case 0x82166F50:case 0x82167008:case 0x82167058:case 0x82167120:
    case 0x821671B8:case 0x82167268:case 0x82167300:campaign=true;break;
  }
  if(!sw2e::officers::GraciaEnabled() || channel>=415 || (!setup && !campaign) || (setup && channel!=0)) return;
  uint32_t count=ctx.r3.u32;
  const uint32_t storage=TerritoryStorage();if(!storage || count>415-channel) return;
  const uint32_t output=setup?storage+420+417*4:0x825BF330+channel*4;
  if(setup) for(uint32_t i=0;i<count;++i) REX_STORE_U32(output+4*i,REX_LOAD_U32(0x825BF330+4*i));
  const uint32_t capacity=setup?417:415-channel;
  const auto saved=ctx;
  for(uint32_t id:{416u,417u}) {
    const uint32_t record=sw2e::officers::ExtraRecord(id);
    if(!record || (REX_LOAD_U8(record+80)&127)==3) continue;
    bool accepted=true;
    if(predicate) {
      ctx=saved;ctx.r3.u64=id;ctx.r4.u64=arg1;ctx.r5.u64=arg2;
      REX_CALL_INDIRECT_FUNC(predicate);accepted=ctx.r3.u32!=0;
    }
    if(accepted && count<capacity) {REX_STORE_U32(output+4*count,id);++count;}
  }
  if(!setup && sorted && count>saved.r3.u32) {
    ctx=saved;ctx.r3.u64=output;ctx.r4.u64=count;ctx.r5.u64=0x82165130;ctx.r6.u64=0;ctx.r7.u64=0;
    sub_82165378(ctx,base);
  }
  ctx=saved;ctx.r3.u64=count;territory_query=setup?output:0;
}
extern "C" REX_FUNC(sub_821617C8) {
  if(territory_query) {ctx.r3.u64=territory_query;return;}
  __imp__sub_821617C8(ctx,base);
}
