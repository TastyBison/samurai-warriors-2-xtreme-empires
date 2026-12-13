"""Exercise production Musou routing and startup wrappers without a game boot."""
import struct
from xl_roster_inventory import ROOT,Archive
out=ROOT/'empires-rex10/captures/2026-12-06/xl-musou';out.mkdir(parents=True,exist_ok=True)
src=(ROOT/'empires-rex10/src/recomp/XlEffects.cpp').read_text()
logic=src[src.index('bool ImportedMusouActor'):src.index('uint32_t CreateOrbInstance')]
wrappers=src[src.index('extern "C" REX_FUNC(sub_82119728)'):src.index('void sw2e::xl::TraceProjectileContext')]
blob=(ROOT/'empires-gracia-test/runtime/mods/xl-roster/effect-recipes.bin').read_bytes()
pairs=[struct.unpack_from('>HH',blob,8+i*36) for i in range(struct.unpack_from('>I',blob,4)[0])]
assert {69,70,71,72,73,74} <= {s for s,p in pairs}
x,e=Archive('xl'),Archive('empires')
assert x.data[0x1ac8:0x1ac8+30]==e.data[0x5234:0x5234+30]
prefix=r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include "recomp/XlMusou.h"
bool enabled=true,gracia=true;
namespace sw2e::xl {bool Extended(){return enabled;} unsigned EffectCount(){return 445;}}
namespace sw2e::officers {bool GraciaEnabled(){return gracia;} bool YoshimotoEnabled(){return false;}}
uint32_t rd32(uint8_t*base,uint32_t at){return uint32_t(base[at])<<24|uint32_t(base[at+1])<<16|uint32_t(base[at+2])<<8|base[at+3];}
void wr32(uint8_t*base,uint32_t at,uint32_t n){for(int i=0;i<4;++i)base[at+i]=n>>(24-8*i);}
#define REX_LOAD_U32(p) rd32(base,p)
#define REX_LOAD_U8(p) base[p]
struct Recipe {uint32_t source,id;};
std::vector<Recipe> rows=ROWS;
const std::vector<Recipe>& Recipes(){return rows;}
const Recipe* Find(uint32_t id){if(!enabled)return nullptr;for(auto&r:rows)if(r.id==id)return &r;return nullptr;}
union PPCRegister{uint64_t u64{};uint32_t u32;};
struct PPCContext{PPCRegister r3,r4;};
#define REX_FUNC(n) void n(PPCContext&ctx,uint8_t*base)
void __imp__sub_82119728(PPCContext&,uint8_t*);
std::vector<uint32_t> emitted;
void __imp__sub_821B82C8(PPCContext&c,uint8_t*){emitted.push_back(c.r3.u32);}
void __imp__sub_821B8508(PPCContext&c,uint8_t*){emitted.push_back(c.r4.u32);}
void __imp__sub_821BA228(PPCContext&c,uint8_t*){emitted.push_back(c.r3.u32);}
'''.replace('ROWS','{'+','.join('{'+str(s)+','+str(p)+'}' for s,p in pairs)+'}')
suffix=r'''
void __imp__sub_82119728(PPCContext&c,uint8_t*base){
 unsigned actor=c.r3.u32,level=base[actor+1102];
 if(level){c.r3.u64=level==2?360:359;sub_821B82C8(c,base);if(level==2)sub_821B82C8(c,base);}
 c.r4.u64=326+level*4;sub_821B8508(c,base);
 c.r3.u64=327+level*4;sub_821BA228(c,base);
 c.r3.u64=144;sub_821BA228(c,base);
}
int main(){
 std::array<uint8_t,0x4000> memory{};auto*base=memory.data();
 constexpr unsigned actor=0x1000,motion=0x2000;wr32(base,actor+980,motion);
 unsigned cases=0;
 for(unsigned m:{104u,105u,112u,113u,114u,0u,26u,27u,106u})for(bool on:{false,true})for(bool g:{false,true}){
  enabled=on;gracia=g;base[motion+28]=m;
  bool imported=on&&sw2e::xl::MusouMotion(m,g);
  for(unsigned level=0;level<3;++level){
   base[actor+1102]=level;
   for(unsigned source=69;source<=74;++source){
    auto pos=std::find_if(rows.begin(),rows.end(),[&](auto&r){return r.source==source;});
    for(unsigned requested:{source,pos->id}){
     auto*r=MusouRecipe(requested,actor,base);
     if(imported){assert(r);assert(r->source==sw2e::xl::MusouRecipeSource(source,level));}
     else assert(r==Find(requested));
     ++cases;
    }
   }
   assert(MusouRecipe(12,actor,base)==Find(12));
   emitted.clear();PPCContext c;c.r3.u64=actor;sub_82119728(c,base);
   std::vector<unsigned> expected;
   if(level){expected.push_back(imported?(level==2?444:443):(level==2?360:359));if(level==2)expected.push_back(imported?444:360);}
   expected.push_back(imported?437+level*2:326+level*4);
   expected.push_back(imported?438+level*2:327+level*4);expected.push_back(144);
   assert(emitted==expected);assert(!musou_startup);
  }
 }
 assert(sw2e::xl::MusouRecipeSource(69,255)==71);
 assert(sw2e::xl::MusouRecipeSource(72,255)==74);
 std::cout<<"PASS: "<<cases<<" production recipe cases; all five XL motions, three levels, private/native IDs, disabled/native preservation, exact startup wrappers and scope reset.\n";
}
'''
(out/'regression.cpp').write_text(prefix+logic+wrappers+suffix)
print('Generated production Musou routing fixture')
