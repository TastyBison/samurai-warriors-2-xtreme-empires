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
#include "recomp/XlRage.h"
#include "recomp/XlOrbs.h"
#include "recomp/Sw4RootMotion.h"
#include "recomp/Sw4CombatEvents.h"
#include "recomp/Sw4Effects.h"

REXCVAR_DEFINE_BOOL(sw2e_xl_roster, false, "SM2/XL",
                    "Enable the isolated XL roster resource descriptors");
REXCVAR_DEFINE_BOOL(sw2e_xl_projectiles, false, "SM2/XL",
                    "Test isolated XL projectile banks for imported officers");

namespace {
void UjiyasuTravel(uint32_t actor,float step,uint8_t* base) {
  if (!sw2e::xl::Extended() || REX_LOAD_U32(actor+988)!=65) return;
  const uint32_t motion=REX_LOAD_U32(actor+980),control=REX_LOAD_U32(actor+1248);
  if (!motion || !control || REX_LOAD_U8(motion+28)!=114) return;
  const uint32_t state=REX_LOAD_U16(control);
  if (state>=290) return;
  // Bounded route diagnostics for the experimental donor state adaptation.
  static std::unordered_map<uint32_t,uint32_t> last_actions;
  static unsigned action_reports=0;
  auto [action,inserted]=last_actions.try_emplace(actor,state);
  if (inserted || action->second!=state) {
    action->second=state;
    static unsigned musou_reports=0;
    if (action_reports++<160 || ((state>=193 && state<=224 || state>=280) && musou_reports++<512))
      REXLOG_WARN("SW4 Ujiyasu action: actor={:#x} state={} animation={} flags={:#x}/{:#x}",
                  actor,state,REX_LOAD_U16(control+2),REX_LOAD_U32(control+24),REX_LOAD_U32(control+28));
  }
  static const std::vector<sw4::Travel> curves=[] {
    std::ifstream input("mods/xl-roster/sw4-root-motion.bin",std::ios::binary|std::ios::ate);
    std::vector<sw4::Travel> result;
    if (!input || input.tellg()<std::streampos(12) || input.tellg()>std::streampos(65536)) return result;
    std::vector<uint8_t> bytes(static_cast<size_t>(input.tellg()));input.seekg(0);
    if (!input.read(reinterpret_cast<char*>(bytes.data()),bytes.size())) return result;
    if(!sw4::DecodeTravel(bytes,result)) {
      REXLOG_ERROR("SW4 Ujiyasu travel asset rejected: invalid header, curve bounds or coordinates, bytes={}",bytes.size());
      return std::vector<sw4::Travel>{};
    }
    REXLOG_WARN("SW4 Ujiyasu: {} donor attack travel curves loaded",result.size());
    return result;
  }();
  const auto it=std::find_if(curves.begin(),curves.end(),[&](const auto& c){return c.state==state;});
  if(it==curves.end()) return;
  const float frame=std::bit_cast<float>(REX_LOAD_U32(actor+1260));
  const float yaw=std::bit_cast<float>(REX_LOAD_U32(actor+84));
  const auto d=sw4::Delta(*it,frame,step,yaw);
  const float x=std::bit_cast<float>(REX_LOAD_U32(actor+64));
  const float z=std::bit_cast<float>(REX_LOAD_U32(actor+72));
  if(!std::isfinite(x)||!std::isfinite(z)) return;
  REX_STORE_U32(actor+64,std::bit_cast<uint32_t>(x+d.x));
  REX_STORE_U32(actor+72,std::bit_cast<uint32_t>(z+d.z));
}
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
  static const std::array<uint32_t, 4> banks = [] {
    std::array<uint32_t, 4> result{};
    constexpr const char* files[] = {"mods/xl-roster/kojiro-projectile-bank.bin",
                                     "mods/xl-roster/katsuie-projectile-bank.bin",
                                     "mods/xl-roster/toshiie-projectile-bank.bin",
                                     "mods/xl-roster/motochika-projectile-bank.bin"};
    auto* memory = REX_KERNEL_MEMORY();
    auto* base = memory->virtual_membase();
    for (uint32_t i = 0; i < 4; ++i) {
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
  // The experimental Ujiyasu adaptation reuses proven body impact/explosion
  // definitions from the private Katsuie bank; shared stock data stays intact.
  return motion == 104 ? banks[0] : (motion == 105 || motion == 114) ? banks[1] :
         motion == 112 ? banks[2] : motion == 113 ? banks[3] : 0;
}

uint32_t PrivateProjectile(uint32_t actor, uint32_t prototype, uint8_t* base) {
  if (!actor || !REXCVAR_GET(sw2e_xl_roster) || !REXCVAR_GET(sw2e_xl_projectiles))
    return prototype;
  const uint32_t state = REX_LOAD_U32(actor + 980);
  if (!state) return prototype;
  const uint32_t motion = REX_LOAD_U8(state + 28);
  if (motion != 104 && motion != 105 &&
      !(sw2e::xl::Extended() && (motion == 112 || motion == 113 || motion == 114))) return prototype;
  const uint32_t stock = REX_LOAD_U32(0x8259D048);
  if (!stock || prototype < stock + 16) return prototype;
  const uint32_t offset = prototype - stock - 16;
  if (offset >= 256 * 72 || offset % 72) return prototype;
  const uint32_t bank = ProjectileBank(motion);
  return bank ? bank + 16 + offset : prototype;
}

void UjiyasuGunfire(PPCContext& ctx,uint8_t* base,uint32_t actor,uint32_t attack,float frame,float step) {
  if (!RageEnabled() || !attack || REX_LOAD_U32(actor+988)!=65) return;
  const uint32_t motion=REX_LOAD_U32(actor+980),state=REX_LOAD_U16(attack+2);
  if (!motion || REX_LOAD_U8(motion+28)!=114) return;
  const unsigned shots=sw4::GunShotMask(state,frame,step);
  if(!shots) return;
  const uint32_t bank=ProjectileBank(114),id=ExplosionId();
  if(!bank || id==255) return;
  static const uint32_t scratch=REX_KERNEL_MEMORY()->SystemHeapAlloc(32);
  if(!scratch) return;
  const float yaw=std::bit_cast<float>(REX_LOAD_U32(actor+84));
  const float x=std::bit_cast<float>(REX_LOAD_U32(actor+64));
  const float y=std::bit_cast<float>(REX_LOAD_U32(actor+68));
  const float z=std::bit_cast<float>(REX_LOAD_U32(actor+72));
  if(!std::isfinite(yaw)||!std::isfinite(x)||!std::isfinite(y)||!std::isfinite(z)) return;
  const auto saved=ctx;
  for(unsigned i=0;i<sw4::GunShots.size();++i) {
    if(!(shots&(1u<<i))) continue;
    // Native82120CC8 builds these same position/direction vectors before
    // allocating a projectile. The initializer copies them into its own slot.
    const float distance=280.f,s=std::sin(yaw),c=std::cos(yaw);
    const std::array<float,8> vectors{x+s*distance,y+70.f,z+c*distance,1.f,s,0.f,c,0.f};
    for(unsigned j=0;j<vectors.size();++j) REX_STORE_U32(scratch+j*4,std::bit_cast<uint32_t>(vectors[j]));
    ctx=saved;sub_82266EB0(ctx,base);
    const uint32_t bullet=ctx.r3.u32;
    if(!bullet) continue;
    ctx=saved;ctx.r3.u64=bullet;ctx.r4.u64=bank+16+id*72;
    ctx.r5.u64=scratch;ctx.r6.u64=scratch+16;ctx.r7.u64=actor;
    sub_82133780(ctx,base);
    ctx=saved;ctx.r3.u64=bullet;ctx.r4.u64=bank+16+id*72;
    sub_82131928(ctx,base);
    REXLOG_WARN("SW4 Ujiyasu adapted gunfire: actor={:#x} state={} shot={} frame={}",actor,state,i,frame);
  }
  ctx=saved;
}

void DetonateOrbs(PPCContext& ctx, uint8_t* base, uint32_t actor,
                  uint32_t attack, float frame, float step) {
  const uint32_t motion_state = REX_LOAD_U32(actor + 980);
  if (!RageEnabled() || !attack || !motion_state ||
      REX_LOAD_U8(motion_state + 28) != 113 ||
      !sw2e::xl::OrbStrum(REX_LOAD_U8(attack + 31), REX_LOAD_U8(attack + 22), frame, step)) return;
  static const auto ids = [] {
    std::array<uint32_t, 5> result{};
    std::array<uint8_t, 24> bytes{};
    std::ifstream file("mods/xl-roster/motochika-orb-ids.bin", std::ios::binary);
    if (!file.read(reinterpret_cast<char*>(bytes.data()), bytes.size()) ||
        std::memcmp(bytes.data(), "XORB", 4)) return result;
    for (uint32_t i = 0; i < 5; ++i) {
      const auto* b = bytes.data() + 4 + 4*i;
      result[i] = uint32_t(b[0])<<24 | uint32_t(b[1])<<16 | uint32_t(b[2])<<8 | b[3];
      if (result[i] < 214 || result[i] >= 255) return std::array<uint32_t, 5>{};
      for (uint32_t j = 0; j < i; ++j) if (result[j] == result[i]) return std::array<uint32_t, 5>{};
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

extern "C" REX_FUNC(sub_82154E20) {
  sw4::ResetSmoke(ctx.r3.u32);
  sw2e::xl::StopChest(ctx, base, ctx.r3.u32);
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
  sw4::ResetSmoke(ctx.r3.u32);
  sw2e::xl::StopChest(ctx, base, ctx.r3.u32);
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

extern "C" REX_FUNC(sub_82136850) {
  const uint32_t actor=ctx.r3.u32;
  __imp__sub_82136850(ctx,base); // retain native Normal/True/Ultimate eligibility
  if(!RageEnabled() || REX_LOAD_U32(actor+988)!=65) return;
  const uint32_t motion=REX_LOAD_U32(actor+980);
  if(!motion || REX_LOAD_U8(motion+28)!=114) return;
  const unsigned requested=ctx.r3.u32,ending=sw4::UniqueMusouEnding(requested);
  ctx.r3.u64=ending;
  if(ending!=requested)
    REXLOG_WARN("SW4 Ujiyasu unique Musou ending: native{} ->{}; stock swing prelude bypassed",requested,ending);
}

// Native821368B0 releases the Musou state at frame30 of any ending marked
//0x20000. Imported True finishers must remain active through their own hit.
extern "C" REX_FUNC(sub_821368B0) {
  const uint32_t actor=ctx.r3.u32;
  if(RageEnabled() && REX_LOAD_U32(actor+988)==65) {
    const uint32_t motion=REX_LOAD_U32(actor+980),control=REX_LOAD_U32(actor+1248);
    if(motion && control && REX_LOAD_U8(motion+28)==114) {
      const unsigned state=REX_LOAD_U16(control);
      if(state==200 || state==202) {
        ctx.r3.u64=sw4::TrueMusouRelease(std::bit_cast<float>(REX_LOAD_U32(actor+1260)))?1:0;
        return;
      }
    }
  }
  __imp__sub_821368B0(ctx,base);
}

extern "C" REX_FUNC(sub_8211CEC8) {
  const uint32_t actor = ctx.r3.u32;
  if (RageEnabled()) {
    const uint32_t motion_state = REX_LOAD_U32(actor + 980);
    const uint32_t state = ctx.r4.u32 & 65535;
    if (motion_state && REX_LOAD_U8(motion_state + 28) == 113 && (state == 203 || state == 204)) {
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
        if (index < 0) return;
        const uint32_t stats = 0x825AD190 + uint32_t(index)*192;
        const int current = int16_t(REX_LOAD_U16(stats + 8));
        if (current < cost) return;
        const int maximum = int16_t(REX_LOAD_U16(stats + 6));
        REX_STORE_U16(stats + 8, std::clamp(current-cost, 0, std::max(0, maximum)));
        REXLOG_WARN("SM2 XL Motochika Musou: state={} cost={} before={} after={}",
                    state, cost, current, REX_LOAD_U16(stats + 8));
      }
      __imp__sub_8211CEC8(ctx, base);
      return;
    }
  }
  if (!REXCVAR_GET(sw2e_xl_roster) || !REXCVAR_GET(sw2e_xl_projectiles) ||
      (ctx.r4.u32 & 65535) != 204 || !IsKatsuie(actor, base)) {
    __imp__sub_8211CEC8(ctx, base);
    return;
  }
  // XL 8812D9D8..8812DA70 rejects this state below its 70-point
  // Musou cost. Native Empires' setter has no corresponding flag handler.
  // Empires 821575C8..821575F4 identifies the native Musou storage.
  const int32_t index = int16_t(REX_LOAD_U16(actor + 1092));
  if (index < 0) return;
  const uint32_t musou = 0x825AD190 + uint32_t(index) * 192;
  if (int16_t(REX_LOAD_U16(musou + 8)) < 70) return;
  __imp__sub_8211CEC8(ctx, base);
  const uint32_t control = REX_LOAD_U32(actor + 1248);
  if (control && REX_LOAD_U16(control) == 204) {
    const int32_t current = int16_t(REX_LOAD_U16(musou + 8));
    const int32_t maximum = int16_t(REX_LOAD_U16(musou + 6));
    REX_STORE_U16(musou + 8, std::clamp(current - 70, 0, std::max(0, maximum)));
  }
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
  UjiyasuGunfire(ctx,base,actor,attack,frame,step);
  DetonateOrbs(ctx, base, actor, attack, frame, step);
  if (RageEnabled() && attack) {
    const uint32_t motion_state = REX_LOAD_U32(actor + 980);
    if (motion_state && rage_ticks.Activate(actor, REX_LOAD_U8(motion_state + 28),
          REX_LOAD_U16(attack + 2), REX_LOAD_U32(attack + 44),
          float(REX_LOAD_U8(attack + 5)), frame, step)) {
      sw2e::xl::StartRageEffect(ctx, base, actor);
      REXLOG_WARN("SM2 XL: Toshiie rage activated (1800 ticks), actor={:#x}", actor);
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
  UjiyasuTravel(ctx.r3.u32,float(ctx.f1.f64),base);
  sw4::UpdateSmoke(ctx,base,ctx.r3.u32,float(ctx.f1.f64));
  __imp__sub_821226B0(ctx, base);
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
