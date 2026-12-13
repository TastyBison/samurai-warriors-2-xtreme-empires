"""Exercise the production diagnostic helpers and wrappers without starting a game."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-rex10/captures/2026-12-05/cleanup-window'
s=(ROOT/'empires-rex10/src/recomp/RuntimeHooks.cpp').read_text()
def extract(marker):
    start=s.index(marker); brace=s.index('{',start); depth=1; end=brace+1
    while depth:
        depth+=(s[end]=='{')-(s[end]=='}');end+=1
    return s[start:end]
prefix=r'''
#include "recomp/DefeatCleanupDiagnostics.h"
#include <atomic>
#include <cassert>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <thread>
#include <vector>
using uint8_t=std::uint8_t;
union Reg { uint64_t u64{}; uint32_t u32; };
using PPCRegister=Reg;
struct PPCContext { Reg r1,r3,r4,r5; uint64_t lr{}; };
bool enabled=true, continuous=false, released=false;
namespace sw2e::officers {bool GraciaEnabled(){return true;}}
unsigned reads=0, calls=0, memory_queries=0;
std::array<uint32_t,1024> arena{};
#define REXCVAR_GET(name) cvar_##name
#define cvar_sw2e_heap_failure_snapshot enabled
#define cvar_sw2e_heap_trace_continuous continuous
#define cvar_sw2e_initialize_audio_dispatch_map enabled
#define REX_FUNC(name) void name(PPCContext& ctx,uint8_t* base)
#define REX_LOAD_U32(a) load(a)
#define REX_LOAD_U8(a) (assert((a)<arena.size()*4),reinterpret_cast<uint8_t*>(arena.data())[(a)])
#define REXLOG_ERROR(...) ((void)0)
#define REXLOG_INFO(...) ((void)0)
#define REX_STORE_U32(a,v) (arena.at((a)/4)=(v))
uint32_t GetCurrentThreadId(){return 7;}
struct Memory {uint8_t* virtual_membase(){return nullptr;}} test_memory;
#define REX_KERNEL_MEMORY() (&test_memory)
uint32_t load(uint32_t a){assert(!released);++reads;return arena.at(a/4);}
namespace sw2e::hooks {
bool GuestRangeIsCommitted(uint8_t*,uint32_t a,uint32_t n,bool){++memory_queries;return uint64_t(a)+n<=arena.size()*4;}
}
void native(PPCContext& ctx,uint8_t*) {++calls;released=true;ctx.r3.u32=99;}
void __imp__sub_82388D30(PPCContext&c,uint8_t*b){native(c,b);}
void __imp__sub_82385478(PPCContext&c,uint8_t*b){native(c,b);}
void __imp__sub_82354E48(PPCContext&c,uint8_t*b){native(c,b);}
void __imp__sub_82357500(PPCContext&c,uint8_t*b){native(c,b);}
void __imp__sub_82388C18(PPCContext&,uint8_t*){++calls;assert(arena[0x100/4+2]==0);assert(arena[0x100/4+5]==0);}
void __imp__sub_82203D30(PPCContext&c,uint8_t*b){assert(sw2e::diagnostics::cleanup_window.Active());native(c,b);}
void __imp__sub_82203868(PPCContext&c,uint8_t*b){assert(!sw2e::diagnostics::cleanup_window.Active());native(c,b);}
void __imp__sub_8221DC30(PPCContext&c,uint8_t*b){assert(!sw2e::diagnostics::cleanup_window.Active());native(c,b);}
uint64_t DiagnosticClockMs(){return 1000;}
namespace sw2e::stats {void BeginBattle(){} void EndBattle(){}}
'''
helper=extract('bool DefeatDiagnosticsEnabled()')+'\n'+extract('void RecordAudioCleanup(')
transitions='\n'.join(extract('extern "C" REX_FUNC(sub_'+name+')') for name in ['82203D30','82203868','8221DC30'])
wrappers=s[s.index('#define SW2E_AUDIO_CLEANUP_HOOK'):s.index('#define SW2E_PASSTHROUGH_HOOK')]
ctor=extract('extern "C" REX_FUNC(sub_82388C18)')
snapshot=extract('void SnapshotMalformedHeapLink(')
main=r'''
int main(){
  using namespace sw2e::diagnostics;
  CleanupWindow window;
  assert(!window.Active());window.Arm(1000);assert(window.Active());
  assert(!window.Expire(60999));assert(window.Expire(61000));assert(!window.Active());
  window.Arm(2000);window.Disarm();assert(!window.Active());
  auto readable=[](uint32_t a,uint32_t n){return a>=0x1000 && uint64_t(a)+n<=0x2000;};
  assert(InvalidLinks(0x1000,0x1008,readable)==0);
  // Exact Dec 3 crash: backward valid, forward 0x12000000 invalid.
  assert(InvalidLinks(0x1000,0x12000000,readable)==2);
  assert(InvalidLinks(0x12000000,0x1000,readable)==1);
  assert(InvalidLinks(0,0,readable)==3);
  assert(InvalidLinks(0x1001,0x1002,readable)==3);
  assert(InvalidLinks(0x1000,0xfffffffc,readable)==2);
  assert(InvalidLinks(0x1000,0x1ffc,readable)==2);
  CleanupHistory history;
  std::vector<std::thread> workers;
  for(unsigned t=0;t<8;++t)workers.emplace_back([&]{for(unsigned i=0;i<500;++i)history.Add({});});
  for(auto& t:workers)t.join();
  const auto copy=history.Copy();assert(copy.next==4000);
  for(uint64_t i=4000-history.capacity;i<4000;++i)assert(copy.events[i%history.capacity].sequence==i);
  std::ostringstream out;history.Write(out);assert(out.str().find("header[-16..-4]")!=std::string::npos);
  PPCContext c{};c.r1.u32=0x200;c.r3.u32=0x100;c.r4.u32=4;c.r5.u32=0x100;c.lr=0x82388d74;
  // Gameplay: the actual heap/audio probes must not query memory or grow history.
  cleanup_window.Disarm();enabled=true;continuous=false;
  auto before=cleanup_history.Copy().next;memory_queries=reads=0;
  for(unsigned i=0;i<10000;++i){
    c.r3.u32=0x100;released=false;
    sub_82388D30(c,nullptr);
    PPCRegister back{},forward{},dummy{};back.u32=0x100;forward.u32=0x12000000;
    SnapshotMalformedHeapLink(0x8235551c,back,forward,dummy,dummy,dummy,dummy,dummy);
  }
  assert(memory_queries==0 && reads==0 && cleanup_history.Copy().next==before);
  // Battle cleanup arms before audio teardown. Native result/registers retained.
  calls=0;c.r3.u32=0x100;sub_82203D30(c,nullptr);
  assert(calls==1 && c.r3.u32==99 && cleanup_window.Active());
  auto check=[&](auto wrapper,bool diagnostic,bool scoped){
    enabled=diagnostic;released=false;reads=0;calls=0;c.r3.u32=0x100;
    const auto initial=cleanup_history.Copy().next;
    {CleanupScope scope(scoped);wrapper(c,nullptr);}
    assert(calls==1 && c.r3.u32==99 && c.r1.u32==0x200 && c.r4.u32==4 && c.r5.u32==0x100 && c.lr==0x82388d74);
    assert(cleanup_depth==0);
    if(diagnostic && (scoped || wrapper==sub_82388D30 || wrapper==sub_82385478)){
      assert(reads==10);auto snap=cleanup_history.Copy();assert(snap.next==initial+2);
      assert(snap.events[initial%history.capacity].valid==0x3ff);
      assert(snap.events[(initial+1)%history.capacity].valid==0);
    }else{assert(reads==0);assert(cleanup_history.Copy().next==initial);}
  };
  check(sub_82388D30,true,false);check(sub_82385478,true,false);
  check(sub_82354E48,true,true);check(sub_82357500,true,true);
  check(sub_82354E48,true,false);check(sub_82357500,false,true);check(sub_82388D30,false,false);
  released=false;enabled=true;c.r3.u32=0x100;arena.fill(0x12345678);
  sub_82388C18(c,nullptr);assert(cleanup_depth==0);
  sub_82203868(c,nullptr);assert(!cleanup_window.Active());
  cleanup_window.Arm(1000);sub_8221DC30(c,nullptr);assert(!cleanup_window.Active());
  continuous=true;assert(DefeatDiagnosticsEnabled());continuous=false;
  cleanup_window.Arm(1000);
  // Exercise the actual production snapshot function against the captured link pair.
  std::filesystem::create_directory("diagnostic-test-output");
  std::filesystem::current_path("diagnostic-test-output");
  PPCRegister back{},forward{},block{},neighbour{},heap{},size{},stack{};
  enabled=false;cleanup_window.Disarm();released=false;
  back.u32=0x100;forward.u32=0;block.u32=0x200;neighbour.u32=0x300;
  heap.u32=0x400;size.u32=0x500;stack.u32=0x600;
  SnapshotMalformedHeapLink(0x8235551c,back,forward,block,neighbour,heap,size,stack);
  assert(back.u32==0x100 && forward.u32==0 && block.u32==0x200 && stack.u32==0x600);
  std::ifstream file("heap-defeat-diagnostic.txt");
  const std::string contents((std::istreambuf_iterator<char>(file)),{});
  assert(contents.find("forward=0 invalid_mask=2")!=std::string::npos);
  assert(std::filesystem::file_size("defeat-audio-cleanup-trace.txt")>100);
  std::cout<<"PASS: 10000 gameplay heap/audio probe pairs perform ZERO memory queries/reads/history writes; actual cleanup hook arms before native teardown; actual pre-battle/battle hooks disarm; window expires; Gracia null-link snapshot with tracing disabled; 4000 concurrent events; ownership/free wrappers preserve guest behavior; no post-release reads\n";
}
'''
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'defeat-diagnostics-regression.cpp').write_text(prefix+helper+'\n'+transitions+'\n'+wrappers+'\n'+ctor+'\n'+snapshot+'\n'+main)
print(OUT/'defeat-diagnostics-regression.cpp')
