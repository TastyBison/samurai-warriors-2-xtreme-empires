#include "generated/default/samurai_warriors_2_empires_init.h"
#include <rex/cvar.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <fstream>
#include <array>
#include <cstring>
#include <vector>
#include <atomic>
#include <bit>
#include <unordered_map>
#include <algorithm>
#include <cmath>
#include "recomp/XlExtended.h"
#include "recomp/AdditionalOfficerSlots.h"
#include "recomp/XlRage.h"
#include "recomp/XlOrbs.h"

REXCVAR_DEFINE_BOOL(sw2e_xl_roster, false, "SM2/XL",
                    "Enable the isolated XL roster resource descriptors");
REXCVAR_DEFINE_BOOL(sw2e_xl_projectiles, false, "SM2/XL",
                    "Test isolated XL projectile banks for imported officers");

namespace {
// XL has extra actor fields which do not exist in Empires. Keep the imported
// timer outside guest actors, and clear it whenever the native actor is reused.
std::unordered_map<uint32_t, uint32_t> explosion_ticks;
sw2e::xl::RageTimers rage_ticks;
bool RageEnabled() {
  return REXCVAR_GET(sw2e_xl_roster) && REXCVAR_GET(sw2e_xl_projectiles) &&
         sw2e::xl::Extended();
}
bool IsKatsuie(uint32_t actor, uint8_t* base) {
  const uint32_t state = REX_LOAD_U32(actor + 980);
  return state && REX_LOAD_U8(state + 28) == 105;
}

uint32_t ExplosionId() {
  static const uint32_t id = [] {
    std::array<uint8_t, 4> bytes{};
    std::ifstream input("mods/xl-roster/katsuie-explosion-id.bin", std::ios::binary);
    if (!input.read(reinterpret_cast<char*>(bytes.data()), bytes.size())) return 255u;
    const uint32_t result = uint32_t(bytes[0]) << 24 | uint32_t(bytes[1]) << 16 |
                            uint32_t(bytes[2]) << 8 | bytes[3];
    return result >= 214 && result < 255 ? result : 255u;
  }();
  return id;
}

uint32_t ProjectileBank(uint32_t motion) {
  static const std::array<uint32_t, 6> banks = [] {
    std::array<uint32_t, 6> result{};
    constexpr const char* files[] = {"mods/xl-roster/kojiro-projectile-bank.bin",
                                     "mods/xl-roster/katsuie-projectile-bank.bin",
                                     "mods/xl-roster/toshiie-projectile-bank.bin",
                                     "mods/xl-roster/motochika-projectile-bank.bin", "mods/xl-roster/gracia-projectile-bank.bin", "mods/xl-roster/yoshimoto-projectile-bank.bin", "mods/xl-roster/yoshimoto-projectile-bank.bin"};
    auto* memory = REX_KERNEL_MEMORY();
    auto* base = memory->virtual_membase();
    for (uint32_t i = 0; i < 6; ++i) {
      std::ifstream input(files[i], std::ios::binary | std::ios::ate);
      if (!input || input.tellg() != std::streampos(18448)) continue;
      std::vector<uint8_t> bytes(18448);
      input.seekg(0);
      input.read(reinterpret_cast<char*>(bytes.data()), bytes.size());
      if (!input || bytes[4] != 0 || bytes[5] != 0 || bytes[6] != 1 || bytes[7] != 0) continue;
      result[i] = memory->SystemHeapAlloc(static_cast<uint32_t>(bytes.size()));
      if (result[i]) std::memcpy(base + result[i], bytes.data(), bytes.size());
    }
    REXLOG_WARN("SM2 XL: private projectile banks Kojiro={:#x}, Katsuie={:#x}", result[0], result[1]);
    return result;
  }();
  return motion == 115 && sw2e::officers::YoshimotoEnabled() ? banks[5] : motion == 104 ? banks[0] : motion == 105 ? banks[1] :
         motion == 112 ? banks[2] : motion == 113 ? banks[3] : motion==114 && sw2e::officers::GraciaEnabled() ? banks[4] : 0;
}

uint32_t PrivateProjectile(uint32_t actor, uint32_t prototype, uint8_t* base) {
  if (!actor || !REXCVAR_GET(sw2e_xl_roster) || !REXCVAR_GET(sw2e_xl_projectiles))
    return prototype;
  const uint32_t state = REX_LOAD_U32(actor + 980);
  if (!state) return prototype;
  const uint32_t motion = REX_LOAD_U8(state + 28);
  if (motion != 104 && motion != 105 &&
      !(sw2e::xl::Extended() && (motion == 112 || motion == 113 || (motion==114 && sw2e::officers::GraciaEnabled()) || (motion==115 && sw2e::officers::YoshimotoEnabled()) || (motion==115 && sw2e::officers::YoshimotoEnabled())))) return prototype;
  const uint32_t stock = REX_LOAD_U32(0x8259D048);
  if (!stock || prototype < stock + 16) return prototype;
  const uint32_t offset = prototype - stock - 16;
  if (offset >= 256 * 72 || offset % 72) return prototype;
  const uint32_t bank = ProjectileBank(motion);
  return bank ? bank + 16 + offset : prototype;
}

void DetonateOrbs(PPCContext& ctx, uint8_t* base, uint32_t actor,
                  uint32_t attack, float frame, float step) {
  const uint32_t motion_state = REX_LOAD_U32(actor + 980);
  if (!RageEnabled() || !attack || !motion_state ||
      REX_LOAD_U8(motion_state + 28) != 113 ||
      !sw2e::xl::OrbStrum(REX_LOAD_U8(attack + 31), REX_LOAD_U8(attack + 22), frame, step)) return;
  static const auto ids = [] {
    std::array<uint32_t, 6> result{};
    std::array<uint8_t, 24> bytes{};
    std::ifstream file("mods/xl-roster/motochika-orb-ids.bin", std::ios::binary);
    if (!file.read(reinterpret_cast<char*>(bytes.data()), bytes.size()) ||
        std::memcmp(bytes.data(), "XORB", 4)) return result;
    for (uint32_t i = 0; i < 6; ++i) {
      const auto* b = bytes.data() + 4 + 4*i;
      result[i] = uint32_t(b[0])<<24 | uint32_t(b[1])<<16 | uint32_t(b[2])<<8 | b[3];
      if (result[i] < 214 || result[i] >= 255) return std::array<uint32_t, 6>{};
      for (uint32_t j = 0; j < i; ++j) if (result[j] == result[i]) return std::array<uint32_t, 6>{};
    }
    return result;
  }();
  const uint32_t bank = ProjectileBank(113);
  if (!bank || !ids[0]) return;
  const uint32_t burst = bank + 16 + ids[0]*72;
  const auto saved = ctx;
  uint32_t changed = 0;
  // XL scans128 slots; Empires owns64. Keep its pool size and stride intact.
  for (uint32_t index = 0; index < 64; ++index) {
    const uint32_t bullet = 0x827AD390 + index*208;
    const uint32_t prototype = REX_LOAD_U32(bullet + 112);
    if (!prototype || REX_LOAD_U32(bullet + 136) != actor) continue;
    bool orb = false;
    for (uint32_t i = 1; i < ids.size(); ++i) if (prototype == bank + 16 + ids[i]*72) orb = true;
    if (!orb) continue;
    // XL88132218..88132254: retire old effects/mesh, replace this very same
    // projectile at its current position/direction, then run its sound setup.
    ctx = saved; ctx.r3.u64 = bullet; sub_82131870(ctx, base);
    ctx = saved; ctx.r3.u64 = bullet; sub_821318D0(ctx, base);
    ctx = saved;
    ctx.r3.u64 = bullet; ctx.r4.u64 = burst;
    ctx.r5.u64 = bullet + 48; ctx.r6.u64 = bullet + 32;
    ctx.r7.u64 = actor; ctx.r8.u64 = 1;
    sub_821323D8(ctx, base);
    ctx = saved; ctx.r3.u64 = bullet; ctx.r4.u64 = burst;
    sub_82131928(ctx, base);
    ++changed;
  }
  ctx = saved;
  if (changed) REXLOG_WARN("SM2 XL orb detonation: actor={:#x} state={} replaced={}",
                          actor, REX_LOAD_U16(attack + 2), changed);
}
}  // namespace

extern "C" REX_FUNC(sub_82155808) {
  const uint32_t actor=ctx.r3.u32;
  const uint32_t motion_state=actor?REX_LOAD_U32(actor+980):0;
  const uint32_t body=actor?REX_LOAD_U32(actor+988):UINT32_MAX;
  const uint32_t motion=motion_state?REX_LOAD_U8(motion_state+28):UINT32_MAX;
  if(!REXCVAR_GET(sw2e_xl_roster) ||
     !((body==26 && motion==104) || (body==27 && motion==105))) {
    __imp__sub_82155808(ctx,base);return;
  }
  // XL8816AFF8..8816B050: named models retain their authored root height.
  // Empires additionally retargets bodies26/27 as generic NPCs, incorrectly
  // scaling Katsuie's XL idle root against another character's height.
  const uint32_t model=REX_LOAD_U32(actor+992);
  const uint32_t parameters=REX_LOAD_U32(actor+984);
  const uint32_t control=ctx.r4.u32?REX_LOAD_U32(ctx.r4.u32+48):0;
  if(!model || !parameters || !control) {__imp__sub_82155808(ctx,base);return;}
  uint32_t root=REX_LOAD_U32(model+344);
  if(REX_LOAD_U32(model+372)&0x40000000) {
    if(const uint32_t alternate=REX_LOAD_U32(model+348))root=alternate;
  }
  if(!root) return;
  const float height=std::bit_cast<float>(REX_LOAD_U32(parameters+128));
  float y=std::bit_cast<float>(REX_LOAD_U32(root+4));
  if(REX_LOAD_U32(control+28)&0x40000000)
    y=(height*0.008512956090271473f)*y; // XL8800CB5C, exact float.
  if(!(REX_LOAD_U32(control+24)&0x00040020))y=std::max(y,-height);
  REX_STORE_U32(root+4,std::bit_cast<uint32_t>(y));
}

extern "C" REX_FUNC(sub_82154E20) {
  sw2e::xl::StopChest(ctx, base, ctx.r3.u32);
  sw2e::xl::StopGraciaEffects(ctx, base, ctx.r3.u32);
  explosion_ticks.erase(ctx.r3.u32);
  sw2e::xl::StopRageEffect(ctx, base, ctx.r3.u32);
  rage_ticks.Reset(ctx.r3.u32);
  sw2e::xl::PrepareActor(ctx, base);
  const uint32_t actor = ctx.r3.u32;
  const uint32_t motion = ctx.r5.u32;
  __imp__sub_82154E20(ctx, base);
  if (motion == 112 || motion == 113)
    REXLOG_WARN("SM2 XL battle constructor: actor={:#x} body={} requested_motion={} equipment={}",
                actor, REX_LOAD_U32(actor + 988), motion, REX_LOAD_U8(actor + 1056));
}

extern "C" REX_FUNC(sub_82155300) {
  sw2e::xl::StopChest(ctx, base, ctx.r3.u32);
  sw2e::xl::StopGraciaEffects(ctx, base, ctx.r3.u32);
  explosion_ticks.erase(ctx.r3.u32);
  sw2e::xl::StopRageEffect(ctx, base, ctx.r3.u32);
  rage_ticks.Reset(ctx.r3.u32);
  sw2e::xl::PrepareActor(ctx, base);
  const uint32_t actor = ctx.r3.u32;
  const uint32_t motion = ctx.r5.u32;
  __imp__sub_82155300(ctx, base);
  if (motion == 112 || motion == 113)
    REXLOG_WARN("SM2 XL alternate constructor: actor={:#x} body={} requested_motion={} equipment={}",
                actor, REX_LOAD_U32(actor + 988), motion, REX_LOAD_U8(actor + 1056));
}

extern "C" REX_FUNC(sub_8211CEC8) {
  const uint32_t actor = ctx.r3.u32;
  if (RageEnabled()) {
    const uint32_t motion_state = REX_LOAD_U32(actor + 980);
    const uint32_t state = ctx.r4.u32 & 65535;
    const uint32_t motion = motion_state ? REX_LOAD_U8(motion_state + 28) : 255;
    const bool imported = motion==104 || motion==105 || motion==112 || motion==113 ||
      (motion==114 && sw2e::officers::GraciaEnabled()) ||
      (motion==115 && sw2e::officers::YoshimotoEnabled());
    // XL gates every flagged action, including Gracia235..240 follow-ups.
    if (motion_state && imported) {
      const uint32_t header = REX_LOAD_U32(motion_state + 4);
      const uint32_t controls = REX_LOAD_U32(motion_state + 8);
      if (!header || !controls || state >= REX_LOAD_U32(header + 8)) return;
      const uint32_t control = controls + state*32;
      if (REX_LOAD_U16(control + 2) == 65535) return;
      const uint32_t attack = REX_LOAD_U32(control + 20);
      const int cost = attack ? sw2e::xl::SpecialMusouCost(
          REX_LOAD_U32(attack + 40), REX_LOAD_U32(attack + 44)) : 0;
      if (cost) {
        const int32_t index = int16_t(REX_LOAD_U16(actor + 1092));
        if (index < 0 || index >= 181) return;
        const uint32_t stats = 0x825AD190 + uint32_t(index)*192;
        const int current = int16_t(REX_LOAD_U16(stats + 8));
        if (current < cost) return;
        const int maximum = int16_t(REX_LOAD_U16(stats + 6));
        REX_STORE_U16(stats + 8, std::clamp(current-cost, 0, std::max(0, maximum)));
        REXLOG_WARN("SM2 XL special Musou: motion={} state={} cost={} before={} after={}",
                    motion, state, cost, current, REX_LOAD_U16(stats + 8));
      }
      __imp__sub_8211CEC8(ctx, base);
      return;
    }
  }
  __imp__sub_8211CEC8(ctx, base);
}

extern "C" REX_FUNC(sub_82129E90) {
  const uint32_t actor=ctx.r3.u32;
  const uint32_t state=actor?REX_LOAD_U32(actor+980):0;
  if(RageEnabled() && sw2e::officers::GraciaEnabled() && state &&
     REX_LOAD_U8(state+28)==114) {
    // XL8813A24C: Gracia always gets15 hits/600 ticks. Empires' helper
    // lacks this body branch and selects Nobunaga's tiered shield instead.
    REX_STORE_U8(actor+1055,15);REX_STORE_U16(actor+1120,600);
    sw2e::xl::StartGraciaShield(ctx,base,actor);return;
  }
  __imp__sub_82129E90(ctx,base);
}

extern "C" REX_FUNC(sub_82121008) {
  const uint32_t actor = ctx.r3.u32;
  const uint32_t attack = ctx.r4.u32;
  const float frame = float(ctx.f1.f64), step = float(ctx.f2.f64);
  const bool imported = REXCVAR_GET(sw2e_xl_roster) &&
      REXCVAR_GET(sw2e_xl_projectiles) && IsKatsuie(actor, base);
  // Preserve all native hit and projectile processing first.
  const auto incoming = ctx;
  __imp__sub_82121008(ctx, base);
  DetonateOrbs(ctx, base, actor, attack, frame, step);
  if (RageEnabled() && attack) {
    const uint32_t motion_state = REX_LOAD_U32(actor + 980);
    if (motion_state && rage_ticks.Activate(actor, REX_LOAD_U8(motion_state + 28),
          REX_LOAD_U16(attack + 2), REX_LOAD_U32(attack + 44),
          float(REX_LOAD_U8(attack + 5)), frame, step)) {
      sw2e::xl::StartRageEffect(ctx, base, actor);
      REXLOG_WARN("SM2 XL: damage buff activated (1800 ticks), actor={:#x}", actor);
    }
  }
  if (!imported || !attack || !(step > 0)) return;

  // XL 88133634: activate at attack byte5's frame, for 1800 updates.
  // XL 88132064: while active, emit bullet324 at that same strike frame,
  // excluding the activation move (XL attack halfword36 bit14).
  const uint32_t flags = REX_LOAD_U16(attack + 28);
  const float trigger = float(REX_LOAD_U8(attack + 5));
  if (trigger < frame || frame + step <= trigger) return;
  if ((flags & 0x4000) && REX_LOAD_U16(attack + 2) == 204) {
    explosion_ticks[actor] = 1800;
    sw2e::xl::StartChest(ctx, base, actor);
    REXLOG_WARN("SM2 XL: Katsuie explosion buff activated (1800 ticks), actor={:#x}", actor);
    return;
  }
  const auto timer = explosion_ticks.find(actor);
  if (timer == explosion_ticks.end() || !timer->second || (flags & 0x4000)) return;
  const uint32_t bank = ProjectileBank(105), id = ExplosionId();
  if (!bank || id == 255) return;
  const uint32_t mask = REX_LOAD_U16(attack + 18);
  const auto outgoing = ctx;
  // Use the original native attachment-position and projectile helpers, so
  // collision, ownership and damage still follow Empires' normal path.
  for (uint32_t bone = 0; bone < 16; ++bone) {
    if (mask && !(mask & (1u << bone))) continue;
    ctx = incoming;
    if (!mask || bone < 12) {
      ctx.r3.u64 = actor;
      ctx.r4.u64 = REX_LOAD_U32(0x82504C58 + (mask ? bone : 10) * 4) & 255;
      sub_82154AB8(ctx, base);
      const uint32_t position = ctx.r3.u32;
      ctx = incoming;
      ctx.r3.u64 = actor;
      ctx.r4.u64 = attack;
      ctx.r5.u64 = bank + 16 + id * 72;
      ctx.r6.u64 = position;
      sub_82120CC8(ctx, base);
    } else {
      for (uint32_t attachment = 0; attachment < 4; ++attachment) {
        const uint32_t slot = actor + 1376 + 76 + attachment * 112;
        if ((REX_LOAD_U32(slot) & 0xA0000000) != 0xA0000000) continue;
        ctx = incoming;
        ctx.r3.u64 = REX_LOAD_U32(slot - 8);
        ctx.r4.u64 = bone - 12;
        sub_82231FF0(ctx, base);
        const uint32_t position = ctx.r3.u32;
        ctx = incoming;
        ctx.r3.u64 = actor;
        ctx.r4.u64 = attack;
        ctx.r5.u64 = bank + 16 + id * 72;
        ctx.r6.u64 = position;
        sub_82120CC8(ctx, base);
      }
    }
  }
  ctx = outgoing;
}

extern "C" REX_FUNC(sub_82120CC8) {
  // XL88131AB8 / Empires82120CC8 read the prototype BEFORE constructing:
  // axis/offset byte68, flags48, and the two/four-extra-shot branches.
  // Redirecting only the constructor leaves all those reads on stock data.
  const uint32_t original = ctx.r5.u32;
  ctx.r5.u64 = PrivateProjectile(ctx.r3.u32, original, base);
  if (ctx.r5.u32 != original) {
    static std::atomic_uint32_t traces{};
    if (traces.fetch_add(1) < 48) {
      const uint32_t flags = REX_LOAD_U32(ctx.r5.u32 + 48);
      const uint32_t control = REX_LOAD_U32(ctx.r3.u32 + 1248);
      REXLOG_WARN("SM2 XL projectile dispatch: actor={:#x} state={} id={} flags={:#x} shots={} offset={}",
                  ctx.r3.u32, control ? REX_LOAD_U16(control) : 65535,
                  REX_LOAD_U8(ctx.r5.u32 + 52), flags,
                  (flags & 0x20000) ? 3 : (flags & 0x800) ? 5 : 1,
                  REX_LOAD_U8(ctx.r5.u32 + 68));
    }
  }
  const uint32_t actor=ctx.r3.u32, control=REX_LOAD_U32(actor+1248);
  const uint32_t state=control?REX_LOAD_U16(control):65535;
  static uint32_t beam_traces{};
  if((state==161 || state==165 || state==173) && ctx.r5.u32 &&
     REX_LOAD_U8(ctx.r5.u32+26)==72 && beam_traces++<4)
    REXLOG_WARN("SM2 XL beam spawn: state={} sound=72 native_silent={}",
      state,(REX_LOAD_U32(actor+1132)&0x01000000)!=0);
  __imp__sub_82120CC8(ctx, base);
}

extern "C" REX_FUNC(sub_821323D8) {
  sw2e::xl::TraceProjectileContext(ctx);
  // The constructor already requires r7 to be an actor. Its motion state is
  // actor+980, with the loaded slot at +28 (also used by sub_82122B44).
  ctx.r4.u64 = PrivateProjectile(ctx.r7.u32, ctx.r4.u32, base);
  __imp__sub_821323D8(ctx, base);
}

extern "C" REX_FUNC(sub_821226B0) {
  sw2e::xl::ObserveVoiceActor(ctx.r3.u32, base);
  if (rage_ticks.Tick(ctx.r3.u32))
    sw2e::xl::StopRageEffect(ctx, base, ctx.r3.u32);
  if (auto it = explosion_ticks.find(ctx.r3.u32); it != explosion_ticks.end()) {
    if (it->second) --it->second;
    if (!it->second) {
      sw2e::xl::StopChest(ctx, base, ctx.r3.u32);
  sw2e::xl::StopGraciaEffects(ctx, base, ctx.r3.u32);
      explosion_ticks.erase(it);
    }
  }
  if (REXCVAR_GET(sw2e_xl_projectiles)) {
    const uint32_t actor = ctx.r3.u32;
    const uint32_t motion_state = REX_LOAD_U32(actor + 980);
    const uint32_t control = REX_LOAD_U32(actor + 1248);
    const uint32_t player = REX_LOAD_U8(actor + 1046);
    if (player < 2 && motion_state && control) {
      const uint32_t motion = REX_LOAD_U8(motion_state + 28);
      if (motion == 104 || motion == 105 || motion == 112 || motion == 113) {
        static std::array<std::atomic_uint32_t, 2> previous{UINT32_MAX, UINT32_MAX};
        static std::atomic_uint32_t count{};
        const uint32_t state = REX_LOAD_U16(control);
        const uint32_t key = (motion << 16) | state;
        if (previous[player].exchange(key) != key && (state == 203 || state == 204 || count.fetch_add(1) < 96)) {
          REXLOG_WARN("SM2 XL state: player={} motion={} state={} animation={} actor={:#x} y68={} y84={}",
                      player, motion, state, REX_LOAD_U16(control + 2), actor,
                      std::bit_cast<float>(REX_LOAD_U32(actor + 68)),
                      std::bit_cast<float>(REX_LOAD_U32(actor + 84)));
        }
      }
    }
  }
  const uint32_t actor=ctx.r3.u32;
  __imp__sub_821226B0(ctx, base);
  sw2e::xl::UpdateGraciaEffects(ctx,base,actor);
}

// XL8814252C..88142544 keeps projectiles moving when their owner's time
// scale is effectively zero. Empires82132A80 uses that zero unconditionally.
// Port the donor's epsilon/fallback only for verified private XL prototypes;
// ordinary fractional slowdown, stock projectiles and the outer timestep stay
// native. This affects movement and lifetime together, as in XL.
void sw2e_xl_projectile_step(PPCRegister& scale, PPCRegister& projectile) {
  if(!projectile.u32 || !REXCVAR_GET(sw2e_xl_roster) ||
     !REXCVAR_GET(sw2e_xl_projectiles) || !(scale.f64<0.00001f)) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  const uint32_t owner=REX_LOAD_U32(projectile.u32+136);
  const uint32_t state=owner?REX_LOAD_U32(owner+980):0;
  if(!state) return;
  const uint32_t motion=REX_LOAD_U8(state+28);
  if(motion!=104 && motion!=105 && !sw2e::xl::Extended()) return;
  const uint32_t bank=ProjectileBank(motion);
  const uint32_t prototype=REX_LOAD_U32(projectile.u32+112);
  if(!bank || prototype<bank+16 || prototype-bank-16>=256*72 ||
     (prototype-bank-16)%72) return;
  // Same native default used by82132A8C for an ownerless projectile.
  scale.f64=std::bit_cast<float>(REX_LOAD_U32(0x825193F0));
}

// These hooks run immediately before native passive-condition branches.
// XL 88158368..881583A8 ORs the passive with actor+1116, applying 1.6 once
// per side. Empires' passive is 1.2. Change only the current multiply and
// restore f30 before later, unrelated native modifiers reuse it.
void sw2e_xl_rage_outgoing(PPCCRRegister& condition, PPCRegister& factor,
                           PPCRegister& actor) {
  if (RageEnabled() && rage_ticks.Active(actor.u32)) {
    condition.eq = false;
    factor.f64 = double(sw2e::xl::kRageDamage);
  }
}
void sw2e_xl_rage_incoming(PPCCRRegister& condition, PPCRegister& factor,
                           PPCRegister& actor) {
  if (!RageEnabled()) return;
  factor.f64 = double(sw2e::xl::kNativePassiveDamage);
  if (rage_ticks.Active(actor.u32)) {
    condition.eq = false;
    factor.f64 = double(sw2e::xl::kRageDamage);
  }
}
void sw2e_xl_rage_restore(PPCRegister& factor) {
  if (RageEnabled()) factor.f64 = double(sw2e::xl::kNativePassiveDamage);
}
void sw2e_xl_rage_armour(PPCRegister& predicate, PPCRegister& actor) {
  // XL 88166C58..88166C90: the same timer enables the existing threshold
  // check (min(max HP / 4, 50)); it does not grant unconditional immunity.
  if (RageEnabled() && rage_ticks.Active(actor.u32)) predicate.u64 = 0x8000;
}

void sw2e::xl::ProbeRage(PPCContext& ctx, uint8_t* base) {
  if (!RageEnabled()) return;
  // Execute the actual recompiled native damage routine, including its hooks,
  // with private synthetic collision/actor records. No battle actor or save is
  // changed. Neutral control/skill fields exclude unrelated native modifiers.
  const auto saved = ctx;
  const uint32_t arena = REX_KERNEL_MEMORY()->SystemHeapAlloc(8192);
  if (!arena) { REXLOG_ERROR("SM2 XL rage native probe: allocation failed"); return; }
  std::memset(base + arena, 0, 8192);
  const uint32_t attacker = arena, victim = arena + 2048;
  const uint32_t attack_hit = arena + 4096, victim_hit = arena + 4352;
  REX_STORE_U32(attacker + 1248, arena + 4608);
  REX_STORE_U32(victim + 1248, arena + 4864);
  REX_STORE_U8(attacker + 1046, 255);
  REX_STORE_U8(victim + 1046, 255);
  REX_STORE_U32(attack_hit + 20, attacker);
  REX_STORE_U32(victim_hit + 20, victim);
  uint32_t passed = 0;
  for (uint32_t bits = 0; bits < 32; ++bits) {
    rage_ticks.Reset(attacker); rage_ticks.Reset(victim);
    if (bits & 1) rage_ticks.Activate(attacker, 112, 203, 0x28, 43, 43, 1);
    if (bits & 2) rage_ticks.Activate(victim, 112, 203, 0x28, 43, 43, 1);
    REX_STORE_U32(attacker + 1132, ((bits & 4) ? 0x8000 : 0) |
                                      ((bits & 16) ? 0x40000000 : 0));
    REX_STORE_U32(victim + 1132, (bits & 8) ? 0x8000 : 0);
    REX_STORE_U8(attack_hit + 176, 1);
    ctx = saved;
    ctx.r3.u64 = 0; ctx.r4.u64 = 0;
    ctx.r5.u64 = attack_hit; ctx.r6.u64 = victim_hit;
    ctx.f1.f64 = 100.0;
    sub_82147FC0(ctx, base);
    float expected = 100.0f;
    if (bits & 1) expected *= kRageDamage;
    else if (bits & 4) expected *= kNativePassiveDamage;
    if (bits & 2) expected *= kRageDamage;
    else if (bits & 8) expected *= kNativePassiveDamage;
    if (bits & 16) expected *= kNativePassiveDamage;
    const float actual = float(ctx.f1.f64);
    if (std::isfinite(actual) && std::abs(actual - expected) < 0.0001f) ++passed;
    else REXLOG_ERROR("SM2 XL rage native probe: case={} expected={} actual={}", bits, expected, actual);
  }
  rage_ticks.Reset(attacker); rage_ticks.Reset(victim);
  ctx = saved;
  if (passed == 32) REXLOG_WARN("SM2 XL rage native probe: PASS 32/32 damage/passive/restoration cases");
  else REXLOG_ERROR("SM2 XL rage native probe: only {}/32 cases passed", passed);
}

extern "C" REX_FUNC(sub_8215D4C0) {
  if (REXCVAR_GET(sw2e_xl_roster)) {
    // Four dedicated Katsuie model slots, whose meshes and textures are
    // supplied by the private converted archive. Keep native cache bounds.
    std::ifstream input("mods/xl-roster/katsuie-weapon-descriptors.bin", std::ios::binary | std::ios::ate);
    std::array<uint8_t, 80> descriptors{};
    if (input && input.tellg() == std::streampos(descriptors.size())) {
      input.seekg(0);
      input.read(reinterpret_cast<char*>(descriptors.data()), descriptors.size());
      bool valid = bool(input);
      for (uint32_t i = 0; i < 4; ++i) {
        const auto* row = descriptors.data() + i * 20;
        const auto read = [](const uint8_t* data) {
          return uint32_t(data[0]) << 24 | uint32_t(data[1]) << 16 |
                 uint32_t(data[2]) << 8 | uint32_t(data[3]);
        };
        valid &= read(row) == 210 + i && read(row + 4) == 3549 + i &&
                 read(row + 8) == 1570 + i;
        valid &= REX_LOAD_U32(0x82515830 + (210 + i) * 16 + 4) == 1570 + i;
      }
      if (valid) {
        for (uint32_t i = 0; i < 4; ++i)
          std::memcpy(base + 0x82515830 + (210 + i) * 16,
                      descriptors.data() + i * 20 + 4, 16);
        REXLOG_WARN("SM2 XL: installed four dedicated Katsuie axe model descriptors");
      } else {
        REXLOG_ERROR("SM2 XL: incompatible Katsuie weapon descriptors; not applied");
      }
    } else {
      REXLOG_ERROR("SM2 XL: missing Katsuie weapon descriptor asset");
    }
  }
  __imp__sub_8215D4C0(ctx, base);
  sw2e::xl::ProbeAssets(ctx, base);
}
