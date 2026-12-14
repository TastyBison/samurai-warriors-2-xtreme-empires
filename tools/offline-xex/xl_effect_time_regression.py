"""Validate shared XL effect flags against real native owner/time-policy code."""
from pathlib import Path
import re,struct,json
from xl_roster_inventory import ROOT,Archive
OUT=ROOT/'empires-rex10/captures/2026-12-14/xl-effect-time';OUT.mkdir(parents=True,exist_ok=True)
def native(name,directory='empires-rex10/generated/default'):
 for p in (ROOT/directory).glob('*recomp.*.cpp'):
  match=re.search(r'DEFINE_REX_FUNC\(sub_'+name+r'\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
  if match:return match[0]
 raise AssertionError(name)
source=(ROOT/'empires-rex10/src/recomp/XlEffects.cpp').read_text(encoding='utf-8')
logic=source[source.index('bool ImportedMusouActor'):source.index('thread_local bool musou_startup')]
owner_orb=source[source.index('// Native821B066C'):source.index('extern "C" REX_FUNC(sub_82119728)')].rstrip()
assert owner_orb.endswith('}')
# The last brace closes the source's anonymous namespace, opened in fixture below.
wrapper=source[source.index('extern "C" REX_FUNC(sub_821B0630)'):]
blob=(ROOT/'empires-xl/runtime/mods/xl-roster/effect-recipes.bin').read_bytes();count=struct.unpack_from('>I',blob,4)[0];assert count==40
rows=[struct.unpack_from('>HH6I8B',blob,8+i*36) for i in range(count)]
prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text().split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')].replace('uint16_t u16;','uint16_t u16;int16_t s16;uint8_t u8;float f32;double f64;')
prefix=prefix.replace('base[uint32_t(a)]=uint8_t(v)','base[mapped(uint32_t(a))]=uint8_t(v)')
prefix=prefix.replace('PPCCRRegister cr6;','PPCCRRegister cr0,cr6;struct {void disableFlushMode(){}}fpscr;PPCRegister f0,f13;')
prefix=prefix.replace('template<class T>void compare(T a,T b,const XER&)','template<class T>void compare(T a,T b,const XER& = XER{})')
prefix+='''
#include <algorithm>
#include "recomp/XlMusou.h"
bool enabled=true,gracia=true,yoshimoto=true,gate_allowed=true;
namespace sw2e::xl {bool Extended(){return enabled;}}
namespace sw2e::officers {bool GraciaEnabled(){return gracia;}bool YoshimotoEnabled(){return yoshimoto;}}
struct Emitted {unsigned id,flags,position,transform;};std::vector<Emitted> emitted;
unsigned gates{},node=0x30000;
void sub_82157148(PPCContext&,uint8_t*);
void sub_821B6DC8(PPCContext&c,uint8_t*){++gates;c.r3.u64=gate_allowed;c.r7.u64=0xdead;c.r8.u64=0xbeef;}
void sub_821B83E8(PPCContext&c,uint8_t*){emitted.push_back({c.r3.u32,c.r6.u32,c.r4.u32,c.r5.u32});c.r3.u64=node;node+=512;}
void sub_821B6BE0(PPCContext&c,uint8_t*b){sub_821B83E8(c,b);}
void __imp__sub_821B0630(PPCContext&,uint8_t*){++native_calls;}
namespace {
constexpr unsigned kBatch=0x82693a10;unsigned orb_batch_node{};
struct Recipe {unsigned source,id;unsigned efb[3],flags[3];unsigned transform,gate,group,family;};
std::vector<Recipe> rows=ROWS;
const std::vector<Recipe>&Recipes(){return rows;}
const Recipe*Find(unsigned id){if(!enabled)return nullptr;for(auto&r:rows)if(r.id==id)return &r;return nullptr;}
'''.replace('ROWS','{'+','.join('{'+','.join([str(r[0]),str(r[1]),'{'+','.join(map(str,r[2:5]))+'}','{'+','.join(map(str,r[5:8]))+'}',*map(str,r[8:12])])+'}' for r in rows)+'}')
fixture=prefix+logic+owner_orb+wrapper+native('82157148')+native('821B2910')+native('88183370','sw2xl-recomp-main/generated/sw2xl_us')
# Initialize native policy globals/constants from actual PPC lis/lfs instructions.
addresses={}
for name,directory in [('821B2910','empires-rex10/generated/default'),('88183370','sw2xl-recomp-main/generated/sw2xl_us')]:
 arc=Archive('empires' if name.startswith('82') else 'xl');regs={}
 for comment in re.findall(r'// ([^\n]+)',native(name,directory)):
  m=re.fullmatch(r'lis r(\d+),(-?\d+)',comment)
  if m:regs[int(m[1])]=(int(m[2])<<16)&0xffffffff
  m=re.fullmatch(r'lfs f\d+,(-?\d+)\(r(\d+)\)',comment)
  if m and int(m[2]) in regs:
   address=(regs[int(m[2])]+int(m[1]))&0xffffffff
   if arc.rbase<=address<arc.rbase+len(arc.rdata):addresses[address]=struct.unpack_from('>I',arc.rdata,address-arc.rbase)[0]
fixture+='void Constants(uint8_t*base){'+''.join('put32(base,'+hex(a)+','+str(v)+'u);' for a,v in addresses.items())+'}\n'
# Addresses of the native frame policy globals, calculated from their PPC lis/addi.
fixture+='''
constexpr unsigned native_fx=uint32_t((-32168ll<<16)-29376),xl_fx=uint32_t((-30639ll<<16)-16736);
constexpr unsigned native_pause=uint32_t((-32132ll<<16)-31136),xl_pause=uint32_t((-30615ll<<16)-28248);
constexpr unsigned native_control=uint32_t((-32143ll<<16)+10688),xl_control=uint32_t((-30625ll<<16)+21744);
constexpr unsigned owner_flags_table=uint32_t((-32166ll<<16)-12208+65536+376);
'''
fixture+=r'''
float Policy(uint8_t*base,bool xl,unsigned flags,unsigned state=0){
 constexpr unsigned effect=0x80000;put32(base,effect+52,flags);put32(base,effect+56,state);
 const auto fx=xl?xl_fx:native_fx;put32(base,fx+3496,1);put32(base,fx+3500,std::bit_cast<unsigned>(0.125f));
 PPCContext c{};c.r3.u64=effect;if(xl)sub_88183370(c,base);else sub_821B2910(c,base);
 assert(c.r3.u32==1);return get32(base,fx+3496)?std::bit_cast<float>(get32(base,fx+3500)):1.f;
}
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*base=arena.data();unsigned cases=0;
Constants(base);put32(base,native_pause,0);put32(base,xl_pause,0);put32(base,native_control,2);put32(base,xl_control,2);put32(base,native_control+12,1);put32(base,xl_control+12,1);
constexpr unsigned actor=0x1000,motion=0x2000,position=0x21000,transform=0x22000,output=0x23000;
put32(base,actor+980,motion);put16(base,actor+1092,0);base[actor+1102]=2;
for(unsigned m:{104u,105u,112u,113u,114u,115u})for(unsigned id=131;id<171;++id)for(unsigned foreground:{0u,512u})for(bool gate:{false,true}){
 base[motion+28]=uint8_t(m);put32(base,owner_flags_table,foreground);gate_allowed=gate;gates=0;emitted.clear();orb_batch_node=0;put32(base,kBatch+68,0);base[mapped(kBatch+72+29)]=0;
 PPCContext c{};c.r3.u64=id;c.r4.u64=output;c.r5.u64=output+4;c.r6.u64=output+8;c.r7.u64=position;c.r8.u64=transform;c.r9.u64=actor;
 const auto r=rows[id-131];const auto selected=(r.source==69||r.source==72)?r.source+2:r.source;
 const auto expected=*std::find_if(rows.begin(),rows.end(),[&](auto&x){return x.source==selected;});
 sub_821B0630(c,base);assert(gates==(foreground?0u:1u));
 if(!foreground&&!gate){assert(emitted.empty());++cases;continue;}
 unsigned i=0;
 for(unsigned component=0;component<3;++component){
  if(expected.efb[component]==395)continue;
  const auto actual=emitted.at(i++);unsigned flags=expected.flags[component]|foreground;
  if(expected.family==17&&component==0)flags|=0x20000000;
  assert(actual.id==expected.efb[component]&&actual.flags==flags);assert(actual.position==position);
  assert(actual.transform==(component==2&&!expected.transform?0u:transform));
 }
 assert(i==emitted.size());assert(c.r7.u32==position&&c.r8.u32==transform&&c.r9.u32==actor);
 if(expected.family==17){assert(get32(base,kBatch+72)==position&&get32(base,kBatch+76)==transform);}
 ++cases;
}
// Reproduce Gracia's white level3 explosion: original flags keep the previous
// node's0.125 Musou factor; correct owner flag forces native full-speed timing.
assert(Policy(base,false,0x40000001)==0.125f);
assert(Policy(base,false,0x40000201)==1.f);
assert(Policy(base,true,0x40000201)==1.f);
put32(base,0x825193f0,std::bit_cast<unsigned>(0.125f));
assert(Policy(base,false,0x40000001,1)==0.125f);
assert(Policy(base,false,0x40000201,1)==1.f);
// The exact native proxy rule: body60 borrows its parent's status.
put32(base,actor+988,60);put32(base,actor+1372,0x4000);put16(base,0x4000+1092,1);put32(base,owner_flags_table,0);put32(base,owner_flags_table+192,512);
PPCContext c{};c.r3.u64=0x123;assert(EffectOwnerFlags(c,base,actor)==512&&c.r3.u32==0x123);
put32(base,owner_flags_table,512);put32(base,owner_flags_table+192,0);assert(EffectOwnerFlags(c,base,actor)==0);
assert(EffectOwnerFlags(c,base,0)==0);
enabled=false;c.r3.u64=155;native_calls=0;sub_821B0630(c,base);assert(native_calls==1);
std::cout<<"PASS: "<<cases<<" shared production effect cases across all6 XL motions/40 recipes; native owner lookup/proxy, spatial gates, all component flags and orb root; actual XL/Empires time policies reproduce0.125->1 correction.\n";
}
'''
(OUT/'xl-effect-time-regression.cpp').write_text(fixture)
print(OUT/'xl-effect-time-regression.cpp')
