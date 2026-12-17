"""Compile the production Gracia adapter with real native getter bodies.

The generated program is a bounded synthetic memory fixture, not a game launch.
"""
from pathlib import Path
import json,re

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-rex10/captures/2026-12-04/gracia-slot'
SOURCE=ROOT/'empires-rex10/src/recomp'
AUDIT=ROOT/'tools/offline-xex/gracia'

PREFIX=r'''
#include <windows.h>
#include <array>
#include <bit>
#include <cstdint>
#include <cstring>
#include <span>
#include <vector>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <iostream>
#include <cassert>
#include "recomp/AdditionalOfficerSlots.h"
#define REX_PLATFORM_WIN32 1
#define REXCVAR_DEFINE_BOOL(name,...) bool name=false
#define REXCVAR_DECLARE(type,name) extern type name
#define REXCVAR_GET(name) name
#define REXLOG_WARN(...) ((void)0)
#define REXLOG_ERROR(...) ((void)0)
#define REX_FUNC(name) void name(PPCContext& ctx,uint8_t* base)
#define DEFINE_REX_FUNC(name) void name(PPCContext& ctx,uint8_t* base)
#define REX_FUNC_PROLOGUE() ((void)0)
union PPCRegister {uint64_t u64{};int64_t s64;uint32_t u32;int32_t s32;uint16_t u16;};
struct XER {bool ca{};};
struct PPCCRRegister {
 bool lt{},eq{},gt{};
 template<class T>void compare(T a,T b,const XER&){lt=a<b;eq=a==b;gt=a>b;}
};
struct PPCContext {
 PPCRegister r0,r1,r2,r3,r4,r5,r6,r7,r8,r9,r10,r11,r12,r13,r14,r15,
 r16,r17,r18,r19,r20,r21,r22,r23,r24,r25,r26,r27,r28,r29,r30,r31;
 PPCCRRegister cr6;XER xer;uint64_t lr{};PPCRegister ctr;
};
uint32_t mapped(uint32_t a){return a>=0x80000000?0x100000+(a&0xfffff):a;}
uint16_t get16(const uint8_t*b,uint32_t a){a=mapped(a);return uint16_t(b[a])<<8|b[a+1];}
uint32_t get32(const uint8_t*b,uint32_t a){return uint32_t(get16(b,a))<<16|get16(b,a+2);}
uint64_t get64(const uint8_t*b,uint32_t a){return uint64_t(get32(b,a))<<32|get32(b,a+4);}
void put16(uint8_t*b,uint32_t a,uint16_t v){a=mapped(a);b[a]=uint8_t(v>>8);b[a+1]=uint8_t(v);}
void put32(uint8_t*b,uint32_t a,uint32_t v){put16(b,a,uint16_t(v>>16));put16(b,a+2,uint16_t(v));}
void put64(uint8_t*b,uint32_t a,uint64_t v){put32(b,a,uint32_t(v>>32));put32(b,a+4,uint32_t(v));}
#define REX_LOAD_U8(a) base[mapped(uint32_t(a))]
#define REX_LOAD_U16(a) get16(base,uint32_t(a))
#define REX_LOAD_U32(a) get32(base,uint32_t(a))
#define REX_LOAD_U64(a) get64(base,uint32_t(a))
#define REX_STORE_U8(a,v) (base[uint32_t(a)]=uint8_t(v))
#define REX_STORE_U16(a,v) put16(base,uint32_t(a),v)
#define REX_STORE_U32(a,v) put32(base,uint32_t(a),v)
#define REX_STORE_U64(a,v) put64(base,uint32_t(a),v)
std::vector<uint8_t> arena(0x400000);
constexpr uint32_t native_pool=0x1000,save_buffer=0x200000;
uint32_t allocation_cursor=0x40000;
struct Memory {
 uint8_t*virtual_membase(){return arena.data();}
 uint32_t SystemHeapAlloc(uint32_t n){uint32_t p=allocation_cursor;allocation_cursor+=n+16;return p;}
}fixture_memory;
#define REX_KERNEL_MEMORY() (&fixture_memory)
unsigned native_calls=0,queries=0;
namespace sw2e::hooks {
bool GuestRangeIsCommitted(uint8_t*,uint32_t address,size_t size,bool){++queries;return address && uint64_t(address)+size<=arena.size();}
}
std::array<uint8_t,sw2e::officers::kNativeSnapshotBytes> serialized{};
void __imp__sub_8217D640(PPCContext&c,uint8_t*){c.r3.u64=native_pool;}
void __imp__sub_8217D6E8(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0xb00b;}
void __imp__sub_8217DB90(PPCContext&c,uint8_t*b){++native_calls;std::memcpy(b+c.r3.u32,serialized.data(),serialized.size());c.r3.u64=0xbeef;}
void __imp__sub_8217DA98(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0xcafe;}
void __imp__sub_821657A0(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0x777;}
void __imp__sub_82161920(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0x778;}
void __imp__sub_82161998(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0x779;}
void __imp__sub_821A00B0(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=c.r3.u32==3?1:0;}
constexpr uint32_t selection_state=0x300000;
void sw2e_gracia_selection_bucket(PPCRegister&);
void __imp__sub_822D8AC8(PPCContext&,uint8_t*);
void sub_821618D8(PPCContext&,uint8_t*);
void sub_8221FE48(PPCContext&c,uint8_t*){c.r3.u64=selection_state-11376;}
void sub_822C8918(PPCContext&,uint8_t*){} // Sorting order is independent of capacity/identity.
void __savegprlr_25(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=25;i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}
void __restgprlr_25(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=25;i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}
void __savegprlr_29(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=29;i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}
void __restgprlr_29(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=29;i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}
void sub_821AD5D8(PPCContext&c,uint8_t*){c.r3.u64=0;}
void __imp__sub_822CED40(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=(c.r3.u32==35||c.r3.u32==36)?6:9;}
void __imp__sub_821A7A98(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0x701;}
void __imp__sub_821A78A0(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0x702;}
void __imp__sub_821A79C8(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=0x703;}
void sub_82331A30(PPCContext&c,uint8_t*){assert(c.r3.u32==68);c.r3.u64=123;}
void sub_8217D650(PPCContext&c,uint8_t*){c.r3.u64=0x20000;}
void sub_82178B30(PPCContext&c,uint8_t*){c.r3.u64=25;}
void __imp__sub_82193020(PPCContext&c,uint8_t*){++native_calls;c.r3.u64=415;}
extern "C" REX_FUNC(sub_8217D640);
'''

TAIL=r'''
PPCContext context(uint32_t id){PPCContext c{};c.r3.u32=id;c.r1.u64=0x3ff000;c.r31.u64=0x12345678;c.lr=0x99887766;return c;}
int main(){
 using namespace sw2e::officers;
 auto*base=arena.data();
 std::filesystem::create_directories("working/mods/gracia");
 std::filesystem::current_path("working");
 std::filesystem::remove_all("mods/gracia/campaign-slots");
 Record defaults{};defaults[0]=2;defaults[1]=83;defaults[80]=2;defaults[82]=25;
 defaults[84]=0;defaults[89]=49;defaults[90]=70;defaults[76]=1;defaults[77]=108;defaults[74]=7;defaults[75]=208;
 {
  std::ofstream file("mods/gracia/default-officer.bin",std::ios::binary|std::ios::trunc);
  file.write("XGOD\0\0\0\1",8);file.write(reinterpret_cast<const char*>(defaults.data()),defaults.size());
 }
 for(uint32_t id=0;id<=415;++id){put16(base,native_pool+id*156,uint16_t(id+100));base[native_pool+id*156+89]=uint8_t(id%200);}
 std::vector<uint8_t> native_before(base+native_pool,base+native_pool+416*156);
 auto run=[&](auto fn,uint32_t id){auto c=context(id);fn(c,base);assert(c.r31.u64==0x12345678 && c.r1.u32==0x3ff000 && c.lr==0x99887766);return c.r3.u32;};
 sw2e_gracia_slot=false;
 for(auto id:{0u,400u,414u,415u,416u,417u,0xffffffffu}) {
  const unsigned canonical=id<415?id:415;
  assert(run(sub_821618D8,id)==canonical+100);
 }
 assert(ExtraRecord()==0 && queries==0);
 {auto c=context(416);sub_821A00B0(c,base);assert(c.r3.u32==0);}
 sw2e_gracia_slot=true;
 const uint32_t extra=ExtraRecord();assert(extra && std::memcmp(base+extra,defaults.data(),156)==0);
 assert(run(sub_821618D8,416)==595);
 assert(run(sub_82162488,416)==364);
 assert(run(sub_82163298,416)==49);
 assert(run(sub_82163340,416)==70);
 assert(run(sub_82162870,416)==25);
 assert(run(sub_82162350,416)==2000);
 {auto c=context(416);sub_821A00B0(c,base);assert(c.r3.u32==1);}
 {auto c=context(3);sub_821A00B0(c,base);assert(c.r3.u32==1);}
 {auto c=context(4);sub_821A00B0(c,base);assert(c.r3.u32==0);}
 base[extra+82]=13;assert(run(sub_82162870,416)==13);
 for(auto id:{0u,400u,414u,415u,417u,0xffffffffu}) {
  const unsigned canonical=id<415?id:415;
  assert(run(sub_821618D8,id)==canonical+100);
 }
 assert(std::memcmp(native_before.data(),base+native_pool,native_before.size())==0);
 for(auto fn:{sub_821657A0,sub_82161920,sub_82161998}){
  auto c=context(416);fn(c,base);assert(!std::strcmp(reinterpret_cast<const char*>(base+c.r3.u32),"Gracia"));
 }
 // Full415-officer source list and all15 custom characters remain intact.
 constexpr uint32_t s=selection_state,group=s+152+2*415*4,group_count=s+108+2*4;
 for(uint32_t i=0;i<415;++i)put32(base,s+18412+i*4,i);
 put32(base,s+20072,415);put32(base,s+20076,400);
 auto select=context(0);select.r4.u32=416;sub_822D8AC8(select,base);
 assert(get32(base,group_count)==1 && get32(base,group)==416);
 uint32_t named_total=0;for(unsigned i=0;i<10;++i)named_total+=get32(base,s+108+i*4);
 assert(named_total==401 && get32(base,s+20)==2 && get32(base,s+64)==0);
 assert(get32(base,s+20072)==415 && get32(base,s+108+10*4)==15);
 for(uint32_t i=0;i<15;++i)assert(get32(base,s+152+10*415*4+i*4)==400+i);
 select=context(0);select.r4.u32=416;sub_822D8AC8(select,base);assert(get32(base,group_count)==1);
 put32(base,s+23404,1);put32(base,s+21744,416);
 select=context(0);select.r4.u32=415;sub_822D8AC8(select,base);assert(get32(base,group_count)==0);
 put32(base,s+23404,0);select=context(1);select.r4.u32=415;sub_822D8AC8(select,base);assert(get32(base,group_count)==1);
 select=context(595);sub_822CED40(select,base);assert(select.r3.u32==2);
 for(auto fn:{sub_821A7A98,sub_821A78A0,sub_821A79C8}){
  auto name=context(0x3fe000);name.r4.u32=32766;name.r5.u32=32766;fn(name,base);
  assert(name.r3.u32==0x3fe000 && !std::strcmp(reinterpret_cast<const char*>(base+0x3fe000),"Gracia"));
 }
 // The isolated test admits locked Kojiro/Katsuie without touching native unlocks.
 constexpr uint32_t test_count=s+108+6*4,test_group=s+152+6*415*4;
 put32(base,s+20072,0); // Reproduce their absence from the native source roster.
 select=context(0);sub_822D8AC8(select,base);assert(get32(base,test_count)==0);
 sw2e_xl_test_all_six=true;
 put16(base,native_pool+26*156,35);put16(base,native_pool+27*156,36);
 assert(run(sub_821618D8,26)==35 && run(sub_821618D8,27)==36);
 {auto source=context(0);sub_821FF770(source,base);
  assert(get32(base,s+20072)==3);
  assert(get32(base,s+18412)==3 && get32(base,s+18416)==26 && get32(base,s+18420)==27);
  assert(get32(base,s+21740)==0); // Native alternate roster deliberately omits unique officers0..27.
 }
 select=context(0);sub_822D8AC8(select,base);
 assert(get32(base,test_count)==2 && get32(base,test_group)==26 && get32(base,test_group+4)==27);
 select=context(0);sub_822D8AC8(select,base);assert(get32(base,test_count)==2);
 put32(base,s+23404,1);put32(base,s+21744,26);
 select=context(0);sub_822D8AC8(select,base);
 assert(get32(base,test_count)==1 && get32(base,test_group)==27);
 put32(base,s+23404,0);
 for(uint32_t id:{26u,27u}) {
   PPCRegister officer{};officer.u32=id;PPCCRRegister condition{};
   condition.compare<uint32_t>(id,0,XER{});sw2e_gracia_named_class(condition,officer);
   assert(condition.lt && !condition.eq && !condition.gt && officer.u32==id);
   auto unlock=context(id);sub_821A00B0(unlock,base);assert(unlock.r3.u32==1);
 }
 sw2e_xl_test_all_six=false;
 for(uint32_t id:{26u,27u}) {auto unlock=context(id);sub_821A00B0(unlock,base);assert(unlock.r3.u32==0);}
 {auto source=context(0);sub_821FF770(source,base);}
 select=context(0);sub_822D8AC8(select,base);assert(get32(base,test_count)==0);
 put16(base,native_pool+26*156,126);put16(base,native_pool+27*156,127);
 put32(base,s+20072,415);
 std::cout<<"PASS: real unlocked-source builder admits Kojiro/Katsuie in test mode; bucket insertion, exclusion and repeat safety pass; regular unlock behavior preserved.\n";
 // Real battle slot conversion for both first and second positions, not a stub.
 constexpr uint32_t roster=0x82900ca8,unitbase_pointer=0x827a6b80,unitbase_table=0x80000;
 put32(base,unitbase_pointer,unitbase_table);
 base[unitbase_table+595*44+6]=68;base[unitbase_table+595*44+7]=114;
 for(unsigned slot:{0u,1u}){
   put16(base,roster+slot*2,416);
   auto battle=context(0);battle.r4.u32=slot;sub_8233A060(battle,base);assert(battle.r3.u32==595);
 }
 for(auto id:{0u,400u,414u,415u,417u}){
   put16(base,roster+2,uint16_t(id));auto battle=context(0);battle.r4.u32=1;sub_8233A060(battle,base);
   assert(battle.r3.u32==(id<415?id+100:594));
 }
 assert(run(sub_82331B38,416)==123);
 assert(run(sub_82331B90,416)==2233);
 assert(run(sub_82193020,595)==416);
 for(auto fn:{sub_821678C0,sub_82167BE0}){auto ruler=context(3);ruler.r4.u32=416;fn(ruler,base);}
 assert(run(sub_82167928,3)==416 && run(sub_82167C50,3)==416);
 for(uint32_t id:{0u,400u,414u,415u,416u,417u,0xffffffffu}){
   PPCRegister officer{};officer.u32=id;PPCCRRegister condition{};condition.compare<uint32_t>(id,414,XER{});auto before=condition;
   sw2e_gracia_named_class(condition,officer);
   assert(officer.u32==id);if(id==416)assert(condition.lt&&!condition.eq&&!condition.gt);
   else assert(std::memcmp(&condition,&before,sizeof(condition))==0);
 }
 // Complete matrix over every generated guard: no other ID/register changes.
 GUARD_MATRIX
 // Real wrapper save/restore: native prefix unchanged, full extra record round trips.
 for(unsigned i=0;i<serialized.size();++i)serialized[i]=uint8_t(i*31+7);
 base[extra+84]=11;base[extra+89]=172;base[extra+90]=181;base[extra+151]=7;
 Record saved{};std::memcpy(saved.data(),base+extra,156);
 auto c=context(save_buffer);sub_8217DB90(c,base);assert(c.r3.u32==0xbeef);
 assert(std::memcmp(base+save_buffer,serialized.data(),serialized.size())==0);
 std::memset(base+extra,0,156);
 c=context(save_buffer);sub_8217DA98(c,base);assert(c.r3.u32==0xcafe);
 assert(std::memcmp(base+extra,saved.data(),156)==0);
 // A different campaign snapshot cannot inherit that record, even at the same save slot.
 base[save_buffer+100]^=1;c=context(save_buffer);sub_8217DA98(c,base);
 assert(std::memcmp(base+extra,defaults.data(),156)==0);
 // Pure codec rejects malformed, cross-campaign, wrong-version and invalid records.
 auto packed=PackSidecar(serialized,saved);Record restored{};assert(UnpackSidecar(packed,serialized,restored));
 assert(restored==saved);packed[0]^=1;assert(!UnpackSidecar(packed,serialized,restored));packed[0]^=1;
 packed[100]^=1;assert(!UnpackSidecar(packed,serialized,restored));packed[100]^=1;
 packed.back()=200; // loyalty isn't part of identity validation; preserve opaque fields.
 assert(UnpackSidecar(packed,serialized,restored));
 packed.resize(10);assert(!UnpackSidecar(packed,serialized,restored));
 auto invalid=saved;invalid[1]=82;assert(PackSidecar(serialized,invalid).empty());
 auto short_native=std::span(serialized).first(100);assert(PackSidecar(short_native,saved).empty());
 // Fresh campaign resets only the added record, not any existing stock/custom data.
 c=context(0);sub_8217D6E8(c,base);assert(c.r3.u32==0xb00b);
 assert(std::memcmp(base+extra,defaults.data(),156)==0);
 assert(std::memcmp(native_before.data(),base+native_pool,native_before.size())==0);
 // The second extra officer must coexist with Gracia, including native guards,
 // deployment, English names, selection exclusion and isolated sidecar snapshots.
 std::filesystem::create_directories("mods/yoshimoto");
 std::filesystem::remove_all("mods/yoshimoto/campaign-slots");
 Record ydefaults=defaults;ydefaults[1]=84;ydefaults[89]=88;ydefaults[90]=77;
 {
  std::ofstream f("mods/yoshimoto/default-officer.bin",std::ios::binary|std::ios::trunc);
  f.write("XGOD\0\0\0\1",8);f.write(reinterpret_cast<const char*>(ydefaults.data()),156);
 }
 sw2e_yoshimoto_slot=true;
 const uint32_t yextra=ExtraRecord(417);assert(yextra && yextra!=extra);
 assert(run(sub_821618D8,417)==596 && run(sub_82163298,417)==88 && run(sub_82163340,417)==77);
 assert(run(sub_82162870,417)==25 && run(sub_82193020,596)==417);
 assert(run(sub_821618D8,416)==595 && run(sub_821618D8,415)==515);
 for(auto fn:{sub_821657A0,sub_82161920,sub_82161998}) {
  auto name=context(417);fn(name,base);assert(!std::strcmp(reinterpret_cast<const char*>(base+name.r3.u32),"Yoshimoto Imagawa"));
 }
 for(auto fn:{sub_821A7A98,sub_821A78A0,sub_821A79C8}) {
  auto name=context(0x3fe000);name.r4.u32=32765;name.r5.u32=32765;fn(name,base);
  assert(!std::strcmp(reinterpret_cast<const char*>(base+0x3fe000),"Yoshimoto Imagawa"));
 }
 {auto unlock=context(417);sub_821A00B0(unlock,base);assert(unlock.r3.u32==1);}
 for(unsigned slot:{0u,1u}) {
  put16(base,roster+slot*2,417);auto battle=context(0);battle.r4.u32=slot;
  sub_8233A060(battle,base);assert(battle.r3.u32==596);
 }
 for(auto fn:{sub_821678C0,sub_82167BE0}){auto ruler=context(3);ruler.r4.u32=417;fn(ruler,base);}
 assert(run(sub_82167928,3)==417 && run(sub_82167C50,3)==417);
 put32(base,s+23404,0);select=context(0);select.r4.u32=417;sub_822D8AC8(select,base);
 assert(get32(base,group_count)==2 && get32(base,group)==416 && get32(base,group+4)==417);
 put32(base,s+23404,1);put32(base,s+21744,417);select=context(0);select.r4.u32=416;sub_822D8AC8(select,base);
 assert(get32(base,group_count)==1 && get32(base,group)==416);
 YOSHIMOTO_GUARD_MATRIX
 base[yextra+89]=177;base[extra+89]=123;
 // Territory assignment/status, clan and fief must survive alongside stats.
 base[yextra+81]=2;base[yextra+82]=3;base[yextra+83]=5;
 base[extra+81]=3;base[extra+82]=4;base[extra+83]=6;
 Record ys{},gs{};std::memcpy(ys.data(),base+yextra,156);std::memcpy(gs.data(),base+extra,156);
 c=context(save_buffer);sub_8217DB90(c,base);
 std::memset(base+yextra,0,156);std::memset(base+extra,0,156);
 c=context(save_buffer);sub_8217DA98(c,base);
 assert(std::memcmp(base+yextra,ys.data(),156)==0 && std::memcmp(base+extra,gs.data(),156)==0);
 auto yp=PackSidecar(serialized,ys,596);Record yr{};
 assert(UnpackSidecar(yp,serialized,yr,596) && yr==ys);
 assert(!UnpackSidecar(yp,serialized,yr,595));
 c=context(0);sub_8217D6E8(c,base);
 assert(std::memcmp(base+yextra,ydefaults.data(),156)==0 && std::memcmp(base+extra,defaults.data(),156)==0);
 assert(std::memcmp(native_before.data(),base+native_pool,native_before.size())==0);
 sw2e_yoshimoto_slot=false;assert(!ExtraRecord(417) && ExtraRecord(416));
 std::cout<<"PASS: Yoshimoto417 plus Gracia416, all guarded accessors, both deployment slots, commander/ruler, names, unlock, selection/exclusion, separate snapshot save/reload and reset; native pool unchanged.\n";

 // Disabled save/load wrappers perform no diagnostics or sidecar reads.
 sw2e_gracia_slot=false;unsigned q=queries;c=context(save_buffer);sub_8217DB90(c,base);sub_8217DA98(c,base);
 assert(queries==q && ExtraRecord()==0);
 std::cout<<"PASS: real native identity/HP/Attack/Defence/clan accessors support416; stock/custom/sentinel and unrelated invalid IDs preserved;all accessor guards checked; real first/second battle-slot conversion and prebattle body resource routing; clan ruler/commander416 retained; English name routing; Gracia available without a profile unlock and stock unlocks preserved; complete extra-record save/reload; exact native snapshot isolation; invalid/truncated sidecars rejected; fresh reset; disabled path does no memory queries.\n";
}
'''


def build():
    # Derive identity from actual native assets, independently of fixture IDs.
    import struct
    from xl_roster_inventory import Archive
    archive=Archive('empires');units=archive.get(66);politics=archive.get(352)
    assert len(units)==4+struct.unpack_from('>I',units)[0]*44
    for officer,unit,body,motion in ((26,35,26,104),(27,36,27,105)):
        assert struct.unpack_from('>H',politics,3500+officer*156)[0]==unit
        assert units[4+unit*44+6:4+unit*44+8]==bytes((body,motion))
    print('PASS: actual native identities: officers26/27 -> units35/36 -> bodies26/27 -> motions104/105.')
    audit=json.loads((AUDIT/'accessor-hook-audit.json').read_text())
    hooks=audit['guards']+audit['secondary_guards']
    deployment=json.loads((AUDIT/'deployment-hook-audit.json').read_text())
    declarations='\n'.join(f'void sw2e_gracia_guard_{h["address"]:08X}(PPCCRRegister&,PPCRegister&);' for h in hooks)
    production=(SOURCE/'AdditionalOfficerSlots.cpp').read_text()
    production=production[production.index('REXCVAR_DEFINE_BOOL'):]
    for name in ['GraciaPoolRoutes.inc','GraciaSlotHooks.inc']:
        production=production.replace(f'#include "recomp/{name}"',(SOURCE/name).read_text())
    selection=(SOURCE/'GraciaSelection.cpp').read_text()
    # Territory editor has its own production-adapter fixture.
    selection=selection.replace('#include "recomp/TerritorySetup.inc"','')
    selection=selection.replace('#include "recomp/ExtraCampaignImport.inc"','')
    selection=selection.replace('#include "recomp/CampaignBattleEligibility.inc"','')
    production+='\n'+selection[selection.index('REXCVAR_DEFINE_BOOL'):]
    native=[]
    wanted={'821FF770','821618D8','82162488','82163298','82163340','82162870','82162350','822D8AC8','8233A060','82331B38','82331B90','821678C0','82167BE0','82167928','82167C50'}
    for path in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
        for fn in re.finditer(r'DEFINE_REX_FUNC\(sub_([0-9A-F]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',path.read_text(),re.S):
            if fn[1] not in wanted:continue
            text=fn[0].rstrip()
            if fn[1]=='822D8AC8':text=text.replace('DEFINE_REX_FUNC(sub_822D8AC8)','DEFINE_REX_FUNC(__imp__sub_822D8AC8)')
            for hook in hooks:
                if hook['function']!=fn[1]:continue
                reg=hook['register'];limit=414 if hook in audit['secondary_guards'] else 415
                signed='uint32_t' if limit==414 else 'int32_t'
                field='u32' if limit==414 else 's32'
                instruction=f'ctx.{hook["condition"]}.compare<{signed}>(ctx.{reg}.{field}, {limit}, ctx.xer);'
                replacement=instruction+f'\n sw2e_gracia_guard_{hook["address"]:08X}(ctx.{hook["condition"]},ctx.{reg});'
                assert text.count(instruction)==1
                # Once codegen has run, the real body already contains this hook.
                if f'sw2e_gracia_guard_{hook["address"]:08X}(' not in text:
                    text=text.replace(instruction,replacement)
            native.append(text)
    assert len(native)==len(wanted)
    matrix=[]
    for hook in hooks:
        matrix.append('for(uint32_t id:{0u,400u,414u,415u,416u,417u,0xffffffffu}) {'
            'PPCRegister input{};input.u32=id;PPCCRRegister condition{};condition.compare<uint32_t>(id,415,XER{});'
            'auto before=condition;'
            f'sw2e_gracia_guard_{hook["address"]:08X}(condition,input);'
            'assert(input.u32==id);if(id==416){assert(condition.lt&&!condition.eq&&!condition.gt);}'
            'else assert(std::memcmp(&condition,&before,sizeof(condition))==0);}')
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'gracia-slot-regression.cpp').write_text(PREFIX+'\n'+declarations+'\n'+production+'\n'+'\n'.join(native)+'\n'+TAIL.replace('YOSHIMOTO_GUARD_MATRIX','\n'.join(row.replace('if(id==416)', 'if(id==416||id==417)') for row in matrix)).replace('GUARD_MATRIX','\n'.join(matrix)))
    print(OUT/'gracia-slot-regression.cpp')


if __name__=='__main__':build()
