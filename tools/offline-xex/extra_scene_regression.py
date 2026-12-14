"""Exercise production extra-body scene lifecycle without launching the game."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-rex10/captures/2026-12-11/extra-scene'
OUT.mkdir(parents=True,exist_ok=True)
s=(ROOT/'empires-rex10/src/recomp/XlExtended.cpp').read_text()
source=s[s.index('namespace {\nvoid PrepareExtraSceneBodies'):s.index('extern "C" REX_FUNC(sub_821B3D40)')]
prefix=r'''
#include <array>
#include <cstdint>
#include <cstring>
#include <cassert>
#include <iostream>
union Reg{uint64_t u64{};uint32_t u32;};
struct PPCContext{Reg r3,r4,r5,r6;uint64_t lr{},nonvolatile{};};
#define REX_FUNC(n) void n(PPCContext&ctx,uint8_t*base)
#define REXLOG_ERROR(...) ((void)0)
std::array<uint8_t,0x10000> arena{};
uint32_t read32(uint32_t p){return uint32_t(arena[p])<<24|uint32_t(arena[p+1])<<16|uint32_t(arena[p+2])<<8|arena[p+3];}
void write32(uint32_t p,uint32_t v){for(int i=0;i<4;++i)arena[p+i]=uint8_t(v>>(24-i*8));}
#define REX_LOAD_U32(p) read32(p)
namespace sw2e::officers{bool enabled=true,yoshi=true;bool GraciaEnabled(){return enabled;}}
namespace sw2e::xl{
enum class Pool{body};struct Storage{std::array<uint32_t,8>pools{0x1000};};
bool enabled=true;bool Extended(){return enabled;}
unsigned BodyCount(){return !sw2e::officers::enabled?68:sw2e::officers::yoshi?70:69;}
const Storage&Assets(){static const Storage s;return s;}
}
unsigned fail_mask{},loads{},parses{},bad_parses{};
void __imp__sub_8215C7C8(PPCContext&c,uint8_t*){c.r3.u64=0x1111;c.lr=0x2222;}
void __imp__sub_8215CB10(PPCContext&c,uint8_t*){c.r3.u64=0x3333;c.lr=0x4444;}
void sub_8222F268(PPCContext&c,uint8_t*){
 assert(c.r3.u32>=66&&c.r3.u32<sw2e::xl::BodyCount()&&c.r4.u32==0&&c.r5.u32==1&&c.r6.u32==0);
 unsigned id=c.r3.u32,p=0x1000+id*160;++loads;
 if(!(fail_mask&(1u<<(id-66)))&&!read32(p+24)){write32(p,0x1110);write32(p+4,0x2220);}
 c.r3.u64=0xdead;c.r4.u64=0xbeef;c.lr=0xbad;
}
void sub_8222F3B8(PPCContext&c,uint8_t*){
 assert(c.r3.u32>=66&&c.r3.u32<sw2e::xl::BodyCount()&&c.r4.u32==1);
 unsigned p=0x1000+c.r3.u32*160;
 if(!read32(p+24)){
  if(!read32(p)||!read32(p+4))++bad_parses;
  assert(!bad_parses);++parses;write32(p+24,1);write32(p,0);write32(p+4,0);
 }
 c.r3.u64=0xdead;c.r4.u64=0xbeef;c.lr=0xbad;
}
'''
tail=r'''
int main(){unsigned cases=0;
 for(unsigned yoshi:{0u,1u})for(unsigned seed=0;seed<32;++seed)for(unsigned mode=0;mode<8;++mode){
  arena.fill(0);loads=parses=bad_parses=0;fail_mask=mode==2?15:mode==7?1:0;
  sw2e::officers::enabled=mode!=6;sw2e::officers::yoshi=yoshi;sw2e::xl::enabled=mode!=5;
  PPCContext c{};c.r3.u64=seed;c.r4.u64=seed+7;c.r5.u64=seed+19;c.r6.u64=seed+31;c.nonvolatile=0x12340000+seed;
  if(mode==1||mode==4){PPCContext expected=c;__imp__sub_8215C7C8(expected,arena.data());sub_8215C7C8(c,arena.data());assert(!std::memcmp(&c,&expected,sizeof c));}
  if(mode==4)arena.fill(0);
  if(mode==3)for(unsigned id=66;id<sw2e::xl::BodyCount();++id)write32(0x1000+id*160+24,1);
  PPCContext expected=c;__imp__sub_8215CB10(expected,arena.data());sub_8215CB10(c,arena.data());
  assert(!std::memcmp(&c,&expected,sizeof c)&&!bad_parses);
  const unsigned expected_parses=(mode==2||mode==3||mode==5)?0:mode==6?2:mode==7?2+yoshi:3+yoshi;
  assert(parses==expected_parses);
  sub_8215CB10(c,arena.data());assert(!bad_parses&&parses==expected_parses);
  ++cases;
 }
 std::cout<<"PASS: "<<cases<<" production scene lifecycle/context cases; preload, ready-only, repeats, reset, absent streams, independently failing bodies and disabled paths\n";
}
'''
(OUT/'extra-scene-regression.cpp').write_text(prefix+source+tail)
print(OUT/'extra-scene-regression.cpp')
