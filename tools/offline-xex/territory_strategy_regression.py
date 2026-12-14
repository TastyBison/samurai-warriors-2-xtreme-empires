"""Exercise the actual setup/strategy adapters without starting the game."""
from pathlib import Path
import json,shutil,re
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'empires-rex10/src/recomp'
OUT=ROOT/'empires-rex10/captures/2026-12-10/territory-strategy'
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'mods/xl-roster').mkdir(parents=True,exist_ok=True)
shutil.copy2(ROOT/'empires-rex10/captures/2026-12-14/xl-coverage/strategy-dialogue-v2.bin',OUT/'mods/xl-roster/strategy-dialogue-v2.bin')
prefix=r"""
#include <array>
#include <cstdint>
#include <cstring>
#include <cassert>
#include <iostream>
#include <vector>
#include <fstream>
#include <string>
#define REXLOG_WARN(...) ((void)0)
union PPCRegister {uint64_t u64{};uint32_t u32;int64_t s64;};
struct PPCCRRegister {bool lt{},eq{},gt{};};
struct PPCContext {PPCRegister r3,r4,r5,r6,r7,r8;uint64_t lr{};};
#define REX_FUNC(n) void n(PPCContext& ctx,uint8_t* base)
#define REX_CALL_INDIRECT_FUNC(p) predicate_call(ctx,base,p)
std::vector<uint8_t> memory(0x40000);
uint32_t map(uint32_t a){if(a>=0x82740000&&a<0x82760000)return 0x10000+(a-0x82740000);if(a>=0x825BF330&&a<0x825BF330+1660)return 0x30000+a-0x825BF330;return a;}
uint32_t rd(uint8_t*b,uint32_t a){a=map(a);assert(a+4<=memory.size());return uint32_t(b[a])<<24|uint32_t(b[a+1])<<16|uint32_t(b[a+2])<<8|b[a+3];}
void wr(uint8_t*b,uint32_t a,uint32_t v){a=map(a);assert(a+4<=memory.size());for(int i=3;i>=0;--i){b[a+i]=v;v>>=8;}}
#define REX_LOAD_U32(a) rd(base,uint32_t(a))
#define REX_STORE_U32(a,v) wr(base,uint32_t(a),v)
#define REX_LOAD_U8(a) base[map(uint32_t(a))]
#define REX_STORE_U8(a,v) (base[map(uint32_t(a))]=uint8_t(v))
#define REX_LOAD_U16(a) (uint16_t(base[map(uint32_t(a))])<<8|base[map(uint32_t(a)+1)])
struct Mem {uint32_t cursor=0x4000;uint8_t* virtual_membase(){return memory.data();}uint32_t SystemHeapAlloc(uint32_t n){uint32_t p=cursor;cursor+=(n+7)&~7u;assert(cursor<0x10000);return p;}} mem;
#define REX_KERNEL_MEMORY() (&mem)
bool enabled=true,yoshi=true;
namespace sw2e::xl {bool Extended(){return enabled;}}
namespace sw2e::officers {
bool GraciaEnabled(){return enabled;}bool YoshimotoEnabled(){return enabled&&yoshi;}
uint32_t ExtraRecord(uint32_t id){return id==416&&enabled?0x1000:id==417&&YoshimotoEnabled()?0x1200:0;}
uint32_t ExtraName(uint32_t id){return ExtraRecord(id)?(id==416?0x1700:0x1800):0;}
}
namespace {void TerritoryFlags(PPCRegister&);}
void __imp__sub_82224B98(PPCContext&,uint8_t*b){
 PPCRegister ptr{};ptr.u64=0x82750CA8+151;TerritoryFlags(ptr);
 std::memset(b+map(ptr.u32),0,415);
 for(unsigned i=0;i<415;++i)b[map(ptr.u32+i)]=1;
 wr(b,0x82750CA8+7220,415);
}
uint32_t selected_count{},selected_pointer{};
void __imp__sub_823022C0(PPCContext&c,uint8_t*){selected_count=c.r5.u32;selected_pointer=c.r4.u32;}
void __imp__sub_821668E8(PPCContext&c,uint8_t*b){wr(b,0x825BF330,7);c.r3.u64=1;}
void __imp__sub_821617C8(PPCContext&c,uint8_t*){c.r3.u64=0x825BF330;}
void predicate_call(PPCContext&c,uint8_t*,uint32_t){c.r3.u64=c.r3.u32==417;}
void sub_82165378(PPCContext&,uint8_t*){}
void __imp__sub_821E6C68(PPCContext&c,uint8_t*b){wr(b,c.r4.u32,1234);}
void __imp__sub_821E8FD0(PPCContext&c,uint8_t*){c.r3.u64=0xd00d;}
void __imp__sub_821E9048(PPCContext&,uint8_t*){}
void __imp__sub_821E7190(PPCContext&,uint8_t*);
void __imp__sub_821E72E8(PPCContext&,uint8_t*);
void __imp__sub_821E7930(PPCContext&,uint8_t*);
void __imp__sub_821E7D30(PPCContext&,uint8_t*);
#define ASSIGN_STUB(n) void __imp__##n(PPCContext&,uint8_t*){}
ASSIGN_STUB(sub_821E7098) ASSIGN_STUB(sub_821E6D80)
ASSIGN_STUB(sub_821E6D18) ASSIGN_STUB(sub_821E7068)
ASSIGN_STUB(sub_821E6FB8) ASSIGN_STUB(sub_821E7428)
ASSIGN_STUB(sub_821E70F8) ASSIGN_STUB(sub_821E6E10)
ASSIGN_STUB(sub_821E7628) ASSIGN_STUB(sub_821E75B8)
"""
source=(SRC/'TerritorySetup.inc').read_text().replace('#include "recomp/TerritorySetupHooks.inc"',(SRC/'TerritorySetupHooks.inc').read_text())+'\n'+(SRC/'StrategyDialogue.inc').read_text()
tail=r"""
uint32_t seen_group{};
void native_line(PPCContext&c,uint8_t*b){PPCRegister group{};group.u64=0xdead;sw2e_strategy_dialogue_group(group);seen_group=group.u32;c.r4.u64=0x3000;sub_821E6C68(c,b);}
#define LINE_STUB(n) void __imp__##n(PPCContext&c,uint8_t*b){native_line(c,b);}
LINE_STUB(sub_821E7190) LINE_STUB(sub_821E72E8) LINE_STUB(sub_821E7930) LINE_STUB(sub_821E7D30)
int main(int argc,char**argv){if(argc>1){assert(StrategyTexts().count==unsigned(std::stoul(argv[1])));return 0;}auto*base=memory.data();PPCContext c{};
 base[0x1000+80]=base[0x1200+80]=2;
 sub_82224B98(c,base);assert(rd(base,kTerritoryState+7220)==417);
 auto flags=TerritoryStorage();assert(base[flags+416]&&base[flags+417]);
 // The original flags and all 415 native list entries remain intact.
 assert(base[map(kTerritoryState+151)]==0);
 for(unsigned i=0;i<415;++i)wr(base,kTerritoryState+5548+4*i,i);
 base[map(kTerritoryState+148)]=1;
 c.lr=0x822264F0;c.r4.u64=kTerritoryState+5548;c.r5.u64=417;sub_823022C0(c,base);
 assert(selected_count==417&&selected_pointer==flags+420);
 for(unsigned i=0;i<415;++i)assert(rd(base,selected_pointer+4*i)==i);
 assert(rd(base,selected_pointer+415*4)==416&&rd(base,selected_pointer+416*4)==417);
 // Selected officers disappear from subsequent choices, without duplicates.
 base[flags+416]=0;c.r4.u64=kTerritoryState+5548;sub_823022C0(c,base);
 assert(selected_count==416&&rd(base,selected_pointer+415*4)==417);
 // Lieutenants retain their generic-officer restrictions.
 base[map(kTerritoryState+148)]=4;c.r4.u64=kTerritoryState+5548;c.r5.u64=372;sub_823022C0(c,base);
 assert(selected_pointer==kTerritoryState+5548&&selected_count==372);
 // Reopening a territory uses the original predicate for both added officers.
 c={};c.lr=0x82224ED4;c.r4.u64=99;sub_821668E8(c,base);assert(c.r3.u32==2);
 sub_821617C8(c,base);assert(rd(base,c.r3.u32)==7&&rd(base,c.r3.u32+4)==417);
 // New-campaign preparation uses the same filtered list before snapshotting.
 c={};c.lr=0x8222A890;c.r4.u64=99;sub_821668E8(c,base);assert(c.r3.u32==2);
 sub_821617C8(c,base);assert(rd(base,c.r3.u32+4)==417);
 c={};sub_821668E8(c,base);sub_821617C8(c,base);assert(c.r3.u32==0x825BF330);
 // Unavailable/disabled slots and sentinel415 are never admitted by guards.
 GUARD_MATRIX
 // Strategy: same numeric ID, different speaker domain. Both sides, all four
 // voice/subtitle paths, event reset, and unrelated native speakers.
 const uint32_t op=0x2800;
 for(unsigned side=0;side<2;++side){
  base[op+4]=0;base[op+5]=side;
  for(unsigned unit:{35u,169u,221u,595u,596u,603u}){
   wr(base,kStrategyDialogue+20+4*side,unit);
   c={};c.r3.u64=op;sub_821E7098(c,base);
   PPCRegister visible_side{};visible_side.u64=side;sw2e_strategy_render_side(visible_side);
   const uint32_t extra=unit==595?416:unit==596?417:415;
   assert(sw2e_strategy_extra_officer(unit,side)==extra);
   c.r3.u64=unit;sub_821E8FD0(c,base);
   assert(c.r3.u32==(extra==416?0x1700:extra==417?0x1800:0xd00d));
   for(auto fn:{sub_821E7190,sub_821E72E8,sub_821E7930,sub_821E7D30}){
    c.r3.u64=op;fn(c,base);assert(rd(base,0x3000)==((unit==595||unit==596||unit==221||unit==169)?0xffffffffu:1234));
   }
   c.r3.u64=op;sub_821E7428(c,base);c.r3.u64=op;sub_821E7930(c,base);assert(rd(base,0x3000)==1234);
   assert(sw2e_strategy_extra_officer(unit,side)==415);
   c.r3.u64=unit;sub_821E8FD0(c,base);assert(c.r3.u32==0xd00d);
   c.r3.u64=op;sub_821E7098(c,base);sub_821E7628(c,base);c.r3.u64=op;sub_821E7930(c,base);assert(rd(base,0x3000)==1234);
  }
 }
 // Every authored event/variant passes all four production scopes on both
 // sides. Fixed speakers with the SAME numeric IDs must never get our text.
 unsigned authored_cases=0;
 for(unsigned side=0;side<2;++side)for(unsigned unit:{595u,596u,221u,169u}) {
  base[op+5]=side;wr(base,kStrategyDialogue+20+side*4,unit);
  for(const auto& entry:StrategyTexts().events)if(entry.slots) {
   wr(base,kStrategyDialogue,entry.event);
   c.r3.u64=op;sub_821E7098(c,base);
   for(unsigned slot=0;slot<entry.slots;++slot) {
    const uint32_t group=entry.groups[unit==595?0:unit==596?1:unit==221?2:3];
    const uint32_t at=group+rd(base,group+slot*4);
    const size_t length=std::strlen(reinterpret_cast<char*>(base+at));
    assert(length>0&&length<=250);
    assert(rd(base,(at+uint32_t(length)+4)&~3u)==0xffffffff);
    for(auto fn:{sub_821E7190,sub_821E72E8,sub_821E7930,sub_821E7D30}) {
     c.r3.u64=op;fn(c,base);assert(seen_group==group&&rd(base,0x3000)==0xffffffff);++authored_cases;
     PPCRegister outside{};outside.u64=0xdead;sw2e_strategy_dialogue_group(outside);assert(outside.u32==0xdead);
    }
   }
   c.r3.u64=op;sub_821E7428(c,base);c.r3.u64=op;sub_821E7930(c,base);assert(seen_group==0xdead&&rd(base,0x3000)==1234);
  }
 }
 assert(authored_cases==1568);
 enabled=false;c.r3.u64=op;sub_821E7098(c,base);wr(base,kStrategyDialogue+24,596);c.r3.u64=op;sub_821E7930(c,base);assert(rd(base,0x3000)==1234&&seen_group==0xdead);
 std::cout<<"PASS: 417-choice capacity, native list isolation, selected exclusion, lieutenant restrictions, reopening predicates, setup scalar guards; 196 authored lines in 1568 character/side/route cases, fixed speaker collisions, reset and disabled paths.\n";
}
"""
matrix=[]
for h in json.loads((ROOT/'tools/offline-xex/gracia/territory-hook-audit.json').read_text()):
 if not h['instruction'].startswith('cmp'):continue
 matrix.append('for(unsigned id:{0u,414u,415u,416u,417u,418u,0xffffffffu}){PPCRegister idreg{};idreg.u64=id;PPCCRRegister cond{false,false,true};'+f'sw2e_territory_id_{h["address"]:08X}(cond,idreg);'+'assert(cond.lt==(id==416||id==417));assert(idreg.u32==id);}')
(OUT/'territory-strategy-regression.cpp').write_text(prefix+source+tail.replace('GUARD_MATRIX','\n'.join(matrix)))
# Verify that all primary and conditional table reads hook before slot lookup.
hook_sites={0x821E71E4,0x821E7340,0x821E73F4,0x821E7984,0x821E7D8C,0x821E7E10}
found=set()
for path in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
 for fn in re.finditer(r'DEFINE_REX_FUNC\(sub_([0-9A-F]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',path.read_text(),re.S):
  if fn[1] not in {'821E7190','821E72E8','821E7930','821E7D30'}:continue
  pc=int(fn[1],16)
  for line in fn[2].splitlines():
   if line.startswith('loc_'):pc=int(line[4:].rstrip(':'),16)
   if 'sw2e_strategy_dialogue_group(ctx.r11)' in line:
    assert pc-4 in hook_sites;found.add(pc-4)
   if line.strip().startswith('// '):pc+=4
assert found==hook_sites,found
print(OUT/'territory-strategy-regression.cpp')
