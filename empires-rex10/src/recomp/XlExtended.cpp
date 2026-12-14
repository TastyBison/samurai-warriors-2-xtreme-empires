#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include "recomp/NewOfficerWeapons.h"
#include "recomp/XlEffectLayout.h"
#include "recomp/GraciaEffectLayout.h"
#include "recomp/XlOrbs.h"
#include "recomp/AdditionalOfficerSlots.h"
#include "recomp/YoshimotoEffectLayout.h"
#include <rex/cvar.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <array>
#include <cstring>
#include <bit>
#include <fstream>
#include <vector>
#include <unordered_map>

REXCVAR_DEFINE_BOOL(sw2e_xl_extended, false, "SM2/XL",
                    "Enable private Toshiie/Motochika body, motion and weapon caches");
REXCVAR_DEFINE_BOOL(sw2e_xl_asset_probe, false, "SM2/XL",
                    "Run native resource-parser checks for the private XL bodies and weapons");

void sw2e_xl_equipment_attach(PPCCRRegister&, PPCRegister&);
void sw2e_xl_equipment_attach_reload(PPCCRRegister&, PPCRegister&);
void sw2e_xl_attachment_mode(PPCRegister&, PPCRegister&, PPCRegister&, PPCRegister&, PPCRegister&);

namespace sw2e::xl {
enum class Pool { body, motion, weapon, pending, lookup, effect, equipment_status, effect_fallback };
struct Storage {
  std::array<uint32_t, 8> pools{};
  uint32_t bodies{}, motions{}, weapons{};
};
constexpr std::array<uint32_t, 8> original{
    0x8278C0A0, 0x8278E8D0, 0x8277F440, 0x8275FEB8, 0x827815B0, 0x8270ED88, 0x825BEDD0, 0x8250F158};
constexpr std::array<uint32_t, 8> old_size{64 * 160, 106 * 208 + 16, 214 * 40, 214 * 16, 214 * 8, 395 * 4, 141, 395 * 4};
unsigned BodyCount(){return sw2e::officers::YoshimotoEnabled()?70:sw2e::officers::GraciaEnabled()?69:68;}
unsigned MotionCount(){return sw2e::officers::YoshimotoEnabled()?116:sw2e::officers::GraciaEnabled()?115:114;}
unsigned WeaponCount(){return sw2e::officers::YoshimotoEnabled()?255:sw2e::officers::GraciaEnabled()?254:246;}
unsigned EquipmentCount(){return sw2e::officers::YoshimotoEnabled()?157:sw2e::officers::GraciaEnabled()?153:149;}
unsigned EffectCount(){return sw2e::officers::YoshimotoEnabled()?kYoshimotoEffectCount:sw2e::officers::GraciaEnabled()?kGraciaEffectCount:kEffectCount;}
unsigned RecipeCount(){return sw2e::officers::YoshimotoEnabled()?kYoshimotoRecipeCount:sw2e::officers::GraciaEnabled()?kGraciaRecipeCount:kRecipeCount;}

const Storage& Assets() {
  static const Storage storage = [] {
    Storage result;
    const std::array<uint32_t,8> new_size{BodyCount()*160,MotionCount()*208,WeaponCount()*40,WeaponCount()*16,WeaponCount()*8,EffectCount()*4,EquipmentCount(),EffectCount()*4};
    auto* memory = REX_KERNEL_MEMORY();
    auto* base = memory->virtual_membase();
    auto read = [&](const char* name, uint32_t size) {
      std::ifstream file(name, std::ios::binary | std::ios::ate);
      if (!file || file.tellg() != std::streampos(size)) return 0u;
      std::vector<uint8_t> bytes(size);
      file.seekg(0);
      if (!file.read(reinterpret_cast<char*>(bytes.data()), size)) return 0u;
      const uint32_t address = memory->SystemHeapAlloc(size);
      if (address) std::memcpy(base + address, bytes.data(), size);
      return address;
    };
    result.bodies = read("mods/xl-roster/body-descriptors.bin", BodyCount() * 16);
    result.motions = read("mods/xl-roster/motion-descriptors.bin", MotionCount() * 12);
    result.weapons = read("mods/xl-roster/weapon-descriptors.bin", WeaponCount() * 16);
    if (!result.bodies || !result.motions || !result.weapons) {
      REXLOG_ERROR("SM2 XL: extended roster descriptors missing; cache extension disabled");
      return Storage{};
    }
    for (uint32_t i = 0; i < result.pools.size(); ++i) {
      result.pools[i] = memory->SystemHeapAlloc(new_size[i]);
      if (!result.pools[i]) return Storage{};
      std::memset(base + result.pools[i], 0, new_size[i]);
      std::memcpy(base + result.pools[i], base + original[i], old_size[i]);
    }
    REXLOG_WARN("SM2 XL: private caches ready: 68 bodies, extra motions112/113, 246 weapon models");
    return result;
  }();
  return storage;
}
struct ChestEffects { uint32_t position{}; std::array<uint32_t, 2> nodes{}; };
std::unordered_map<uint32_t, ChestEffects> chest_effects, rage_effects;
bool Extended() { return REXCVAR_GET(sw2e_xl_extended) && Assets().bodies; }
void Relocate(PPCRegister& pointer, Pool kind) {
  if (!Extended()) return;
  const auto i = static_cast<uint32_t>(kind);
  // Only exact materialized base addresses are redirected. Actor pointers,
  // descriptor pointers and neighbouring runtime globals are not touched.
  if (pointer.u32 == original[i]) pointer.u64 = Assets().pools[i];
}

void PrepareActor(PPCContext& ctx, uint8_t* base) {
  if (!Extended()) return;
  if(sw2e::edit::PrepareCustomActor(ctx,base)) return;
  // Battle setup selects the generic body independently of the action slot.
  // Identify the imported officer by its private motion before replacing all
  // three constructor arguments; checking only the requested body misses the
  // actual battle path even though a direct resource probe succeeds.
  const uint32_t requested_motion = ctx.r5.u32;
  const uint32_t model = requested_motion == 115 && sw2e::officers::YoshimotoEnabled() ? 69 : requested_motion == 112 ? 66 : requested_motion == 113 ? 67 : requested_motion == 114 && sw2e::officers::GraciaEnabled() ? 68 : ctx.r4.u32;
  if (model != 66 && model != 67 && !(model==68 && sw2e::officers::GraciaEnabled()) && !(model==69 && sw2e::officers::YoshimotoEnabled())) return;
  const auto incoming = ctx;
  const uint32_t motion = model == 69 ? 115 : model == 66 ? 112 : model==68 ? 114 : 113;
  const uint32_t first_template = model == 69 ? 153 : model == 66 ? 141 : model==68 ? 149 : 145;
  const uint32_t old_template = incoming.r6.u32 & 255;
  const uint32_t tier = old_template >= first_template && old_template < first_template + 4
      ? old_template - first_template
      : old_template == 120 ? 3 : old_template % 4;
  const uint32_t equipment = first_template + tier;
  ctx.r3.u64 = model; ctx.r4.u64 = 0; ctx.r5.u64 = 1; ctx.r6.u64 = 0;
  sub_8222F268(ctx, base);
  ctx = incoming; ctx.r3.u64 = model; ctx.r4.u64 = 1;
  sub_8222F3B8(ctx, base);
  ctx = incoming; ctx.r3.u64 = motion; ctx.r4.u64 = 1; ctx.r5.u64 = 1;
  sub_82233830(ctx, base);
  ctx = incoming; ctx.r3.u64 = motion;
  sub_822338F8(ctx, base);
  ctx = incoming; ctx.r3.u64 = equipment; ctx.r4.u64 = 1;
  sub_8215CFF8(ctx, base);
  ctx = incoming; ctx.r3.u64 = equipment; ctx.r4.u64 = uint32_t(-1); ctx.r5.u64 = 0;
  sub_8215D5B0(ctx, base);
  ctx = incoming;
  ctx.r4.u64 = model;
  ctx.r5.u64 = motion;
  ctx.r6.u64 = equipment;
  REXLOG_WARN("SM2 XL: prepared body={} motion={} equipment={} (requested body={} motion={})",
              model, motion, equipment, incoming.r4.u32, requested_motion);
}
void ProbeAssets(PPCContext& ctx, uint8_t* base) {
  if (!Extended() || !REXCVAR_GET(sw2e_xl_asset_probe)) return;
  static bool ran = false;
  if (ran) return;
  ran = true;
  // Exercise both native bounds records for every private weapon model.
  // The old transform-index hook changed props234..245 to sentinel246,
  // causing native8215E2C0 to pass null to8215D670 at mission startup.
  const auto before_bounds = ctx;
  const uint32_t transform_table = REX_LOAD_U32(0x825BEE64);
  const uint32_t transform_count = REX_LOAD_U32(0x825BEE68);
  const uint32_t bounds_fixture = REX_KERNEL_MEMORY()->SystemHeapAlloc(176);
  uint32_t transform_passed = 0;
  if (transform_table && transform_count >= 246 && bounds_fixture) {
    for (uint32_t model = 214; model < 246; ++model) {
      for (uint32_t half = 0; half < 2; ++half) {
        const uint32_t row = transform_table + model * 48 + half * 24;
        std::memset(base + bounds_fixture, 0, 176);
        ctx = before_bounds;
        ctx.r3.u64 = bounds_fixture; ctx.r4.u64 = row;
        sub_8215D670(ctx, base);
        if (std::memcmp(base + bounds_fixture, base + row, 12) == 0 &&
            std::memcmp(base + bounds_fixture + 16, base + row + 12, 12) == 0)
          ++transform_passed;
      }
    }
  }
  ctx = before_bounds;
  if (transform_passed == 64)
    REXLOG_WARN("SM2 XL weapon bounds probe: PASS 64/64 private attachment records; table_count={}", transform_count);
  else REXLOG_ERROR("SM2 XL weapon bounds probe: FAIL {}/64; table={:#x} count={}", transform_passed, transform_table, transform_count);
  const uint32_t equipment_table = REX_LOAD_U32(0x825BEE60);
  uint32_t mode_passed = 0;
  for (uint32_t tier = 0; tier < 4; ++tier) {
    for (uint32_t slot = 0; slot < 4; ++slot) {
      PPCRegister row{}, variant{}, index{}, auxiliary{}, second{};
      row.u64 = equipment_table + (141 + tier) * 32;
      index.u64 = slot; auxiliary.u64 = 0xdead; second.u64 = 0xbeef;
      sw2e_xl_attachment_mode(row, variant, index, auxiliary, second);
      if (auxiliary.u32 == (slot >= 2) && second.u32 == (slot == 1)) ++mode_passed;
      variant.u64 = 1; auxiliary.u64 = 0xdead; second.u64 = 0xbeef;
      sw2e_xl_attachment_mode(row, variant, index, auxiliary, second);
      if (auxiliary.u32 == 0xdead && second.u32 == 0xbeef) ++mode_passed;
    }
  }
  if (mode_passed == 32) REXLOG_WARN("SM2 XL attachment mode7 probe: PASS 32/32 donor routing and native-mode preservation cases");
  else REXLOG_ERROR("SM2 XL attachment mode7 probe: FAIL {}/32", mode_passed);
  ProbeWeapons(ctx, base);
  ProbeMoveList(ctx, base);
  ProbeRage(ctx, base);
  ProbeEffects();
  // Reproduce the exact event-initializer lookup implicated by the XXXY
  // crash, using empty event lists so this needs no scene/render context.
  const auto before_fallback_probe = ctx;
  const uint32_t fallback_fixture = REX_KERNEL_MEMORY()->SystemHeapAlloc(1024);
  if (fallback_fixture) {
    std::memset(base + fallback_fixture, 0, 1024);
    uint32_t checked = 0;
    for (uint32_t effect = 396; effect < EffectCount(); ++effect) {
      REX_STORE_U32(fallback_fixture + 36, effect);
      ctx = before_fallback_probe;
      ctx.r3.u64 = fallback_fixture; ctx.r4.u64 = fallback_fixture + 512;
      sub_821BB018(ctx, base);
      ++checked;
    }
    REXLOG_WARN("SM2 XL event fallback probe: PASS {}/{} private effect IDs", checked, EffectCount()-396);
    ctx = before_fallback_probe;
  } else REXLOG_ERROR("SM2 XL event fallback probe: allocation failed");
  uint32_t bounds_passed = 0;
  for (auto hook : {sw2e_xl_equipment_attach, sw2e_xl_equipment_attach_reload}) {
    for (uint32_t id = 140; id <= 149; ++id) {
      PPCCRRegister condition{};
      condition.lt = id < 141; condition.eq = id == 141; condition.gt = id > 141;
      PPCRegister equipment{}; equipment.u64 = id;
      hook(condition, equipment);
      if (condition.lt == (id < 149) && equipment.u32 == id) ++bounds_passed;
    }
  }
  if (bounds_passed == 20) REXLOG_WARN("SM2 XL equipment bounds probe: PASS 20/20 initial/reload boundary cases");
  else REXLOG_ERROR("SM2 XL equipment bounds probe: FAIL {}/20", bounds_passed);
  const auto incoming = ctx;
  for (uint32_t model : {66u,67u}) {
    ctx = incoming;
    // Exercise the same generic-body/private-motion combination used by battle
    // setup, rather than bypassing selection with a preselected imported body.
    ctx.r3.u64 = 0; ctx.r4.u64 = 2; ctx.r5.u64 = model == 66 ? 112 : 113; ctx.r6.u64 = 110;
    PrepareActor(ctx, base);
    if (ctx.r4.u32 != model || ctx.r5.u32 != (model == 66 ? 112u : 113u))
      REXLOG_ERROR("SM2 XL: constructor selection probe failed for body={}", model);
    const auto selected = ctx;
    const uint32_t fixture = REX_KERNEL_MEMORY()->SystemHeapAlloc(4096);
    if (fixture) {
      std::memset(base + fixture, 0, 4096);
      ctx = incoming;
      ctx.r3.u64 = fixture; ctx.r4.u64 = 30;
      ctx.r5.u64 = model == 66 ? 112 : 113; ctx.r6.u64 = 110;
      ctx.r7.u64 = 0; ctx.r8.u64 = 0; ctx.r9.u64 = 0; ctx.r10.u64 = 0;
      sub_82154E20(ctx, base);
      uint32_t class_passed = 0;
      for (uint32_t candidate : {30u, 60u, 61u, 62u, 63u, 66u, 67u}) {
        REX_STORE_U32(fixture + 988, candidate);
        ctx = incoming; ctx.r3.u64 = fixture;
        sub_8212B370(ctx, base);
        const uint32_t expected = candidate == 30 || candidate == 66 || candidate == 67;
        if (ctx.r3.u32 == expected) ++class_passed;
        else REXLOG_ERROR("SM2 XL actor-class probe: body={} expected={} actual={}",
                           candidate, expected, ctx.r3.u32);
      }
      REX_STORE_U32(fixture + 988, model);
      if (class_passed == 7) REXLOG_WARN("SM2 XL actor-class probe: PASS 7/7 native officer/special classifications");
      const uint32_t selected_body = REX_LOAD_U32(fixture + 988);
      const uint32_t motion_state = REX_LOAD_U32(fixture + 980);
      const uint32_t selected_motion = motion_state ? REX_LOAD_U8(motion_state + 28) : 255;
      const uint32_t selected_equipment = REX_LOAD_U8(fixture + 1056);
      if (model == 67 && motion_state) {
        const uint32_t controls = REX_LOAD_U32(motion_state + 8);
        const uint32_t stats = 0x825AD190;
        const uint16_t old_index = REX_LOAD_U16(fixture + 1092);
        const uint16_t old_musou = REX_LOAD_U16(stats + 8);
        const uint32_t old_control = REX_LOAD_U32(fixture + 1248);
        uint32_t passed = 0;
        for (uint32_t state : {203u, 204u}) {
          const uint32_t attack = controls ? REX_LOAD_U32(controls + state*32 + 20) : 0;
          const int cost = attack ? SpecialMusouCost(REX_LOAD_U32(attack + 40), REX_LOAD_U32(attack + 44)) : 0;
          if (cost != (state == 203 ? 70 : 40)) {
            REXLOG_ERROR("SM2 XL Musou probe: state={} donor cost={} unexpected", state, cost);
            continue;
          }
          for (int amount : {0, cost-1}) {
            REX_STORE_U16(fixture + 1092, 0);
            REX_STORE_U16(stats + 8, amount);
            ctx = incoming; ctx.r3.u64 = fixture; ctx.r4.u64 = state;
            sub_8211CEC8(ctx, base);
            if (REX_LOAD_U32(fixture + 1248) == old_control && REX_LOAD_U16(stats + 8) == amount) ++passed;
          }
        }
        REX_STORE_U16(fixture + 1092, old_index);
        REX_STORE_U16(stats + 8, old_musou);
        if (passed == 4) REXLOG_WARN("SM2 XL Musou probe: PASS 4/4 low-gauge rejections; R1+X=70 R1+Y=40");
        else REXLOG_ERROR("SM2 XL Musou probe: FAIL {}/4", passed);
      }
      if (selected_body == model && selected_motion == (model == 66 ? 112u : 113u) &&
          selected_equipment == (model == 66 ? 143u : 147u))
        REXLOG_WARN("SM2 XL native constructor probe: PASS body={} motion={} equipment={}",
                    selected_body, selected_motion, selected_equipment);
      else REXLOG_ERROR("SM2 XL native constructor probe: FAIL body={} motion={} equipment={}",
                         selected_body, selected_motion, selected_equipment);
    } else REXLOG_ERROR("SM2 XL native constructor probe: allocation failed");
    ctx = selected;
    const uint32_t motion = model == 69 ? 115 : model == 66 ? 112 : model==68 ? 114 : 113;
    const uint32_t body = Assets().pools[static_cast<uint32_t>(Pool::body)] + model * 160;
    const uint32_t action = Assets().pools[static_cast<uint32_t>(Pool::motion)] + motion * 208;
    REXLOG_WARN("SM2 XL native asset probe: model={} parsed={} render_resource={:#x} bones={} motion={} flags={:#x} states={:#x}",
                model, REX_LOAD_U32(body + 24), REX_LOAD_U32(body + 52), REX_LOAD_U16(body + 74), motion,
                REX_LOAD_U32(action + 80), REX_LOAD_U32(action + 72));
    const uint32_t equipment = model == 66 ? 143 : 147;
    const uint32_t row = REX_LOAD_U32(0x825BEE60) + equipment * 32;
    REXLOG_WARN("SM2 XL equipment probe: template={} address={:#x} header={:#x}", equipment, row, REX_LOAD_U32(row));
    for (uint32_t slot = 0; slot < 8; ++slot) {
      const uint32_t weapon = REX_LOAD_U8(row + 3 + slot * 2);
      if (weapon == 255) continue;
      const uint32_t mesh = Assets().pools[static_cast<uint32_t>(Pool::weapon)] + weapon * 40;
      REXLOG_WARN("SM2 XL attachment probe: model={} slot={} weapon={} bone={} render_resource={:#x}",
                  model, slot, weapon, REX_LOAD_U8(row + 4 + slot * 2), REX_LOAD_U32(mesh + 8));
    }
  }
  ctx = incoming;
}

static void StopAttachedBuff(PPCContext& ctx, uint8_t* base, uint32_t actor,
                             std::unordered_map<uint32_t, ChestEffects>& effects, uint32_t first) {
  const auto found = effects.find(actor);
  if (found == effects.end()) return;
  const auto saved = ctx;
  const uint32_t group = REX_LOAD_U32(0x82579AE0);
  for (uint32_t i = 0; i < 2; ++i) {
    const uint32_t node = found->second.nodes[i];
    // The effect pool recycles nodes. Never retire a node which has since
    // become a different effect or belongs to another attachment position.
    if (!node || REX_LOAD_U32(node + 36) != first + i ||
        REX_LOAD_U32(node + 240) != found->second.position) continue;
    REX_STORE_U32(0x82579AE0, i == 0 ? 3 : 0);
    ctx = saved; ctx.r3.u64 = node;
    sub_821B7238(ctx, base);
  }
  REX_STORE_U32(0x82579AE0, group);
  ctx = saved;
  effects.erase(found);
}
static void StartAttachedBuff(PPCContext& ctx, uint8_t* base, uint32_t actor,
                              std::unordered_map<uint32_t, ChestEffects>& active, uint32_t first) {
  if (!Extended()) return;
  StopAttachedBuff(ctx, base, actor, active, first);
  const auto saved = ctx;
  ctx.r3.u64 = actor; ctx.r4.u64 = 0;
  sub_82154AB8(ctx, base);
  const uint32_t position = ctx.r3.u32 + 48;
  ChestEffects effects{position};
  const uint32_t group = REX_LOAD_U32(0x82579AE0);
  for (uint32_t i = 0; i < 2; ++i) {
    if (!REX_LOAD_U32(Assets().pools[static_cast<uint32_t>(Pool::effect)] + (first + i) * 4)) continue;
    REX_STORE_U32(0x82579AE0, i == 0 ? 3 : 0);
    ctx = saved;
    ctx.r3.u64 = first + i; ctx.r4.u64 = position;
    ctx.r5.u64 = 0; ctx.r6.u64 = 9;
    sub_821B83E8(ctx, base);
    effects.nodes[i] = ctx.r3.u32;
  }
  REX_STORE_U32(0x82579AE0, group);
  ctx = saved;
  active[actor] = effects;
  REXLOG_WARN("SM2 XL: attached buff effects first={} actor={:#x} nodes={:#x}/{:#x}",
              first, actor, effects.nodes[0], effects.nodes[1]);
}
// Preserve the existing Katsuie pair. XL88196130 aura29 dispatches220/219;
// XL88194A28 uses the chest transform (+48), groups3/0 and flags9.
void StopChest(PPCContext& ctx, uint8_t* base, uint32_t actor) {
  StopAttachedBuff(ctx, base, actor, chest_effects, 396);
}
void StartChest(PPCContext& ctx, uint8_t* base, uint32_t actor) {
  StartAttachedBuff(ctx, base, actor, chest_effects, 396);
}
struct GraciaEffect { uint32_t node{}, position{}, id{}; };
std::unordered_map<uint32_t,GraciaEffect> gracia_symbols,gracia_shields;
// Guest angle vectors remain valid until the effect pool retires all nodes.
std::unordered_map<uint32_t,uint32_t> gracia_symbol_angles;
static void StopGraciaNode(PPCContext& ctx,uint8_t* base,uint32_t actor,
                           std::unordered_map<uint32_t,GraciaEffect>& effects) {
  const auto it=effects.find(actor);if(it==effects.end())return;
  const auto node=it->second;const auto saved=ctx;
  if(node.node && REX_LOAD_U32(node.node+36)==node.id &&
     REX_LOAD_U32(node.node+240)==node.position) {
    const uint32_t group=REX_LOAD_U32(0x82579AE0);
    REX_STORE_U32(0x82579AE0,0);
    ctx.r3.u64=node.node;sub_821B7238(ctx,base);
    REX_STORE_U32(0x82579AE0,group);
  }
  ctx=saved;effects.erase(it);
}
static void StartGraciaNode(PPCContext& ctx,uint8_t* base,uint32_t actor,
                            std::unordered_map<uint32_t,GraciaEffect>& effects,
                            uint32_t id,uint32_t flags) {
  if(!Extended() || !sw2e::officers::GraciaEnabled())return;
  if(effects.contains(actor))return;
  const auto saved=ctx;ctx.r3.u64=actor;ctx.r4.u64=0;
  sub_82154AB8(ctx,base);const uint32_t position=ctx.r3.u32+48;
  const uint32_t group=REX_LOAD_U32(0x82579AE0);
  REX_STORE_U32(0x82579AE0,0);
  uint32_t angles=0;
  if(id==451) {
    auto& storage=gracia_symbol_angles[actor];
    if(!storage)storage=REX_KERNEL_MEMORY()->SystemHeapAlloc(16);
    angles=storage;
    if(!angles){REX_STORE_U32(0x82579AE0,group);ctx=saved;return;}
    std::memset(base+angles,0,16);
  }
  ctx=saved;ctx.r3.u64=id;ctx.r4.u64=position;ctx.r5.u64=angles;ctx.r6.u64=flags;
  // XL88188860 corresponds to the angle-vector constructor821B82C8.
  if(angles)sub_821B82C8(ctx,base);else sub_821B83E8(ctx,base);
  if(ctx.r3.u32)effects[actor]={ctx.r3.u32,position,id};
  REX_STORE_U32(0x82579AE0,group);ctx=saved;
}
void StopGraciaEffects(PPCContext& ctx,uint8_t* base,uint32_t actor) {
  StopGraciaNode(ctx,base,actor,gracia_symbols);
  StopGraciaNode(ctx,base,actor,gracia_shields);
}
void StartGraciaShield(PPCContext& ctx,uint8_t* base,uint32_t actor) {
  StopGraciaNode(ctx,base,actor,gracia_shields);
  // XL aura26 -> EFB241, native88195430 flags265, chest position.
  StartGraciaNode(ctx,base,actor,gracia_shields,452,265);
}
void UpdateGraciaEffects(PPCContext& ctx,uint8_t* base,uint32_t actor) {
  const uint32_t motion=actor?REX_LOAD_U32(actor+980):0;
  const uint32_t control=actor?REX_LOAD_U32(actor+1248):0;
  if(!Extended() || !sw2e::officers::GraciaEnabled() || !motion ||
     REX_LOAD_U8(motion+28)!=114 || !control) {
    StopGraciaEffects(ctx,base,actor);return;
  }
  // XL88133090..881330B8 aura24: control flags24 bit28. Entry71
  // carries the donor sound116 at frame10; it uses the normal sound scheduler.
  if(REX_LOAD_U32(control+24)&0x10000000) {
    const bool existing=gracia_symbols.contains(actor);
    StartGraciaNode(ctx,base,actor,gracia_symbols,451,1);
    // XL881959E8 increments aura+148 (angle vector Y) by this exact
    // donor float each update. Preserve phase across stance follow-up actions.
    if(existing && gracia_symbols.contains(actor)) {
      const auto it=gracia_symbol_angles.find(actor);
      if(it!=gracia_symbol_angles.end() && it->second) {
        const uint32_t yaw=it->second+4;
        const float angle=std::bit_cast<float>(REX_LOAD_U32(yaw));
        REX_STORE_U32(yaw,std::bit_cast<uint32_t>(angle+0.06981316953897476f));
      }
    }
  }
  else StopGraciaNode(ctx,base,actor,gracia_symbols);
  if(!REX_LOAD_U16(actor+1120) || !REX_LOAD_U8(actor+1055))
    StopGraciaNode(ctx,base,actor,gracia_shields);
}

void StopRageEffect(PPCContext& ctx, uint8_t* base, uint32_t actor) {
  StopAttachedBuff(ctx, base, actor, rage_effects, 416);
}
void StartRageEffect(PPCContext& ctx, uint8_t* base, uint32_t actor) {
  StartAttachedBuff(ctx, base, actor, rage_effects, 416);
}
} // namespace sw2e::xl

#include "XlPoolHooks.inc"
#include "XlActorClassHooks.inc"

void sw2e_xl_equipment_attach(PPCCRRegister& condition, PPCRegister& equipment) {
  if (sw2e::xl::Extended() && equipment.u32 >= 141 && equipment.u32 < sw2e::xl::EquipmentCount()) {
    condition.lt = true; condition.gt = false; condition.eq = false;
  }
}
void sw2e_xl_equipment_attach_reload(PPCCRRegister& condition, PPCRegister& equipment) {
  sw2e_xl_equipment_attach(condition, equipment);
}

// XL88165560 accepts mode7; Empires82154868 only switches0..6.
// Donor case88165684 makes slots0/1 collidable (slot1 has two bounds),
// while slots2/3 are back-mounted visual props. Apply after native switch.
void sw2e_xl_attachment_mode(PPCRegister& equipment, PPCRegister& variant,
                              PPCRegister& slot, PPCRegister& auxiliary,
                              PPCRegister& second_bounds) {
  if (!sw2e::xl::Extended() || variant.u32 > 1 || slot.u32 >= 4) return;
  auto* base = REX_KERNEL_MEMORY()->virtual_membase();
  const uint32_t table = REX_LOAD_U32(0x825BEE60);
  if (equipment.u32 < table + 141 * 32 || equipment.u32 >= table + 145 * 32 ||
      (equipment.u32 - table) % 32 ||
      REX_LOAD_U8(equipment.u32 + 19 + variant.u32) != 7) return;
  auxiliary.u64 = slot.u32 >= 2;
  second_bounds.u64 = slot.u32 == 1;
}

static void LogBattleAttachments(uint32_t actor, uint8_t* base, uint32_t result) {
  if (!sw2e::xl::Extended()) return;
  const uint32_t body = REX_LOAD_U32(actor + 988);
  if (body != 66 && body != 67 && body != 26 && body != 27) return;
  uint32_t attached = 0;
  for (uint32_t slot = 0; slot < 4; ++slot) {
    const uint32_t attachment = actor + 1376 + slot * 112;
    const uint32_t flags = REX_LOAD_U32(attachment + 76);
    const uint32_t instance = REX_LOAD_U32(attachment + 68);
    if ((flags & 0x80000000) && instance) {
      ++attached;
      REXLOG_WARN("SM2 XL live attachment: body={} slot={} bone={} instance={:#x} flags={:#x} bounds={:#x}/{:#x}",
                  body, slot, REX_LOAD_U8(attachment + 73), instance, flags, REX_LOAD_U32(attachment + 80), REX_LOAD_U32(attachment + 84));
      const uint32_t model = REX_LOAD_U8(attachment + 72);
      if (model < 246) {
        const auto& assets = sw2e::xl::Assets();
        const uint32_t descriptor = assets.weapons + model * 16;
        const uint32_t expected = assets.pools[static_cast<uint32_t>(sw2e::xl::Pool::weapon)] + model * 40;
        const uint32_t binding = REX_LOAD_U32(instance + ((flags & 0x20000000) ? 336 : 232));
        REXLOG_WARN("SM2 XL rendered weapon: actor={:#x} body={} equipment={} slot={} model={} texture_archive={} mesh_archive={} binding={:#x} expected={:#x} match={}",
                    actor, body, REX_LOAD_U8(actor + 1056), slot, model,
                    REX_LOAD_U32(descriptor), REX_LOAD_U32(descriptor + 4), binding, expected, binding == expected);
      }
    }
  }
  REXLOG_WARN("SM2 XL live render setup: body={} equipment={} result={} attached={}",
              body, REX_LOAD_U8(actor + 1056), result, attached);
}
extern "C" REX_FUNC(sub_8215A290) {
  const uint32_t actor = ctx.r3.u32;
  __imp__sub_8215A290(ctx, base);
  LogBattleAttachments(actor, base, ctx.r3.u32);
}
extern "C" REX_FUNC(sub_82159F58) {
  const uint32_t actor = ctx.r3.u32;
  __imp__sub_82159F58(ctx, base);
  LogBattleAttachments(actor, base, ctx.r3.u32);
}

// Descriptor APIs stay unchanged for the original roster. New body IDs avoid
// sentinel64 and custom-body IDs60..63; new motions avoid the native106 buffer.
#define XL_BODY_GETTER(fn, offset, load) \
extern "C" REX_FUNC(fn) { \
  if (sw2e::xl::Extended() && ctx.r3.u32 >= 64 && ctx.r3.u32 < sw2e::xl::BodyCount()) \
    ctx.r3.u64 = load(sw2e::xl::Assets().bodies + ctx.r3.u32 * 16 + offset); \
  else __imp__##fn(ctx, base); \
}
XL_BODY_GETTER(sub_82232340, 0, REX_LOAD_U16)
XL_BODY_GETTER(sub_82232358, 4, REX_LOAD_U32)
XL_BODY_GETTER(sub_82232370, 8, REX_LOAD_U32)
XL_BODY_GETTER(sub_82232388, 14, REX_LOAD_U8)
XL_BODY_GETTER(sub_822323A0, 15, REX_LOAD_U8)
#undef XL_BODY_GETTER

#define XL_MOTION_GETTER(fn, offset, load) \
extern "C" REX_FUNC(fn) { \
  if (sw2e::xl::Extended() && (ctx.r3.u32 == 112 || ctx.r3.u32 == 113 || (ctx.r3.u32==114 && sw2e::officers::GraciaEnabled()) || (ctx.r3.u32==115 && sw2e::officers::YoshimotoEnabled()))) \
    ctx.r3.u64 = load(sw2e::xl::Assets().motions + ctx.r3.u32 * 12 + offset); \
  else __imp__##fn(ctx, base); \
}
XL_MOTION_GETTER(sub_82233CC8, 0, REX_LOAD_U16)
XL_MOTION_GETTER(sub_82233CE8, 2, REX_LOAD_U16)
XL_MOTION_GETTER(sub_82233D08, 4, REX_LOAD_U8)
XL_MOTION_GETTER(sub_82233D28, 5, REX_LOAD_U8)
XL_MOTION_GETTER(sub_82233D48, 6, REX_LOAD_U8)
XL_MOTION_GETTER(sub_82233D68, 7, REX_LOAD_U8)
XL_MOTION_GETTER(sub_82233D88, 8, REX_LOAD_U8)
XL_MOTION_GETTER(sub_82233DA8, 9, REX_LOAD_U8)
XL_MOTION_GETTER(sub_82233DC8, 10, REX_LOAD_U8)
#undef XL_MOTION_GETTER

extern "C" REX_FUNC(sub_822323B8) {
  if (sw2e::xl::Extended() && ctx.r3.u32 < sw2e::xl::WeaponCount())
    ctx.r3.u64 = sw2e::xl::Assets().weapons + ctx.r3.u32 * 16;
  else __imp__sub_822323B8(ctx, base);
}
extern "C" REX_FUNC(sub_822323D0) {
  if (sw2e::xl::Extended() && ctx.r3.u32 >= 214 && ctx.r3.u32 < sw2e::xl::WeaponCount())
    ctx.r3.u64 = REX_LOAD_U16(sw2e::xl::Assets().weapons + ctx.r3.u32 * 16 + 14);
  else __imp__sub_822323D0(ctx, base);
}

extern "C" REX_FUNC(sub_82233438) {
  __imp__sub_82233438(ctx, base);
  if (!sw2e::xl::Extended()) return;
  const auto outgoing = ctx;
  for (uint32_t motion=112;motion<sw2e::xl::MotionCount();++motion) {
    ctx = outgoing; ctx.r3.u64 = motion;
    sub_82233340(ctx, base);
  }
  ctx = outgoing;
}
extern "C" REX_FUNC(sub_82233798) {
  if (sw2e::xl::Extended()) {
    const auto incoming = ctx;
    for (uint32_t motion=112;motion<sw2e::xl::MotionCount();++motion) {
      ctx = incoming; ctx.r3.u64 = motion;
      sub_82233340(ctx, base);
    }
    ctx = incoming;
  }
  __imp__sub_82233798(ctx, base);
}
extern "C" REX_FUNC(sub_8222FCA0) {
  if (sw2e::xl::Extended()) {
    const auto incoming = ctx;
    for (uint32_t model=66;model<sw2e::xl::BodyCount();++model) {
      ctx = incoming; ctx.r3.u64 = model;
      sub_8222F598(ctx, base);
    }
    ctx = incoming;
  }
  __imp__sub_8222FCA0(ctx, base);
}

// The scene resource list packs body IDs into six bits. Imported bodies66..69
// therefore never get their own preload. Use the proven load-then-parse path,
// including scenes which enter the ready phase without the preload phase.
namespace {
void PrepareExtraSceneBodies(PPCContext& ctx,uint8_t* base,bool parse) {
  if(!sw2e::xl::Extended()) return;
  const auto outgoing=ctx;
  for(uint32_t model=66;model<sw2e::xl::BodyCount();++model) {
    ctx=outgoing;ctx.r3.u64=model;ctx.r4.u64=0;ctx.r5.u64=1;ctx.r6.u64=0;
    sub_8222F268(ctx,base);
    if(!parse) continue;
    const uint32_t body=sw2e::xl::Assets().pools[static_cast<uint32_t>(sw2e::xl::Pool::body)]+model*160;
    if(!REX_LOAD_U32(body+24) && (!REX_LOAD_U32(body) || !REX_LOAD_U32(body+4))) {
      REXLOG_ERROR("SM2 XL scene body{} missing texture/model streams; parse deferred",model);
      continue;
    }
    ctx=outgoing;ctx.r3.u64=model;ctx.r4.u64=1;sub_8222F3B8(ctx,base);
  }
  ctx=outgoing;
}
}
extern "C" REX_FUNC(sub_8215C7C8) {
  __imp__sub_8215C7C8(ctx,base);PrepareExtraSceneBodies(ctx,base,false);
}
extern "C" REX_FUNC(sub_8215CB10) {
  __imp__sub_8215CB10(ctx,base);PrepareExtraSceneBodies(ctx,base,true);
}

extern "C" REX_FUNC(sub_821B3D40) {
  __imp__sub_821B3D40(ctx, base);
  if (!sw2e::xl::Extended()) return;
  const uint32_t bank = REX_LOAD_U32(0x8270ED44);
  if (!bank || REX_LOAD_U32(bank) != sw2e::xl::EffectCount()) return;
  const auto outgoing = ctx;
  const uint32_t pointers = sw2e::xl::Assets().pools[static_cast<uint32_t>(sw2e::xl::Pool::effect)];
  // Native processing stops at395 and converts those offsets in place. Only
  // our new rows are still file-relative; preserve sentinel395 as null.
  REX_STORE_U32(pointers + 395 * 4, 0);
  uint32_t imported = 0;
  for (uint32_t id = 396; id < sw2e::xl::EffectCount(); ++id) {
    const uint32_t row = bank + 4 + id * 8;
    uint32_t pointer = REX_LOAD_U32(row);
    if (pointer < bank) {
      pointer += bank;
      REX_STORE_U32(row, pointer);
    }
    if (REX_LOAD_U32(pointer) != 0x00424645) continue;
    REX_STORE_U32(pointers + id * 4, pointer);
    ctx = outgoing; ctx.r3.u64 = id;
    sub_821B3688(ctx, base);
    if (REX_LOAD_U32(pointer + 8)) ++imported;
  }
  REXLOG_WARN("SM2 XL effect definitions: fixed {}/{} private records in bank={:#x}",
              imported, sw2e::xl::EffectCount()-396, bank);
  ctx = outgoing;
}
extern "C" REX_FUNC(sub_821B3500) {
  sw2e::xl::chest_effects.clear();
  sw2e::xl::rage_effects.clear();
  sw2e::xl::gracia_symbols.clear();
  sw2e::xl::gracia_shields.clear();
  __imp__sub_821B3500(ctx, base);
  for(const auto& [actor,angles]:sw2e::xl::gracia_symbol_angles)
    if(angles)REX_KERNEL_MEMORY()->SystemHeapFree(angles);
  sw2e::xl::gracia_symbol_angles.clear();
  if (sw2e::xl::Extended()) {
    const uint32_t pointers = sw2e::xl::Assets().pools[static_cast<uint32_t>(sw2e::xl::Pool::effect)];
    for (uint32_t id = 395; id < sw2e::xl::EffectCount(); ++id) REX_STORE_U32(pointers + id * 4, 0);
  }
}

// The event renderer has its own compact character identifiers. Native67 is
// "no character" (unit594); do not reuse it or a stock named character.
//68..71 are private scene identifiers. Keep native65/66 player copies and67 sentinel.
extern "C" REX_FUNC(sub_821EA6E8) {
  if(sw2e::xl::Extended()) {
    if(ctx.r3.u32==221) {ctx.r3.u64=70;return;}
    if(ctx.r3.u32==169) {ctx.r3.u64=71;return;}
    if(ctx.r3.u32==595 && sw2e::officers::ExtraRecord(416)) {ctx.r3.u64=68;return;}
    if(ctx.r3.u32==596 && sw2e::officers::ExtraRecord(417)) {ctx.r3.u64=69;return;}
  }
  __imp__sub_821EA6E8(ctx,base);
}
extern "C" REX_FUNC(sub_821EA608) {
  if(sw2e::xl::Extended()) {
    if(ctx.r3.u32==70) {ctx.r3.u64=221;return;}
    if(ctx.r3.u32==71) {ctx.r3.u64=169;return;}
    if(ctx.r3.u32==68 && sw2e::officers::ExtraRecord(416)) {ctx.r3.u64=595;return;}
    if(ctx.r3.u32==69 && sw2e::officers::ExtraRecord(417)) {ctx.r3.u64=596;return;}
  }
  __imp__sub_821EA608(ctx,base);
}

#include "recomp/XlScenePresentation.inc"
