#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include "recomp/AdditionalOfficerSlots.h"
#include "recomp/XlDialogue.h"
#include <array>
#include <fstream>
#include <cstring>
#include <bit>
#include <vector>

namespace {
thread_local bool motochika_sound{};
thread_local bool sound_probe{};
thread_local uint32_t voice_program{}, voice_owner{};
struct VoiceActor { uint32_t actor{}, program{}; };
std::array<VoiceActor,181> voice_actors{};
struct VoiceBank {
  uint32_t programs{}, header_sector{}, header_sectors{}, wave_sector{}, wave_bytes{};
  float gain{};
};
const VoiceBank& Voices() {
  static const VoiceBank bank=[] {
    std::array<uint8_t,36> bytes{};
    std::ifstream file("mods/xl-roster/voice-bank.bin",std::ios::binary);
    if(!file.read(reinterpret_cast<char*>(bytes.data()),bytes.size()) ||
       std::memcmp(bytes.data(),"XLVB",4)) return VoiceBank{};
    auto word=[&](uint32_t at) {return uint32_t(bytes[at])<<24|uint32_t(bytes[at+1])<<16|
      uint32_t(bytes[at+2])<<8|bytes[at+3];};
    VoiceBank result{word(4),word(8),word(12),word(16),word(20),std::bit_cast<float>(word(32))};
    if(result.programs!=(sw2e::officers::YoshimotoEnabled()?152u:sw2e::officers::GraciaEnabled()?140u:128u) || !result.header_sectors || result.gain!=5.0f ||
       (result.header_sector+result.header_sectors)*2048!=word(24) ||
       result.wave_sector*2048+result.wave_bytes!=word(28)) return VoiceBank{};
    return result;
  }();return bank;
}
bool VoiceEnabled() {return sw2e::xl::Extended() && Voices().programs;}
uint32_t VoiceProgram(uint32_t actor_index,uint8_t* base) {
  if(!VoiceEnabled() || actor_index>=181) return 0;
  const auto live=voice_actors[actor_index];
  if(live.actor && REX_LOAD_U8(live.actor+1046)==actor_index) return live.program;
  // Native82274690..822746A4: runtime actor table has192-byte records,
  // with the unit-base pointer at825AD178. Resolve the officer by its record
  // address: Kojirō/Katsuie still share body28/29 with many generic officers.
  const uint32_t unit=REX_LOAD_U32(0x825AD178+actor_index*192);
  const uint32_t units=REX_LOAD_U32(0x827A6B70+16);
  if(!units || unit<units || (unit-units)%44 || (unit-units)/44>=(sw2e::officers::YoshimotoEnabled()?597u:596u)) return 0;
  switch((unit-units)/44) {
    case 596:return sw2e::officers::YoshimotoEnabled()?140:0;
    case 595:return sw2e::officers::GraciaEnabled()?128:0;
    case 221:return 80; // XL English voice selector26: Toshiie.
    case 169:return 92; // selector27: Motochika.
    case 35:case 104:return 104; // Unique template/campaign officer -> XL Kojirō30.
    case 36:case 105:return 116; // Unique template/campaign officer -> XL Katsuie31.
    default:return 0;
  }
}
struct AudioBank { uint32_t programs{}, sector{}, size{}; std::array<float,7> gains{}; };
const AudioBank& Bank() {
  static const AudioBank bank = [] {
    std::array<uint8_t,48> bytes{};
    std::ifstream file("mods/xl-roster/motochika-audio-bank.bin", std::ios::binary);
    if (!file.read(reinterpret_cast<char*>(bytes.data()), bytes.size()) ||
        std::memcmp(bytes.data(), "XLAU", 4)) return AudioBank{};
    auto word = [&](uint32_t at) { return uint32_t(bytes[at])<<24 | uint32_t(bytes[at+1])<<16 |
                                        uint32_t(bytes[at+2])<<8 | bytes[at+3]; };
    AudioBank result{word(4), word(8), word(12)};
    if (result.programs != 80 || result.size != 0xCB800 ||
        uint64_t(result.sector)*2048 + result.size != word(16)) return AudioBank{};
    for (uint32_t i=0;i<7;++i) {
      result.gains[i] = std::bit_cast<float>(word(20+4*i));
      if (!(result.gains[i] > 0 && result.gains[i] <= 4)) return AudioBank{};
    }
    return result;
  }();
  return bank;
}

bool Enabled() { return sw2e::xl::Extended() && Bank().programs; }
bool IsMotochika(uint32_t actor, uint8_t* base) {
  if (!Enabled() || !actor) return false;
  const uint32_t state = REX_LOAD_U32(actor+980);
  return state && REX_LOAD_U8(state+28) == 113;
}
struct SoundScope {
  bool previous;
  explicit SoundScope(bool active) : previous(motochika_sound) { motochika_sound = active; }
  ~SoundScope() { motochika_sound = previous; }
};
}

void sw2e::xl::ObserveVoiceActor(uint32_t actor,uint8_t* base) {
  if(!actor || !VoiceEnabled()) return;
  const uint32_t index=REX_LOAD_U8(actor+1046);
  if(index>=voice_actors.size()) return;
  const uint32_t state=REX_LOAD_U32(actor+980),body=REX_LOAD_U32(actor+988);
  const uint32_t motion=state?REX_LOAD_U8(state+28):255;
  uint32_t program=0;
  if(body==66 && motion==112) program=80;
  else if(body==67 && motion==113) program=92;
  else if(body==26 && motion==104) program=104;
  else if(body==27 && motion==105) program=116;
  else if(body==69 && motion==115 && sw2e::officers::YoshimotoEnabled()) program=140;
  else if(body==68 && motion==114 && sw2e::officers::GraciaEnabled()) program=128;
  const auto previous=voice_actors[index];
  voice_actors[index]={actor,program};
  if(program && (previous.actor!=actor || previous.program!=program))
    REXLOG_WARN("SM2 XL voice owner: index={} actor={:#x} body={} motion={} first_program={}",
                index,actor,body,motion,program);
}
extern "C" REX_FUNC(sub_822767E0) {
  voice_actors.fill({});
  // Native bank table: 203 records,52 bytes each. Bank2 is already resident.
  // Extend its count and redirect only its two language wave-bank descriptors.
  // The HDX bank remains in its original four sectors, with stock rows kept.
  if (Enabled()) {
    const auto& bank = Bank();
    constexpr uint32_t row = 0x82519638 + 2*52;
    const uint32_t old_count = REX_LOAD_U32(row+8);
    if (old_count == 73 || old_count == 80 || old_count == 128) {
      REX_STORE_U32(row+8, bank.programs);
      for (uint32_t offset : {20u,36u}) {
        REX_STORE_U32(row+offset, bank.sector);
        REX_STORE_U32(row+offset+4, bank.size);
      }
      REXLOG_WARN("SM2 XL audio bank2: programs={} wave_sector={} bytes={}", bank.programs, bank.sector, bank.size);
    } else REXLOG_ERROR("SM2 XL audio bank2: unexpected original count={}", old_count);
  }
  if(VoiceEnabled()) {
    constexpr uint32_t row=0x82519638+2*52;
    const auto& voices=Voices();
    REX_STORE_U32(row+8,voices.programs);
    for(uint32_t offset:{12u,28u}) {
      REX_STORE_U32(row+offset,voices.header_sector);
      REX_STORE_U32(row+offset+4,voices.header_sectors);
      REX_STORE_U32(row+offset+8,voices.wave_sector);
      REX_STORE_U32(row+offset+12,voices.wave_bytes);
    }
    REXLOG_WARN("SM2 XL voices: bank2 programs={} header={}/{} wave={}/{}",
      voices.programs,voices.header_sector,voices.header_sectors,voices.wave_sector,voices.wave_bytes);
  }
  __imp__sub_822767E0(ctx, base);
  if (Enabled()) {
    // Execute the real mapper with private output memory; no sound is played.
    const auto saved = ctx;
    sound_probe = true;
    const uint32_t output = REX_KERNEL_MEMORY()->SystemHeapAlloc(4);
    uint32_t passed = 0;
    if (output) {
      for (uint32_t code = 113; code < 120; ++code) {
        {
          SoundScope scope(true);
          ctx = saved; ctx.r3.u64 = output; ctx.r4.u64 = code;
          sub_82118E50(ctx, base);
          if (ctx.r3.u32 == 0 && REX_LOAD_U32(output) == code+472) ++passed;
        }
        {
          SoundScope scope(false);
          ctx = saved; ctx.r3.u64 = output; ctx.r4.u64 = code;
          sub_82118E50(ctx, base);
          if (ctx.r3.u32 == 0 && REX_LOAD_U32(output) == code+1636) ++passed;
        }
      }
    }
    ctx = saved;
    sound_probe = false;
    if (passed == 14) REXLOG_WARN("SM2 XL audio mapper probe: PASS 14/14 imported/stock cases");
    else REXLOG_ERROR("SM2 XL audio mapper probe: FAIL {}/14", passed);
    uint32_t gain_passed = 0;
    for (uint32_t i=0;i<7;++i) {
      ctx=saved;ctx.r3.u64=585+i;sub_82272708(ctx,base);
      if (float(ctx.f1.f64)==Bank().gains[i]) ++gain_passed;
    }
    ctx=saved;
    if (gain_passed==7) REXLOG_WARN("SM2 XL audio gain probe: PASS 7/7 donor values");
    else REXLOG_ERROR("SM2 XL audio gain probe: FAIL {}/7",gain_passed);
  }
}

extern "C" REX_FUNC(sub_82272708) {
  if(VoiceEnabled() && ctx.r3.u32>=592 && ctx.r3.u32<(sw2e::officers::YoshimotoEnabled()?664u:sw2e::officers::GraciaEnabled()?652u:640u)) {
    ctx.f1.f64=double(Voices().gain);return;
  }
  // Native per-cue gain table has73 entries. New bank2 IDs otherwise read
  // unrelated following floats, including zero for shamisen cues114/115.
  if (Enabled() && ctx.r3.u32 >= 585 && ctx.r3.u32 < 592) {
    ctx.f1.f64 = double(Bank().gains[ctx.r3.u32-585]);
    return;
  }
  __imp__sub_82272708(ctx,base);
}

extern "C" REX_FUNC(sub_822743B0) {
  // Keep native timing, cancellation and Musou's positional emitters. Translate
  // queued requests and deferred emitter cues while this actor is scoped.
  const uint32_t previous_program=voice_program,previous_owner=voice_owner;
  voice_program=VoiceProgram(ctx.r3.u32,base);voice_owner=ctx.r3.u32;
  static uint32_t traces{};
  if(traces++<16) REXLOG_WARN("SM2 XL voice request: index={} event={} first_program={}",voice_owner,ctx.r4.u32,voice_program);
  __imp__sub_822743B0(ctx,base);
  voice_program=previous_program;voice_owner=previous_owner;
}

// Player Musou events5/6 are deferred through positional emitter slots.
// Translate before822744D4 stores the cancellation cue; the native scheduler
// later copies that same cue to both emitters, outside the voice-call scope.
void sw2e_xl_musou_voice_cue(PPCRegister& cue) {
  const uint32_t event=cue.u32&255;
  if(voice_program && (event==5 || event==6))
    cue.u64=512+voice_program+event;
}

extern "C" REX_FUNC(sub_8225EAC0) {
  // The dynamic battle-message path (8225F498/82261200) uses a separate
  // message context, not the script-message global. Its body/portrait field
  // at284 is set by8225EAD8 from the speaker's unit-base byte6.
  const uint32_t record=ctx.r3.u32;
  sw2e::dialogue::PrepareMessage(record,base);
  __imp__sub_8225EAC0(ctx,base);
  if(record && !sw2e::dialogue::IsPrivateVoice(ctx.r3.u32) && (VoiceEnabled() || sw2e::officers::GraciaEnabled())) {
    const uint32_t body=REX_LOAD_U32(record+284);
    if(sw2e::dialogue::HasReplacement(REX_LOAD_U32(record+276),base) || (VoiceEnabled() && (body==66 || body==67)) || (body==68 && sw2e::officers::GraciaEnabled()) || (body==69 && sw2e::officers::YoshimotoEnabled())) {
      ctx.r3.s64=-1;
      static uint32_t traces{};
      if(traces++<16) REXLOG_WARN("SM2 XL dynamic announcement: silent native fallback, body={}",body);
    }
  }
}
extern "C" REX_FUNC(sub_82272890) {
  if(voice_program) {
    const uint32_t event=ctx.r4.u32&255;
    if(event>=12) {ctx.r3.u64=0;return;}
    const uint32_t cue=512+voice_program+event;
    ctx.r4.u64=cue;
    // Native822743B0 stores the pre-translation cue for cancellation. Store
    // the actual queued cue instead. Deferred Musou emitters use the pre-store
    // hook above, since their playback occurs outside this scope.
    REX_STORE_U32(0x828318D0+160+voice_owner*256+244,cue);
    static uint32_t traces{};
    if(traces++<48) REXLOG_WARN("SM2 XL battle voice: actor={} event={} cue={}",voice_owner,event,cue);
  }
  __imp__sub_82272890(ctx,base);
}

extern "C" REX_FUNC(sub_82272BC0) {
  // The added officers can have native player voice bank0. Event11 then
  // becomes the literal cue11, which82272BEC treats as a global sound and
  // sends to82276048, bypassing our actor voice queue entirely. Keep the
  // native positional queue/counters, using a non-special bank tag until
  //82272890 translates the request to the imported character's program11.
  // XL stance Y uses this event: Gracia "Give me strength", Yoshimoto
  // "I feel faint". Non-imported calls and every other cue are unchanged.
  if((voice_program==128 || voice_program==140) && ctx.r4.u32==11)
    ctx.r4.u64=(51u<<8)|11u;
  __imp__sub_82272BC0(ctx,base);
}

extern "C" REX_FUNC(sub_8225E2F8) {
  // Battle messages:8225AAF8 and82325528 store the base officer at+6556
  // and call this with the message flag record+7440 and speech type1.
  // XL has no Empires strategy/base lines for the two formerly generic men.
  // Use native negative-voice fallback8225E338/8225E428: render the same
  // text without requesting a generic officer's spoken line.
  constexpr uint32_t messages=0x827A6B70;
  if(ctx.r3.u32==messages+7440&&ctx.r5.u32==1&&sw2e::dialogue::PrepareMessage(messages+6280,base))ctx.r4.u64=REX_LOAD_U32(messages+6552);
  if((VoiceEnabled() || sw2e::officers::GraciaEnabled()) && !sw2e::dialogue::IsPrivateVoice(ctx.r4.u32) && ctx.r3.u32==messages+7440 && ctx.r5.u32==1) {
    const uint32_t speaker=REX_LOAD_U32(messages+6556);
    // Scripted messages carry unitbase595; also accept officer416.
    // Silence Gracia even if the optional resident attack bank is unavailable.
    if(sw2e::dialogue::HasReplacement(speaker,base) || (VoiceEnabled() && (speaker==169 || speaker==221)) ||
       (sw2e::officers::GraciaEnabled() && (speaker==595 || speaker==416)) || (sw2e::officers::YoshimotoEnabled() && (speaker==596 || speaker==417))) {
      ctx.r4.s64=-1;
      static uint32_t traces{};
      if(traces++<16) REXLOG_WARN("SM2 XL announcement: silent native fallback, officer={}",speaker);
    }
  }
  __imp__sub_8225E2F8(ctx,base);
}

extern "C" REX_FUNC(sub_82118E50) {
  const uint32_t code = ctx.r4.u32;
  if (Enabled() && motochika_sound && code >= 113 && code < 120) {
    // XL88129A9C admits113..119 to bank2; native82118E6C stops at113.
    REX_STORE_U32(ctx.r3.u32, code+472);
    if (!sound_probe) REXLOG_WARN("SM2 XL audio translated: code={} cue={}",code,code+472);
    ctx.r3.u64 = 0;
    return;
  }
  __imp__sub_82118E50(ctx, base);
}

extern "C" REX_FUNC(sub_8211C540) {
  SoundScope scope(IsMotochika(ctx.r3.u32, base));
  if (motochika_sound) {
    static uint32_t previous = UINT32_MAX;
    const uint32_t actor = ctx.r3.u32, control = REX_LOAD_U32(actor+1248);
    if (control && REX_LOAD_U16(control) != previous) {
      previous = REX_LOAD_U16(control);
      REXLOG_WARN("SM2 XL audio control: state={} sound={}/{} frames={}/{} frame={} step={}",previous,
                  REX_LOAD_U8(control+12),REX_LOAD_U8(control+14),REX_LOAD_U8(control+13),REX_LOAD_U8(control+15),
                  std::bit_cast<float>(REX_LOAD_U32(actor+1260)),ctx.f1.f64);
    }
  }
  __imp__sub_8211C540(ctx, base); // Animation/control sound timing.
}
extern "C" REX_FUNC(sub_8211C228) {
  SoundScope scope(IsMotochika(ctx.r3.u32, base));
  __imp__sub_8211C228(ctx, base); // Contact sound timing.
}
extern "C" REX_FUNC(sub_82131928) {
  const uint32_t bullet = ctx.r3.u32;
  SoundScope scope(bullet && IsMotochika(REX_LOAD_U32(bullet+136), base));
  if (motochika_sound && ctx.r4.u32)
    REXLOG_WARN("SM2 XL audio projectile: id={} sound={}",REX_LOAD_U8(ctx.r4.u32+52),REX_LOAD_U8(ctx.r4.u32+26));
  __imp__sub_82131928(ctx, base); // Projectile sound, including R1+X's code113.
}

#include "recomp/StrategyDialogue.inc"

// XL8813349C..88133554 schedules state180 voice cues from a per-motion pair.
// Empires821222D4 rejects motion114 before reaching that same native scheduler.
// Use a two-byte private row, preserving its native crossing/timing logic.
void sw2e_gracia_finisher_voice_gate(PPCRegister& motion) {
  if((motion.u32==114 && sw2e::officers::GraciaEnabled()) || (motion.u32==115 && sw2e::officers::YoshimotoEnabled())) motion.u64=0;
}
void sw2e_gracia_finisher_voice_table(PPCRegister& table,PPCRegister& actor) {
  if(!sw2e::officers::GraciaEnabled() || !actor.u32) return;
  auto* memory=REX_KERNEL_MEMORY();auto* base=memory->virtual_membase();
  const uint32_t state=REX_LOAD_U32(actor.u32+980);
  if(!state) return;
  const bool yoshimoto=REX_LOAD_U32(actor.u32+988)==69 && REX_LOAD_U8(state+28)==115 && sw2e::officers::YoshimotoEnabled();
  if(!yoshimoto && (REX_LOAD_U32(actor.u32+988)!=68 || REX_LOAD_U8(state+28)!=114)) return;
  if(yoshimoto) {
    static const uint32_t row=[] {
      auto* memory=REX_KERNEL_MEMORY();const uint32_t address=memory->SystemHeapAlloc(2);
      if(address) {auto* base=memory->virtual_membase();REX_STORE_U8(address,49);REX_STORE_U8(address+1,255);}
      return address;
    }();
    if(row) table.u64=row;
    return;
  }
  static const uint32_t row=[] {
    auto* memory=REX_KERNEL_MEMORY();const uint32_t address=memory->SystemHeapAlloc(2);
    if(address) {auto* base=memory->virtual_membase();REX_STORE_U8(address,41);REX_STORE_U8(address+1,46);}
    return address;
  }();
  if(row) table.u64=row;
}
