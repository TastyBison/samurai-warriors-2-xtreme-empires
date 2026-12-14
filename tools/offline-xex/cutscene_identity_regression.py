"""Test the real event renderer's unit/compact-character round trip."""
import re,struct
from xl_roster_inventory import Archive,ROOT
out=ROOT/'empires-rex10/captures/2026-12-13/cutscene-identity';out.mkdir(parents=True,exist_ok=True)
prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text(encoding='utf-8').split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')]
prefix=prefix.replace('uint16_t u16;','uint16_t u16;uint8_t u8;')
prefix+=r'''
bool extended=true,gracia=true,yoshimoto=true;
namespace sw2e::xl {bool Extended(){return extended;}}
namespace sw2e::officers {uint32_t ExtraRecord(uint32_t id){return (id==416&&gracia)||(id==417&&yoshimoto)?0x30000:0;}}
void sub_821A7150(PPCContext&c,uint8_t*){c.r3.u64=0x20000;}
unsigned resolved_unit=595;
void sub_821E5200(PPCContext&c,uint8_t*){assert(c.r3.u32<6);c.r3.u64=resolved_unit;}
extern "C" void sub_821EA608(PPCContext&,uint8_t*);
extern "C" void sub_821EA6E8(PPCContext&,uint8_t*);
'''
def native(fn):
 for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
  m=re.search(r'DEFINE_REX_FUNC\(sub_'+fn+r'\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
  if m:return m[0].replace('DEFINE_REX_FUNC(sub_'+fn+')','DEFINE_REX_FUNC(__imp__sub_'+fn+')' if fn.startswith('821EA') else 'DEFINE_REX_FUNC(sub_'+fn+')')
 raise AssertionError(fn)
source=(ROOT/'empires-rex10/src/recomp/XlExtended.cpp').read_text(encoding='utf-8')
wrappers=source[source.index('extern "C" REX_FUNC(sub_821EA6E8)'):].split('#include "recomp/XlScenePresentation.inc"')[0]
e=Archive('empires');table=e.data[0x11ac8:0x11ac8+66]
tail=r'''
unsigned call(void(*fn)(PPCContext&,uint8_t*),unsigned value){PPCContext c{};c.r1.u64=0x10000;c.r3.u64=value;fn(c,arena.data());assert(c.r1.u32==0x10000);return c.r3.u32;}
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*b=arena.data();put32(b,0x827a6b80,0x40000);
for(unsigned unit=0;unit<597;++unit)b[0x40000+unit*44+6]=unit%60;
b[0x40000+221*44+6]=66;b[0x40000+169*44+6]=67;
b[0x40000+595*44+6]=68;b[0x40000+596*44+6]=69;
TABLE
unsigned cases=0;
for(unsigned flags=0;flags<8;++flags){extended=flags&1;gracia=flags&2;yoshimoto=flags&4;
 for(unsigned unit=0;unit<595;++unit){assert(call(sub_821EA6E8,unit)==(extended&&unit==221?70:extended&&unit==169?71:call(__imp__sub_821EA6E8,unit)));++cases;}
 for(unsigned compact=0;compact<68;++compact){assert(call(sub_821EA608,compact)==call(__imp__sub_821EA608,compact));++cases;}
 for(unsigned unit:{595u,596u,221u,169u}){
  bool active=extended&&(unit==595?gracia:unit==596?yoshimoto:true);unsigned index=unit==595?68:unit==596?69:unit==221?70:71;
  assert(call(sub_821EA6E8,unit)==(active?index:call(__imp__sub_821EA6E8,unit)));
  assert(call(sub_821EA608,index)==(active?unit:594));
  resolved_unit=unit;
  for(unsigned token:{900u,950u,951u,952u,953u,954u}){
   auto scene=call(sub_821F0380,token);assert(scene==(active?index:call(__imp__sub_821EA6E8,unit)));
   auto final_unit=call(sub_821EA608,scene);assert(final_unit==(active?unit:594));
   if(active)assert(b[0x40000+final_unit*44+6]==(unit==595?68:unit==596?69:unit==221?66:67));
   ++cases;
  }
 }
}
assert(call(__imp__sub_821EA6E8,595)==67&&call(__imp__sub_821EA608,67)==594);
std::cout<<"PASS: "<<cases<<" native event identity cases; both extras resolve to their own body, all stock/fixed identities preserved, old invisible-actor roundtrip reproduced.\n";
}
'''
tail=tail.replace('TABLE','\n'.join(f'b[mapped(0x82511ac8u+{i})]={v};' for i,v in enumerate(table)))
(out/'cutscene-identity-regression.cpp').write_text(prefix+native('821EA608')+native('821EA6E8')+native('821F0380')+wrappers+tail,encoding='utf-8')
print(out/'cutscene-identity-regression.cpp')
