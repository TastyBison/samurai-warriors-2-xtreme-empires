"""Compile the actual generated stream update/reset and production lock hooks.

Reproduce the captured query->teardown->set interleaving with two host threads.
No game launch or save access. Run the emitted C++ harness with clang-cl/MSVC.
"""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-rex10/captures/2026-12-02/crash-1637'


def extract(text, marker):
    start=text.index(marker);brace=text.index('{',start);depth=1;end=brace+1
    while depth:
        depth += (text[end]=='{')-(text[end]=='}');end+=1
    return text[start:end]


PREFIX=r'''
#include "recomp/AudioStreamLifetime.h"
#include "recomp/DefeatCleanupDiagnostics.h"
#include <array>
#include <atomic>
#include <bit>
#include <condition_variable>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <thread>
#include <vector>
using u8=uint8_t;
std::array<u8,0x40000> arena{};
union Reg {uint64_t u64{};int64_t s64;uint32_t u32;int32_t s32;uint16_t u16;uint8_t u8;};
union FloatReg {double f64{};};
union PPCRegister {uint64_t u64{};uint32_t u32;float f32;double f64;};
struct FPSCR {void disableFlushMode(){}};
struct XER{};
struct CR {bool eq{},lt{},gt{};template<class T>void compare(T a,T b,XER&){eq=a==b;lt=a<b;gt=a>b;}void compare(double a,double b){eq=a==b;lt=a<b;gt=a>b;}};
struct PPCContext {Reg r1,r3,r4,r5,r9,r10,r11,r12,r29,r30,r31;FloatReg f0,f1;uint64_t lr{};CR cr6;XER xer;FPSCR fpscr;};
void RecordAudioCleanup(uint32_t,uint32_t,uint32_t,const PPCContext&,uint8_t*,bool){}
bool DefeatDiagnosticsEnabled(){return false;}
union Temp {uint32_t u32;float f32;};
void range(uint32_t a,unsigned n){if(uint64_t(a)+n>arena.size())throw std::runtime_error("arena bounds");}
uint32_t load32(uint32_t a){if(a==0x820B7E40)return 0;if(a==0x820B7E3C)return std::bit_cast<uint32_t>(1.f);range(a,4);return uint32_t(arena[a])<<24|uint32_t(arena[a+1])<<16|uint32_t(arena[a+2])<<8|arena[a+3];}
void store32(uint32_t a,uint32_t v){range(a,4);for(unsigned i=0;i<4;++i)arena[a+i]=uint8_t(v>>(24-8*i));}
uint64_t load64(uint32_t a){return uint64_t(load32(a))<<32|load32(a+4);}
void store64(uint32_t a,uint64_t v){store32(a,uint32_t(v>>32));store32(a+4,uint32_t(v));}
#define REX_LOAD_U32(a) load32(a)
#define REX_STORE_U32(a,v) store32(a,v)
#define REX_LOAD_U64(a) load64(a)
#define REX_STORE_U64(a,v) store64(a,v)
#define REX_LOAD_U8(a) (range(a,1),arena[a])
#define REX_STORE_U8(a,v) (range(a,1),arena[a]=uint8_t(v))
#define REX_STORE_U16(a,v) (range(a,2),arena[a]=uint8_t((v)>>8),arena[(a)+1]=uint8_t(v))
#define REX_FUNC_PROLOGUE()
#define DEFINE_REX_FUNC(name) void name(PPCContext&ctx,u8*base)
#define REX_FUNC(name) void name(PPCContext&ctx,u8*base)
#define REXCVAR_GET(name) fix_enabled
bool fix_enabled=true;
namespace sw2e::hooks {void LogHookHitOnce(std::atomic_bool&,uint32_t,const char*){}void LogHookCall(std::atomic_uint32_t&,uint32_t,const char*,PPCContext&){} }
void __savegprlr_29(PPCContext&c,u8*){store64(c.r1.u32-32,c.r29.u64);store64(c.r1.u32-24,c.r30.u64);store64(c.r1.u32-16,c.r31.u64);store32(c.r1.u32-8,c.r12.u32);}
void __restgprlr_29(PPCContext&c,u8*){c.r29.u64=load64(c.r1.u32-32);c.r30.u64=load64(c.r1.u32-24);c.r31.u64=load64(c.r1.u32-16);c.lr=load32(c.r1.u32-8);}
void __imp__RtlEnterCriticalSection(PPCContext&,u8*){}
void __imp__RtlLeaveCriticalSection(PPCContext&,u8*){}
void sub_8248E9D0(PPCContext&c,u8*){range(c.r3.u32,c.r5.u32);std::memset(arena.data()+c.r3.u32,c.r4.u8,c.r5.u32);}
constexpr uint32_t owner=0x1000;
std::array<std::atomic_bool,3> alive{};
std::atomic_uint null_sets{},dead_sets{},releases{},queries{},sets{};
std::vector<uint32_t> volumes;
std::mutex gate_mutex;std::condition_variable gate;
bool requested{},attempting{},finished{},interleave{};
unsigned target_channel{};
bool active=true;
void sub_82385138(PPCContext&c,u8*){unsigned i=(c.r3.u32-0x6000)/0x100;if(i>=3||!alive[i].exchange(false))throw std::runtime_error("invalid/double release");++releases;}
void sub_82385268(PPCContext&c,u8*){
 unsigned i=(c.r3.u32-0x6000)/0x100;if(i>=3||!alive[i])throw std::runtime_error("invalid query");++queries;
 if(interleave&&i==target_channel){std::unique_lock lock(gate_mutex);requested=true;gate.notify_all();gate.wait(lock,[]{return attempting;});if(!fix_enabled)gate.wait(lock,[]{return finished;});}
 REX_STORE_U8(c.r4.u32,active?1:0);
}
void sub_82385210(PPCContext&c,u8*){
 if(!c.r3.u32){++null_sets;return;}unsigned i=(c.r3.u32-0x6000)/0x100;
 if(i>=3||!alive[i]){++dead_sets;return;}
 ++sets;auto outer=c.r4.u32;auto list=load32(outer+4);auto pairs=load32(list+4);
 if(arena[outer]!=1||arena[list]!=0||arena[pairs]!=2)throw std::runtime_error("volume packet changed");
 auto values=load32(pairs+4);volumes.push_back(load32(values+4));volumes.push_back(load32(values+12));
}
'''

TAIL=r'''
void require(bool v,const char*msg){if(!v)throw std::runtime_error(msg);}
PPCContext setup(unsigned channels){
 arena.fill(0);null_sets=0;dead_sets=0;releases=0;queries=0;sets=0;volumes.clear();requested=attempting=finished=false;
 store32(owner+4216,channels);for(unsigned i=0;i<3;++i){alive[i]=i<channels;store32(owner+388+i*1272,i<channels?0x6000+i*0x100:0);}
 PPCContext c;c.r1.u64=0x30000;c.r3.u64=owner;c.r31.u64=0x98765432;c.lr=0x12345678;c.f1.f64=.6;return c;
}
void run_race(bool enabled,unsigned channels,unsigned target){
 fix_enabled=enabled;interleave=true;active=true;target_channel=target;auto ctx=setup(channels);
 std::thread cleanup([&]{
  {std::unique_lock lock(gate_mutex);gate.wait(lock,[]{return requested;});attempting=true;gate.notify_all();}
  PPCContext c;c.r1.u64=0x28000;c.r3.u64=owner+380+target*1272;c.lr=0x11111111;sub_8234C7A8(c,arena.data());
  require(c.r1.u32==0x28000&&c.lr==0x11111111,"reset return state");
  {std::lock_guard lock(gate_mutex);finished=true;}gate.notify_all();
 });
 sub_8234D7B8(ctx,arena.data());cleanup.join();
 require(ctx.r1.u32==0x30000&&ctx.lr==0x12345678&&ctx.r31.u32==0x98765432&&ctx.r3.u32==0,"update return state");
 require(releases==1&&load32(owner+388+target*1272)==0,"reset did not finish");
 if(enabled)require(null_sets==0&&dead_sets==0&&sets==channels,"fixed lifetime failure");
 else require(null_sets==1,"original race not reproduced");
}
int main(){
 // The captured second-channel case, and the corresponding first/third cases.
 for(unsigned count=1;count<=3;++count)for(unsigned target=0;target<count;++target)run_race(false,count,target);
 for(unsigned repeat=0;repeat<100;++repeat)for(unsigned count=1;count<=3;++count)for(unsigned target=0;target<count;++target)run_race(true,count,target);
 // Ordinary channel counts and inactive-status behavior remain unchanged.
 interleave=false;
 for(unsigned count=0;count<=3;++count)for(bool enabled:{false,true})for(bool status:{false,true}){
  fix_enabled=enabled;active=status;auto ctx=setup(count);sub_8234D7B8(ctx,arena.data());
  require(queries==count&&sets==(status?count:0)&&releases==0,"ordinary behavior changed");
  for(auto v:volumes)require(v==std::bit_cast<uint32_t>(.6f),"volume value changed");
 }
 std::cout<<"PASS: six original query/teardown/set races reproduced; 600 synchronized races preserve voice lifetime, complete reset, packet contents and guest return state; ordinary 0..3-channel active/inactive cases preserved.\n";
}
'''


def main():
    result=PREFIX
    for name in ['8234C7A8','8234D7B8']:
        marker=f'DEFINE_REX_FUNC(sub_{name})'
        for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
            s=p.read_text(encoding='utf-8')
            if marker in s:
                result+='\n'+extract(s,marker).replace(marker,f'DEFINE_REX_FUNC(__imp__sub_{name})')+'\n';break
        else:raise ValueError(name)
    s=(ROOT/'empires-rex10/src/recomp/RuntimeHooks.cpp').read_text(encoding='utf-8')
    for name in ['8234C7A8','8234D7B8']:
        result+='\n'+extract(s,f'extern "C" REX_FUNC(sub_{name})')+'\n'
    path=OUT/'stream-lifetime-regression.cpp';path.write_text(result+TAIL,encoding='utf-8');print(path)


if __name__=='__main__':main()
