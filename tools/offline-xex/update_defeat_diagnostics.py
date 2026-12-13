"""One-time source migration for paired heap-link and audio ownership diagnostics."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'empires-rex10/src/recomp/RuntimeHooks.cpp'
s=p.read_text()
assert 'DefeatCleanupDiagnostics.h' not in s
s=s.replace('#include "recomp/AudioStreamLifetime.h"','#include "recomp/AudioStreamLifetime.h"\n#include "recomp/DefeatCleanupDiagnostics.h"')
helper=r'''
namespace {
void RecordAudioCleanup(uint32_t site, uint32_t phase, uint32_t object,
                        const PPCContext& ctx, uint8_t* base, bool read_object) {
  if (!REXCVAR_GET(sw2e_heap_failure_snapshot)) return;
  sw2e::diagnostics::CleanupEvent event{};
  event.thread = GetCurrentThreadId();
  event.site = site; event.phase = phase; event.object = object;
  event.caller = static_cast<uint32_t>(ctx.lr); event.stack = ctx.r1.u32;
  event.argument4 = ctx.r4.u32; event.argument5 = ctx.r5.u32;
  // Never dereference a released object on the return path.
  if (read_object && object >= 16 && object <= UINT32_MAX - 23) {
    for (unsigned index = 0; index < event.words.size(); ++index) {
      const auto address = object - 16 + index * 4;
      if (sw2e::hooks::GuestRangeIsCommitted(base, address, 4, false)) {
        event.words[index] = REX_LOAD_U32(address);
        event.valid |= 1u << index;
      }
    }
  }
  sw2e::diagnostics::cleanup_history.Add(event);
}
} // namespace

// Scope only audio ownership operations; unrelated game frees do not fill the ring.
#define SW2E_AUDIO_CLEANUP_HOOK(symbol, site) \
  extern "C" REX_FUNC(symbol) { \
    const bool enabled = REXCVAR_GET(sw2e_heap_failure_snapshot); \
    sw2e::diagnostics::CleanupScope scope(enabled); \
    const uint32_t object = ctx.r3.u32; \
    RecordAudioCleanup(site, 0, object, ctx, base, true); \
    __imp__##symbol(ctx, base); \
    RecordAudioCleanup(site, 1, object, ctx, base, false); \
  }
SW2E_AUDIO_CLEANUP_HOOK(sub_82388D30, 0x82388D30)
SW2E_AUDIO_CLEANUP_HOOK(sub_82385478, 0x82385478)
#undef SW2E_AUDIO_CLEANUP_HOOK

#define SW2E_AUDIO_FREE_HOOK(symbol, site, object_register) \
  extern "C" REX_FUNC(symbol) { \
    const bool trace = REXCVAR_GET(sw2e_heap_failure_snapshot) && sw2e::diagnostics::cleanup_depth; \
    const uint32_t object = ctx.object_register.u32; \
    if (trace) RecordAudioCleanup(site, 0, object, ctx, base, true); \
    __imp__##symbol(ctx, base); \
    if (trace) RecordAudioCleanup(site, 1, object, ctx, base, false); \
  }
SW2E_AUDIO_FREE_HOOK(sub_82354E48, 0x82354E48, r3)
SW2E_AUDIO_FREE_HOOK(sub_82357500, 0x82357500, r5)
#undef SW2E_AUDIO_FREE_HOOK

'''
s=s.replace('#define SW2E_PASSTHROUGH_HOOK(symbol, address)',helper+'#define SW2E_PASSTHROUGH_HOOK(symbol, address)',1)
s=s.replace('extern "C" REX_FUNC(sub_8234C7A8) {','extern "C" REX_FUNC(sub_8234C7A8) {\n  sw2e::diagnostics::CleanupScope scope(REXCVAR_GET(sw2e_heap_failure_snapshot));\n  const auto object = ctx.r3.u32;\n  RecordAudioCleanup(0x8234C7A8, 0, object, ctx, base, true);')
start=s.index('extern "C" REX_FUNC(sub_8234C7A8)')
end=s.index('\nextern "C" REX_FUNC(sub_8234D7B8)',start)
s=s[:start]+s[start:end].replace('  });\n}', '  });\n  RecordAudioCleanup(0x8234C7A8, 1, object, ctx, base, false);\n}')+s[end:]
s=s.replace('extern "C" REX_FUNC(sub_82388C18) {','extern "C" REX_FUNC(sub_82388C18) {\n  sw2e::diagnostics::CleanupScope scope(REXCVAR_GET(sw2e_heap_failure_snapshot));\n  RecordAudioCleanup(0x82388C18, 0, ctx.r3.u32, ctx, base, true);')
s=s.replace('  __imp__sub_82388C18(ctx, base);','  __imp__sub_82388C18(ctx, base);\n  RecordAudioCleanup(0x82388C18, 1, object, ctx, base, true);')
s=s.replace('uint32_t site, const PPCRegister& link,','uint32_t site, const PPCRegister& link, const PPCRegister& forward,')
s=s.replace('  if (sw2e::hooks::GuestRangeIsCommitted(base, link.u32, 4, false)) return;', '''  const unsigned invalid = sw2e::diagnostics::InvalidLinks(link.u32, forward.u32,
      [&](uint32_t address, uint32_t length) {
        return sw2e::hooks::GuestRangeIsCommitted(base, address, length, false);
      });
  if (!invalid) return;''')
s=s.replace('<< "site=" << site << " link=" << link.u32','<< "site=" << site << " backward=" << link.u32\n         << " forward=" << forward.u32 << " invalid_mask=" << invalid')
s=s.replace('  dump("current block",','  dump("backward link", link.u32, 0x40);\n  dump("forward link", forward.u32, 0x40);\n  dump("current block",')
s=s.replace('  output.flush();\n  REXLOG_ERROR("SM2 malformed heap link', '''  output.flush();
  std::ofstream trace("defeat-audio-cleanup-trace.txt", std::ios::trunc);
  trace << std::hex;
  sw2e::diagnostics::cleanup_history.Write(trace);
  trace.flush();
  REXLOG_ERROR("SM2 malformed heap link''')
s=s.replace('  void name(PPCRegister& link, PPCRegister& block, PPCRegister& neighbour,', '  void name(PPCRegister& link, PPCRegister& forward, PPCRegister& block, PPCRegister& neighbour,')
s=s.replace('SnapshotMalformedHeapLink(site, link, block,', 'SnapshotMalformedHeapLink(site, link, forward, block,')
s=s.replace('SW2E_LOGGING_PASSTHROUGH_HOOK(sub_82385138, 0x82385138)', '''extern "C" REX_FUNC(sub_82385138) {
  static std::atomic_bool seen{};
  static std::atomic_uint32_t hits{};
  sw2e::hooks::LogHookHitOnce(seen, 0x82385138, "sub_82385138");
  sw2e::hooks::LogHookCall(hits, 0x82385138, "sub_82385138", ctx);
  sw2e::diagnostics::CleanupScope scope(REXCVAR_GET(sw2e_heap_failure_snapshot));
  const auto object = ctx.r3.u32;
  RecordAudioCleanup(0x82385138, 0, object, ctx, base, true);
  __imp__sub_82385138(ctx, base);
  RecordAudioCleanup(0x82385138, 1, object, ctx, base, false);
}''')
p.write_text(s)
p=ROOT/'empires-rex10/samurai_warriors_2_empires_manifest.toml'
s=p.read_text();assert s.count('["r11", "r30", "r31", "r29", "r27", "r1"]')==4
p.write_text(s.replace('["r11", "r30", "r31", "r29", "r27", "r1"]','["r11", "r10", "r30", "r31", "r29", "r27", "r1"]'))
p=ROOT/'empires-rex10/generated/default/samurai_warriors_2_empires_recomp.73.cpp'
s=p.read_text();assert s.count('(ctx.r11, ctx.r30, ctx.r31, ctx.r29, ctx.r27, ctx.r1)')==4
s=s.replace('(ctx.r11, ctx.r30, ctx.r31, ctx.r29, ctx.r27, ctx.r1)','(ctx.r11, ctx.r10, ctx.r30, ctx.r31, ctx.r29, ctx.r27, ctx.r1)')
s=s.replace('(PPCRegister& r11, PPCRegister& r30, PPCRegister& r31, PPCRegister& r29, PPCRegister& r27, PPCRegister& r1)', '(PPCRegister& r11, PPCRegister& r10, PPCRegister& r30, PPCRegister& r31, PPCRegister& r29, PPCRegister& r27, PPCRegister& r1)')
p.write_text(s)
print('Updated runtime, four manifest probes, and matching generated call sites; no allocator operations changed.')
