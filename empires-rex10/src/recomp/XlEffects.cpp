#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include "recomp/XlEffectLayout.h"
#include "recomp/XlMusou.h"
#include "recomp/AdditionalOfficerSlots.h"
#include <array>
#include <fstream>
#include <vector>
#include <algorithm>
#if REX_PLATFORM_WIN32
#include <windows.h>
#endif

namespace {
thread_local PPCContext* last_projectile_context{};
uint32_t orb_batch_node{};
constexpr uint32_t kBatch = 0x82693A10;
#if REX_PLATFORM_WIN32
LONG CALLBACK TraceLowGuestFault(EXCEPTION_POINTERS* fault) {
  if (fault->ExceptionRecord->ExceptionCode != EXCEPTION_ACCESS_VIOLATION) return EXCEPTION_CONTINUE_SEARCH;
  const auto address = fault->ExceptionRecord->ExceptionInformation[1];
  const auto* memory = REX_KERNEL_MEMORY();
  const auto guest_base = reinterpret_cast<uintptr_t>(memory->virtual_membase());
  if (address < guest_base || address >= guest_base + 0x10000) return EXCEPTION_CONTINUE_SEARCH;
  static thread_local bool busy = false;
  if (busy) return EXCEPTION_CONTINUE_SEARCH;
  busy = true;
  if (last_projectile_context) {
    const auto& c = *last_projectile_context;
    REXLOG_ERROR("SM2 XL projectile fault: guest={:#x} lr={:#x} r3={:#x} r4={:#x} r11={:#x} r27={:#x} r31={:#x}",
                  address-guest_base, c.lr, c.r3.u32, c.r4.u32, c.r11.u32, c.r27.u32, c.r31.u32);
  }
  void* frames[20]{};
  const auto count = CaptureStackBackTrace(0, 20, frames, nullptr);
  for (uint32_t i = 0; i <= count; ++i) {
    const uintptr_t pc = i == 0 ? uintptr_t(fault->ExceptionRecord->ExceptionAddress) : uintptr_t(frames[i-1]);
    const PPCFuncMapping* closest = nullptr;
    uintptr_t distance = UINTPTR_MAX;
    for (auto* mapping = PPCFuncMappings; mapping->host; ++mapping) {
      const uintptr_t start = reinterpret_cast<uintptr_t>(mapping->host);
      if (pc >= start && pc-start < distance) { closest = mapping; distance = pc-start; }
    }
    if (closest && distance < 0x20000)
      REXLOG_ERROR("SM2 XL fault frame {}: host={:#x} near guest function={:#x} host_offset={:#x}",
                    i, pc, closest->guest, distance);
  }
  busy = false;
  return EXCEPTION_CONTINUE_SEARCH; // Diagnose only; never suppress the fault.
}
#endif
struct Recipe {
  uint32_t source{}, id{};
  std::array<uint32_t, 3> efb{}, flags{};
  uint8_t transform{}, gate{}, group{}, family{};
};
const std::vector<Recipe>& Recipes() {
  static const auto rows = [] {
#if REX_PLATFORM_WIN32
    AddVectoredExceptionHandler(1, TraceLowGuestFault);
#endif
    std::vector<Recipe> result;
    std::ifstream file("mods/xl-roster/effect-recipes.bin", std::ios::binary | std::ios::ate);
    if (!file || file.tellg() != std::streampos(8 + sw2e::xl::RecipeCount() * 36)) {
      REXLOG_ERROR("SM2 XL effects: recipe asset missing or wrong size");
      return result;
    }
    std::vector<uint8_t> bytes(static_cast<size_t>(file.tellg()));
    file.seekg(0); file.read(reinterpret_cast<char*>(bytes.data()), bytes.size());
    const auto u16 = [&](size_t p) { return uint32_t(bytes[p]) << 8 | bytes[p+1]; };
    const auto u32 = [&](size_t p) { return u16(p) << 16 | u16(p+2); };
    if (!file || u32(0) != 0x58465831 || u32(4) != sw2e::xl::RecipeCount()) return result;
    for (uint32_t i = 0; i < sw2e::xl::RecipeCount(); ++i) {
      const size_t p = 8 + i * 36;
      Recipe row;
      row.source = u16(p); row.id = u16(p+2);
      for (uint32_t j = 0; j < 3; ++j) {
        row.efb[j] = u32(p+4+j*4); row.flags[j] = u32(p+16+j*4);
        if (row.efb[j] < 395 || row.efb[j] >= sw2e::xl::EffectCount()) return std::vector<Recipe>{};
      }
      row.transform = bytes[p+28]; row.gate = bytes[p+29];
      row.group = bytes[p+30]; row.family = bytes[p+31];
      if (row.id != 131+i || row.group > 13 || row.transform > 1 || bytes[p+32] > 7)
        return std::vector<Recipe>{};
      result.push_back(row);
    }
    REXLOG_WARN("SM2 XL effects: {} private recipes ready, definitions396..{}", result.size(), sw2e::xl::EffectCount()-1);
    return result;
  }();
  return rows;
}
const Recipe* Find(uint32_t id) {
  if (!sw2e::xl::Extended() || id < 131 || id >= 131 + sw2e::xl::RecipeCount()) return nullptr;
  const auto& rows = Recipes();
  return rows.size() == sw2e::xl::RecipeCount() ? &rows[id-131] : nullptr;
}

bool ImportedMusouActor(uint32_t actor, uint8_t* base) {
  if (!actor || !sw2e::xl::Extended()) return false;
  const uint32_t motion = REX_LOAD_U32(actor + 980);
  return motion && ((REX_LOAD_U8(motion + 28)==115 && sw2e::officers::YoshimotoEnabled()) || sw2e::xl::MusouMotion(REX_LOAD_U8(motion + 28),
                                       sw2e::officers::GraciaEnabled()));
}

const Recipe* MusouRecipe(uint32_t requested, uint32_t actor, uint8_t* base) {
  const Recipe* recipe = Find(requested);
  if (!ImportedMusouActor(actor, base)) return recipe;
  const uint32_t source = recipe ? recipe->source : requested;
  const uint32_t selected = sw2e::xl::MusouRecipeSource(source, REX_LOAD_U8(actor + 1102));
  if (selected == UINT32_MAX) return recipe;
  const auto& rows = Recipes();
  const auto found = std::find_if(rows.begin(), rows.end(),
                                [selected](const Recipe& row) { return row.source == selected; });
  return found == rows.end() ? recipe : &*found;
}

thread_local bool musou_startup{};
uint32_t MusouStartupEffect(uint32_t native) {
  if (!musou_startup) return native;
  static const auto mapping = [] {
    std::array<std::array<uint32_t, 2>, 8> result{};
    std::array<uint8_t, 72> bytes{};
    std::ifstream file("mods/xl-roster/musou-effect-ids.bin", std::ios::binary | std::ios::ate);
    if (!file || file.tellg() != std::streampos(bytes.size())) return result;
    file.seekg(0); file.read(reinterpret_cast<char*>(bytes.data()), bytes.size());
    const auto u32 = [&](size_t p) { return uint32_t(bytes[p]) << 24 |
        uint32_t(bytes[p+1]) << 16 | uint32_t(bytes[p+2]) << 8 | bytes[p+3]; };
    if (!file || u32(0) != 0x584C4D46 || u32(4) != result.size()) return result;
    for (size_t i = 0; i < result.size(); ++i) {
      result[i] = {u32(8+i*8), u32(12+i*8)};
      if (result[i][1] < 396 || result[i][1] >= sw2e::xl::EffectCount()) return decltype(result){};
    }
    return result;
  }();
  for (const auto& row : mapping) if (native == row[0] && row[1]) return row[1];
  return native;
}

// Native821B066C/821B0898 and XL88180DC0/88180E78 add this
// owner-derived bit to every recipe output. Effect time policy821B2968
// treats0x200 as exempt from Musou's fractional slowdown.
uint32_t EffectOwnerFlags(PPCContext& ctx,uint8_t* base,uint32_t actor) {
  if(!actor)return 0;
  const auto saved=ctx;
  ctx.r3.u64=actor;sub_82157148(ctx,base);
  uint32_t result=ctx.r3.u32;
  // Preserve the native body60 proxy's owning-actor lookup.
  if(REX_LOAD_U32(actor+988)==60) {
    const uint32_t owner=REX_LOAD_U32(actor+1372);
    if(owner) {ctx=saved;ctx.r3.u64=owner;sub_82157148(ctx,base);result=ctx.r3.u32;}
  }
  ctx=saved;return result?0x200u:0u;
}

uint32_t CreateOrbInstance(PPCContext& ctx, uint8_t* base, const Recipe& recipe, uint32_t owner_flags) {
  // XL family17 uses the same 64 instance records as the native batching
  // renderer, but its family pointer needs a private slot beyond native0..15.
  const auto saved = ctx;
  if (!orb_batch_node) {
    ctx.r3.u64 = recipe.efb[0]; ctx.r4.u64 = saved.r7.u32;
    ctx.r5.u64 = saved.r8.u32; ctx.r6.u64 = recipe.flags[0] | 0x20000000 | owner_flags;
    sub_821B83E8(ctx, base);
    orb_batch_node = ctx.r3.u32;
  }
  ctx = saved;
  if (!orb_batch_node) return 0;
  uint32_t index = REX_LOAD_U32(kBatch + 68);
  if (index >= 64) return 0;
  const uint32_t record = kBatch + 72 + index * 32;
  if (REX_LOAD_U8(record + 29)) return 0;
  REX_STORE_U8(record + 29, 1);
  const uint32_t available = REX_LOAD_U32(kBatch + 64);
  REX_STORE_U32(kBatch + 64, available ? available - 1 : 0);
  uint32_t next = index + 1;
  while (next < 64 && REX_LOAD_U8(kBatch + 72 + next*32 + 29)) ++next;
  REX_STORE_U32(kBatch + 68, next);
  REX_STORE_U32(record, saved.r7.u32);
  REX_STORE_U32(record + 4, saved.r8.u32);
  REX_STORE_U8(record + 31, 17);
  return record;
}
}

extern "C" REX_FUNC(sub_82119728) {
  const bool previous = musou_startup;
  musou_startup = ImportedMusouActor(ctx.r3.u32, base);
  __imp__sub_82119728(ctx, base);
  musou_startup = previous;
}
extern "C" REX_FUNC(sub_821B82C8) {
  ctx.r3.u64 = MusouStartupEffect(ctx.r3.u32);
  __imp__sub_821B82C8(ctx, base);
}
extern "C" REX_FUNC(sub_821B8508) {
  ctx.r4.u64 = MusouStartupEffect(ctx.r4.u32);
  __imp__sub_821B8508(ctx, base);
}
extern "C" REX_FUNC(sub_821BA228) {
  ctx.r3.u64 = MusouStartupEffect(ctx.r3.u32);
  __imp__sub_821BA228(ctx, base);
}

void sw2e::xl::TraceProjectileContext(PPCContext& ctx) { last_projectile_context = &ctx; }

void sw2e::xl::ProbeEffects() {
  const auto& rows = Recipes();
  if (rows.size() == RecipeCount())
    REXLOG_WARN("SM2 XL effect recipe probe: PASS {}/{} private recipes", rows.size(), RecipeCount());
  else REXLOG_ERROR("SM2 XL effect recipe probe: FAIL {}/{}", rows.size(), RecipeCount());
}

void sw2e_xl_effect_skip_native_remap(PPCCRRegister& condition, PPCRegister& recipe) {
  // Native projectile colour remapping has only stock recipe entries. Our
  // private recipes already point to the matching XL definition, so never
  // index the stock remap array using these new IDs.
  if (Find(recipe.u32)) condition.eq = true;
}

void sw2e_xl_orb_batch_draw(PPCRegister& node, PPCRegister& index) {
  if (sw2e::xl::Extended() && index.u32 == 17*4) node.u64 = orb_batch_node;
}
void sw2e_xl_orb_batch_transform(PPCRegister& node, PPCRegister& family_address) {
  auto* base = REX_KERNEL_MEMORY()->virtual_membase();
  if (sw2e::xl::Extended() && REX_LOAD_U8(family_address.u32) == 17) node.u64 = orb_batch_node;
}
extern "C" REX_FUNC(sub_821AFCF0) {
  orb_batch_node = 0;
  __imp__sub_821AFCF0(ctx, base);
}
extern "C" REX_FUNC(sub_821B0498) {
  __imp__sub_821B0498(ctx, base);
  if (!sw2e::xl::Extended() || !orb_batch_node) return;
  bool active = false;
  for (uint32_t i = 0; i < 64; ++i) {
    const uint32_t record = kBatch + 72 + i*32;
    if (REX_LOAD_U8(record+29) && REX_LOAD_U8(record+31) == 17) { active = true; break; }
  }
  if (!active) {
    REX_STORE_U32(orb_batch_node + 56, REX_LOAD_U32(orb_batch_node + 56) | 8);
    orb_batch_node = 0;
  }
}

extern "C" REX_FUNC(sub_821B0630) {
  const auto* recipe = MusouRecipe(ctx.r3.u32, ctx.r9.u32, base);
  if (!recipe) { __imp__sub_821B0630(ctx, base); return; }
  const auto saved = ctx;
  const uint32_t position = saved.r7.u32, transform = saved.r8.u32;
  for (uint32_t output : {saved.r4.u32, saved.r5.u32, saved.r6.u32})
    if (output) REX_STORE_U32(output, 0);
  if (!position) return;
  const uint32_t owner_flags=EffectOwnerFlags(ctx,base,saved.r9.u32);
  // Native foreground owners also bypass the spatial effect gate.
  if(!owner_flags) {
    ctx.r3.u64 = recipe->gate; ctx.r4.u64 = position;
    sub_821B6DC8(ctx, base);
    if (!ctx.r3.u32) { ctx = saved; return; }
  }
  const uint32_t old_group = REX_LOAD_U32(0x82579AE0);
  REX_STORE_U32(0x82579AE0, recipe->group);
  uint32_t created = 0;
  if (recipe->family == 17) {
    ctx=saved;
    const uint32_t record = CreateOrbInstance(ctx, base, *recipe, owner_flags);
    if (saved.r6.u32) REX_STORE_U32(saved.r6.u32, record);
    created = record ? 1 : 0;
  }
  for (uint32_t i = 0; i < 2; ++i) {
    if (recipe->family == 17 && i == 0) continue;
    if (recipe->efb[i] == 395) continue;
    ctx = saved;
    ctx.r3.u64 = recipe->efb[i]; ctx.r4.u64 = position;
    ctx.r5.u64 = transform; ctx.r6.u64 = recipe->flags[i] | owner_flags;
    // Render XL's own definitions as individual native attached effects.
    // This avoids indexing Empires' 16-entry batching cache with XL family17.
    // Persistent nodes use the same r4/r5 outputs and native821B0280 cleanup
    // as ordinary projectiles; the batching-record output remains null.
    sub_821B83E8(ctx, base);
    const uint32_t node = ctx.r3.u32;
    if (node) ++created;
    const uint32_t output = i ? saved.r5.u32 : saved.r4.u32;
    if ((recipe->flags[i] & 1) && output) REX_STORE_U32(output, node);
  }
  if (recipe->efb[2] != 395) {
    ctx = saved;
    ctx.r3.u64 = recipe->efb[2]; ctx.r4.u64 = position;
    ctx.r5.u64 = recipe->transform ? transform : 0;
    ctx.r6.u64 = recipe->flags[2] | owner_flags;
    sub_821B6BE0(ctx, base);
    if (ctx.r3.u32) ++created;
  }
  REX_STORE_U32(0x82579AE0, old_group);
  static std::array<bool, 64> logged{};
  if (!logged[recipe->id-131]) {
    logged[recipe->id-131] = true;
    REXLOG_WARN("SM2 XL projectile effect: recipe={} XL={} EFB={}/{}/{} created={}",
                recipe->id, recipe->source, recipe->efb[0], recipe->efb[1], recipe->efb[2], created);
  }
  ctx = saved;
}
