#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/NewOfficerWeapons.h"
#include "recomp/XlExtended.h"
#include "recomp/AdditionalOfficerSlots.h"
#include <rex/cvar.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <cstring>
#include <fstream>
#include <vector>

REXCVAR_DEFINE_BOOL(sw2e_all_new_officer_weapons, false, "SM2/Edit",
                    "Expand custom-officer weapon styles; keep Oichi, Okuni, No, Ina and Nene female-only");

namespace {thread_local bool custom_preview{};}
namespace sw2e::edit {
bool XlAvailable(uint32_t motion) {
  return FindXl(motion) && sw2e::xl::Extended() &&
    (motion!=114 || sw2e::officers::GraciaEnabled()) &&
    (motion!=115 || sw2e::officers::YoshimotoEnabled());
}
uint32_t CustomMotion(uint32_t unit,uint8_t* base) {
  const bool player=unit==590 || unit==591;
  if((!player && (unit<420 || unit>=435)) || !sw2e::xl::Extended()) return UINT32_MAX;
  const uint32_t units=REX_LOAD_U32(0x827A6B80);
  if(!units) return UINT32_MAX;
  const uint32_t row=units+unit*44;
  if(player && (REX_LOAD_U8(row+6)<60 || REX_LOAD_U8(row+6)>63)) return UINT32_MAX;
  const uint32_t motion=REX_LOAD_U8(row+7);
  return XlAvailable(motion)?motion:UINT32_MAX;
}
bool PrepareCustomActor(PPCContext& ctx,uint8_t* base) {
  if(!XlAvailable(ctx.r5.u32) || (!custom_preview && (ctx.r4.u32<60 || ctx.r4.u32>63))) return false;
  const auto incoming=ctx;const auto* style=FindXl(incoming.r5.u32);
  const uint32_t old=incoming.r6.u32&255;
  const uint32_t tier=old>=style->equipment && old<style->equipment+4?old-style->equipment:old==120?3:old%4;
  const uint32_t equipment=style->equipment+tier;
  ctx.r3.u64=style->motion;ctx.r4.u64=1;ctx.r5.u64=1;sub_82233830(ctx,base);
  ctx=incoming;ctx.r3.u64=style->motion;sub_822338F8(ctx,base);
  ctx=incoming;ctx.r3.u64=equipment;ctx.r4.u64=1;sub_8215CFF8(ctx,base);
  ctx=incoming;ctx.r3.u64=equipment;ctx.r4.u64=UINT32_MAX;ctx.r5.u64=0;sub_8215D5B0(ctx,base);
  ctx=incoming;ctx.r6.u64=equipment;return true;
}
}
namespace {
uint32_t XlMask() {
  uint32_t mask=0;
  for(unsigned i=0;i<sw2e::edit::kXlStyles.size();++i)
    if(sw2e::edit::XlAvailable(sw2e::edit::kXlStyles[i].motion)) mask|=1u<<i;
  return mask;
}
struct GuestMenus {
  uint32_t allocation = 0;
  std::array<uint32_t, 2> styles{};
  std::array<uint32_t, 2> labels{};
  std::array<uint32_t, 32> names{};
  uint32_t caption_atlas = 0;
  uint32_t caption_rows = 8;
  uint32_t xl_mask = 0;
};

const GuestMenus& Menus() {
  static const GuestMenus menus = [] {
    GuestMenus result;
    auto* memory = REX_KERNEL_MEMORY();
    result.allocation = memory->SystemHeapAlloc(4096);
    if (!result.allocation) return result;
    auto* base = memory->virtual_membase();
    result.xl_mask=XlMask();
    for (uint32_t sex = 0; sex < 2; ++sex) {
      const auto menu = sw2e::edit::MakeMenu(sex != 0,result.xl_mask);
      result.styles[sex] = result.allocation + sex * 320;
      result.labels[sex] = result.styles[sex] + 160;
      for (uint32_t i = 0; i < 35; ++i) {
        REX_STORE_U32(result.styles[sex] + i * 4, menu.styles[i]);
        REX_STORE_U32(result.labels[sex] + i * 4, menu.labels[i]);
      }
    }
    uint32_t address = result.allocation + 640;
    for (uint32_t i = 0; i < sw2e::edit::kNames.size(); ++i) {
      result.names[i] = address;
      const auto length = std::strlen(sw2e::edit::kNames[i]) + 1;
      std::memcpy(base + address, sw2e::edit::kNames[i], length);
      address += static_cast<uint32_t>(length);
    }
    // Private, locally generated bitmap labels. Keep their guest allocation
    // alive for the renderer's resource cache, just like the stock TL bundle.
    std::ifstream artwork("mods/new-officer-xl-labels.tl", std::ios::binary | std::ios::ate);
    if(!artwork) artwork=std::ifstream("mods/new-officer-labels.tl", std::ios::binary | std::ios::ate);
    const bool expanded_art=artwork && artwork.tellg()==std::streampos(262212);
    if (artwork && (expanded_art || artwork.tellg() == std::streampos(131140))) {
      std::vector<uint8_t> bytes(expanded_art?262212:131140);
      artwork.seekg(0);
      artwork.read(reinterpret_cast<char*>(bytes.data()), bytes.size());
      const uint8_t header[] = {0, 3, 0x3B, 0x59, 0, 0, 0, 1, 0, 0, 0, 16};
      if (artwork && std::memcmp(bytes.data(), header, sizeof(header)) == 0 &&
          std::memcmp(bytes.data() + 32, "G1TG0040", 8) == 0 &&
          bytes[61] == 8 && bytes[62] == (expanded_art?0x8a:0x89)) {
        result.caption_atlas = memory->SystemHeapAlloc(static_cast<uint32_t>(bytes.size()));
        if (result.caption_atlas) {
          std::memcpy(base + result.caption_atlas, bytes.data(), bytes.size());
          result.caption_rows=expanded_art?14:8;
        }
      }
    }
    if (!result.caption_atlas)
      REXLOG_WARN("SM2 custom-officer bitmap labels unavailable; using font fallback");
    REXLOG_INFO("SM2 custom-officer menu: XL custom styles enabled; original five female-only exceptions preserved");
    return result;
  }();
  return menus;
}

bool Expand(PPCRegister& table, PPCRegister& count, bool labels = false) {
  if (!REXCVAR_GET(sw2e_all_new_officer_weapons)) return false;
  // The stock editor uses 18 entries for female bodies and 15/16 for male
  // bodies. All three paths converge here after choosing their own arrays.
  const bool female = count.u32 == 18;
  if (!female && count.u32 != 15 && count.u32 != 16) return false;
  const auto& menus = Menus();
  if (!menus.allocation) return false;
  table.u64 = labels ? menus.labels[female] : menus.styles[female];
  count.u64 = sw2e::edit::MakeMenu(female,menus.xl_mask).count;
  return true;
}
}  // namespace

// Mid-instruction hooks preserve the original input, preview and save code.
void sw2e_edit_weapon_cursor(PPCRegister& table, PPCRegister& count,
                             PPCRegister& selected, PPCRegister& editor) {
  const bool female = count.u32 == 18;
  if (!Expand(table, count)) return;
  if (!female && sw2e::edit::FemaleOnly(selected.u32)) {
    selected.u64 = 62;
    auto* base = REX_KERNEL_MEMORY()->virtual_membase();
    REX_STORE_U32(editor.u32 + 1060, 62);
  }
}
void sw2e_edit_weapon_input(PPCRegister& table, PPCRegister& count) {
  Expand(table, count);
}
void sw2e_edit_weapon_labels(PPCRegister& table, PPCRegister& count) {
  Expand(table, count, true);
}

extern "C" REX_FUNC(sub_8220B578) {
  if (!REXCVAR_GET(sw2e_all_new_officer_weapons)) {
    __imp__sub_8220B578(ctx, base);
    return;
  }
  constexpr uint32_t editor_pointer = 0x8274DD3C;
  const uint32_t editor = REX_LOAD_U32(editor_pointer);
  const uint32_t style = REX_LOAD_U32(editor + 1060);
  const uint8_t variant = REX_LOAD_U8(editor + 1070);
  // Keep native body, voice and generic-naginata conversion. Replace only its
  // old weapon-sex veto with the same five exceptions as the expanded menu.
  __imp__sub_8220B578(ctx, base);
  if (style >= 26 && !sw2e::edit::XlAvailable(style)) return;
  const bool female = REX_LOAD_U8(editor + 1047) != 0;
  if (female || !sw2e::edit::FemaleOnly(style)) {
    REX_STORE_U32(editor + 1060, style);
    REX_STORE_U8(editor + 1070, variant);
  } else {
    REX_STORE_U32(editor + 1060, 62);
    REX_STORE_U8(editor + 1070, 0);
  }
}

extern "C" REX_FUNC(sub_822A3048) {
  // Only the stock New Officer weapon-list row call. Other sprites and menus
  // retain their original path. Existing labels keep their original artwork.
  if (REXCVAR_GET(sw2e_all_new_officer_weapons) && ctx.lr == 0x822D5684 &&
      ctx.r4.u32 == 39) {
    const uint32_t row = REX_LOAD_U32(ctx.r1.u32 + 84) / 42;
    if (row >= 256 && row < 288) {
      const auto& menus = Menus();
      if (menus.allocation) {
        constexpr std::array<uint32_t, 14> caption_styles{1, 3, 4, 5, 8, 16, 20, 24,26,27,28,29,30,31};
        if (menus.caption_atlas) {
          for (uint32_t slot = 0; slot < menus.caption_rows; ++slot) {
            if (caption_styles[slot] != row - 256) continue;
            const uint32_t source_y = REX_LOAD_U32(ctx.r1.u32 + 84);
            ctx.r3.u64 = menus.caption_atlas;
            ctx.r4.u64 = 0;
            REX_STORE_U32(ctx.r1.u32 + 84, slot * 42);
            __imp__sub_822A3048(ctx, base);
            REX_STORE_U32(ctx.r1.u32 + 84, source_y);
            return;
          }
        }
        const auto x = ctx.r5;
        const auto y = ctx.r6;
        const uint32_t alpha = REX_LOAD_U32(ctx.r1.u32 + 108);
        const uint32_t font_state = 0x82868ED8;
        std::array<uint8_t, 48> font_backup{};
        std::memcpy(font_backup.data(), base + font_state, font_backup.size());
        // Font size is in native UI units, not a multiplier. A 15-unit font
        // fits the original raster captions in these 42-unit menu rows.
        // Font RGBA alpha is separate from its draw-priority argument.
        for (uint32_t i = 40; i < 44; ++i)
          REX_STORE_U8(font_state + i, alpha > 128 ? 128 : alpha);
        REX_STORE_U32(font_state + 24, 1);  // Plain glyphs, without an outline.
        ctx.r3.u64 = menus.names[row - 256];
        ctx.r4 = x;
        ctx.r5 = y;
        ctx.r5.s64 += 5;
        ctx.r6.u64 = 184;
        ctx.r7.u64 = 9;  // Text command priority, not opacity.
        ctx.r8.u64 = 0;
        ctx.r10.u64 = 10;  // Neutral dark grey, matching existing list labels.
        ctx.f1.f64 = 15.0;
        __imp__sub_8228A118(ctx, base);
        std::memcpy(base + font_state, font_backup.data(), font_backup.size());
        return;
      }
    }
  }
  __imp__sub_822A3048(ctx, base);
}

// The preview constructor otherwise derives equipment as style*4 and maps new
// styles to Yukimura's preview class. Use real XL motion/equipment while the
// native editor retains body parts, colours, voice and save data.
extern "C" REX_FUNC(sub_8220E328) {
  const bool previous=custom_preview;
  custom_preview=sw2e::edit::XlAvailable(ctx.r5.u32);
  if(custom_preview) ctx.r6.u64=sw2e::edit::FindXl(ctx.r5.u32)->equipment;
  __imp__sub_8220E328(ctx,base);custom_preview=previous;
}
extern "C" REX_FUNC(sub_8215FCA8) {
  if(sw2e::edit::XlAvailable(ctx.r3.u32) && ctx.r4.u32<4) {
    ctx.r3.u64=sw2e::edit::FindXl(ctx.r3.u32)->equipment+ctx.r4.u32;return;
  }
  __imp__sub_8215FCA8(ctx,base);
}
