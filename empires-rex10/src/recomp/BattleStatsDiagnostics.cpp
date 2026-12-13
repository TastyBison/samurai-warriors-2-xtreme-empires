#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/BattleStatsDiagnostics.h"
#include <rex/cvar.h>
#include <array>
#include <atomic>
#include <bit>
#include <chrono>
#include <cstring>
#include <fstream>
#include <mutex>

REXCVAR_DEFINE_BOOL(sw2e_log_battle_stats, false, "SM2/Diagnostics",
                    "Log officer roster, unit stats and first finalized actor stats once per battle");

namespace sw2e::hooks {
bool GuestRangeIsCommitted(uint8_t* base, uint32_t address, size_t size, bool writable);
}

namespace {
constexpr uint32_t battle_globals = 0x8266A568;
constexpr uint32_t roster = 0x828FC590;
constexpr uint32_t campaign_officers = 0x82900CA8;
std::atomic_bool stats_active{};
std::mutex stats_mutex;
uint64_t stats_battle{};
uint16_t unit_seen{}, actor_seen{};
bool profiles_seen{};
std::ofstream stats_output;
uint64_t stats_session{};

template<size_t N>
bool ReadStatsObject(uint8_t* base, uint32_t address, std::array<uint8_t, N>& out) {
  if (!address || address > UINT32_MAX - (N - 1) ||
      !sw2e::hooks::GuestRangeIsCommitted(base, address, N, false)) return false;
  std::memcpy(out.data(), base + address, N);
  return true;
}
uint16_t StatsU16(const uint8_t* p) { return uint16_t(p[0]) << 8 | p[1]; }
uint32_t StatsU32(const uint8_t* p) { return uint32_t(StatsU16(p)) << 16 | StatsU16(p+2); }
int StatsS16(const uint8_t* p) { return int16_t(StatsU16(p)); }
float StatsFloat(const uint8_t* p) { return std::bit_cast<float>(StatsU32(p)); }

// Caller holds stats_mutex; no native guest functions execute while it is held.
void WriteStatsRow(const char* event, uint32_t side, uint32_t slot,
                   uint8_t* base, uint32_t unit_address=0, uint32_t actor_address=0) {
  if (!stats_output) return;
  std::array<uint8_t, 616> globals{};
  std::array<uint8_t, 32> ids{};
  std::array<uint8_t, 8> troops{};
  std::array<uint8_t, 30> profile{};
  std::array<uint8_t, 136> unit{};
  std::array<uint8_t, 192> actor{};
  const bool g=ReadStatsObject(base,battle_globals,globals);
  const bool i=ReadStatsObject(base,campaign_officers,ids);
  const bool t=ReadStatsObject(base,0x829008E4,troops);
  const bool p=ReadStatsObject(base,roster+(side*37+slot)*30,profile);
  const bool u=unit_address && ReadStatsObject(base,unit_address,unit);
  const bool a=actor_address && ReadStatsObject(base,actor_address,actor);
  stats_output << stats_session << ',' << stats_battle << ',' << event << ','
      << side << ',' << slot << ',' << (i?int(StatsU16(ids.data()+(side*8+slot)*2)):-1)
      << ',' << unit_address << ',' << actor_address
      << ',' << (p?int(StatsU16(profile.data())):-1)
      << ',' << (p?StatsS16(profile.data()+4):-1)
      << ',' << (p?StatsS16(profile.data()+14):-1)
      << ',' << (p?StatsS16(profile.data()+16):-1)
      << ',' << (u?StatsS16(unit.data()+76):-1)
      << ',' << (u?StatsS16(unit.data()+84):-1)
      << ',' << (u?StatsS16(unit.data()+86):-1)
      << ',' << (a?StatsS16(actor.data()+128):-1)
      << ',' << (a?StatsS16(actor.data()+130):-1)
      << ',' << (a?StatsS16(actor.data()+138):-1)
      << ',' << (a?StatsS16(actor.data()+140):-1)
      << ',' << (a?StatsS16(actor.data()+142):-1)
      << ',' << (a?StatsFloat(actor.data()+152):-1)
      << ',' << (a?StatsFloat(actor.data()+156):-1)
      << ',' << (a?int64_t(StatsU32(actor.data()+184)):-1)
      << ',' << (u?int64_t(StatsU32(unit.data()+128)):-1)
      << ',' << (u?int(unit[126]):-1) << ',' << (a?int(actor[127]):-1)
      << ',' << (g?int(globals[37]):-1)
      << ',' << (g?int(StatsU32(globals.data()+588)):-1)
      << ',' << (g?int(StatsU32(globals.data()+592)):-1)
      << ',' << (g?StatsFloat(globals.data()+596):-1)
      << ',' << (g?StatsFloat(globals.data()+600):-1)
      << ',' << (g?StatsFloat(globals.data()+604):-1)
      << ',' << (t?int64_t(StatsU32(troops.data())):-1)
      << ',' << (t?int64_t(StatsU32(troops.data()+4)):-1) << '\n';
  stats_output.flush(); // At most one row per officer per event, not per frame.
}

void LogStatsProfiles(uint8_t* base) {
  if (!stats_active.load(std::memory_order_relaxed)) return;
  std::lock_guard lock(stats_mutex);
  if (!stats_active.load(std::memory_order_relaxed) || profiles_seen) return;
  std::array<uint8_t, 32> ids{};
  if (!ReadStatsObject(base,campaign_officers,ids)) return;
  profiles_seen=true;
  for (uint32_t side=0; side<2; ++side) for (uint32_t slot=0; slot<8; ++slot) {
    if (StatsU16(ids.data()+(side*8+slot)*2)<=414)
      WriteStatsRow("roster_profile",side,slot,base);
  }
}

void LogStatsUnit(uint8_t* base, uint32_t unit_address, uint32_t actor_address=0) {
  if (!stats_active.load(std::memory_order_relaxed)) return;
  std::array<uint8_t,136> unit{};
  if (!ReadStatsObject(base,unit_address,unit)) return;
  const uint32_t side=unit[121],slot=unit[117];
  // Common officer group flag; excludes ordinary troop/captain actor loads.
  if (side>=2 || slot>=8 || !(StatsU32(unit.data()+128)&0x10000C00)) return;
  if (actor_address) {
    std::array<uint8_t,192> actor{};
    if (!ReadStatsObject(base,actor_address,actor) || actor[127]!=0 ||
        !(StatsU32(actor.data()+184)&0x80)) return;
  }
  // Fallback if profile initialization occurred before the battle-state hook.
  LogStatsProfiles(base);
  const uint16_t bit=uint16_t(1u<<(side*8+slot));
  std::lock_guard lock(stats_mutex);
  if (!stats_active.load(std::memory_order_relaxed)) return;
  auto& seen=actor_address?actor_seen:unit_seen;
  if (seen&bit) return;
  seen|=bit;
  WriteStatsRow(actor_address?"actor_final":"unit_ready",side,slot,base,unit_address,actor_address);
}
} // namespace

namespace sw2e::stats {
void BeginBattle() {
  stats_active.store(false,std::memory_order_relaxed);
  if (!REXCVAR_GET(sw2e_log_battle_stats)) return;
  std::lock_guard lock(stats_mutex);
  if (!stats_session) {
    stats_session=uint64_t(std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::system_clock::now().time_since_epoch()).count());
    bool header=true;
    { std::ifstream old("battle-officer-stats.csv",std::ios::binary|std::ios::ate);
      if (old && old.tellg()>0) header=false; }
    stats_output.open("battle-officer-stats.csv",std::ios::app);
    if (header && stats_output)
      stats_output << "session,battle,event,side,slot,officer_id,unit_address,actor_address,profile_id,profile_hp,profile_attack,profile_defence,unit_hp,unit_attack,unit_defence,actor_hp_max,actor_hp_current,actor_attack,actor_defence,actor_stat142,attack_multiplier,defence_multiplier,actor_flags,unit_flags,unit_class126,actor127,difficulty,progression_p,strength_q,shared596,level600,level604,side0_troops,side1_troops\n";
    stats_output.flush();
  }
  ++stats_battle;unit_seen=actor_seen=0;profiles_seen=false;
  stats_active.store(bool(stats_output),std::memory_order_relaxed);
  REXLOG_WARN("SM2 battle stats: battle={} output=battle-officer-stats.csv enabled={}; one roster/unit/actor row per officer, no frame tracing",
              stats_battle,bool(stats_output));
}
void Initialize() {
  REXLOG_WARN("SM2 battle stats startup: requested={}; output=battle-officer-stats.csv",REXCVAR_GET(sw2e_log_battle_stats));
  BeginBattle(); // Create/flush the header now so output readiness is observable.
}
void EndBattle() { stats_active.store(false,std::memory_order_relaxed); }
} // namespace sw2e::stats

namespace {
void EnsureStatsCapture(uint8_t* base,uint32_t unit_address) {
  if (!REXCVAR_GET(sw2e_log_battle_stats) || stats_active.load(std::memory_order_relaxed)) return;
  std::array<uint8_t,136> unit{};
  if (ReadStatsObject(base,unit_address,unit) && unit[121]<2 && unit[117]<8 &&
      (StatsU32(unit.data()+128)&0x10000C00)) sw2e::stats::BeginBattle();
}
}

extern "C" REX_FUNC(sub_823175B8) {
  // Arm at actual roster construction, not the optional StateBattleInitialize
  // entry point: resumed campaign battles need not pass through that state.
  sw2e::stats::BeginBattle();
  __imp__sub_823175B8(ctx,base);
  LogStatsProfiles(base);
}
extern "C" REX_FUNC(sub_82318A60) {
  const uint32_t unit=ctx.r4.u32;
  __imp__sub_82318A60(ctx,base);
  // Fallback if the game reused an already prepared roster.
  EnsureStatsCapture(base,unit);
  LogStatsUnit(base,unit);
}
extern "C" REX_FUNC(sub_82140770) {
  const uint32_t unit=ctx.r3.u32,actor=ctx.r4.u32;
  __imp__sub_82140770(ctx,base);
  EnsureStatsCapture(base,unit);
  LogStatsUnit(base,unit,actor);
}
