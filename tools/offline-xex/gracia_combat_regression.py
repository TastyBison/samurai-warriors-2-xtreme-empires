"""Exercise production stance wrapper and voice hooks without launching a game."""
from pathlib import Path
import struct,sys
from xl_roster_inventory import Archive,ROOT
out=ROOT/'empires-rex10/captures/2026-12-05/gracia-combat';out.mkdir(parents=True,exist_ok=True)
source=(ROOT/'empires-rex10/src/recomp/XlRoster.cpp').read_text(encoding='utf-8')
wrapper=source[source.index('extern "C" REX_FUNC(sub_8211CEC8)'):source.index('extern "C" REX_FUNC(sub_82121008)')]
audio=(ROOT/'empires-rex10/src/recomp/XlAudio.cpp').read_text(encoding='utf-8')
voice=audio[audio.index('void sw2e_gracia_finisher_voice_gate'):]
x=Archive('xl');e=Archive('empires')
assert x.data[0x17b0+28*2:0x17b0+28*2+2]==bytes([41,46])
assert x.data[0x17f8:0x17f8+68]==e.data[0x4d58:0x4d58+68]
b=(ROOT/'tools/offline-xex/gracia/action-converted.candidate.pac').read_bytes()
start=struct.unpack_from('>I',b,16)[0];attack_start=start+16+290*32
flags={}
for i in range(140):
 a=b[attack_start+i*48:attack_start+(i+1)*48];state=struct.unpack_from('>H',a,2)[0]
 if state in (203,204):flags[state]=struct.unpack_from('>II',a,40)
assert flags=={203:(0x40140,0),204:(0x80140,0)}
prefix=r"""
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <iostream>
#include "recomp/XlOrbs.h"
union PPCRegister{uint64_t u64{};uint32_t u32;};
struct PPCContext{PPCRegister r3,r4;};
#define REX_FUNC(n) void n(PPCContext&ctx,uint8_t*base)
#define REXLOG_WARN(...) ((void)0)
#define REXLOG_ERROR(...) ((void)0)
#define REXCVAR_GET(n) true
std::array<uint8_t,0x20000> bytes{};
uint32_t map(uint32_t a){return a>=0x80000000?0x18000+(a&0xfff):a;}
uint16_t rd16(uint8_t*b,uint32_t a){a=map(a);return uint16_t(b[a])<<8|b[a+1];}
uint32_t rd32(uint8_t*b,uint32_t a){return uint32_t(rd16(b,a))<<16|rd16(b,a+2);}
void wr16(uint8_t*b,uint32_t a,uint16_t v){a=map(a);b[a]=v>>8;b[a+1]=v;}
void wr32(uint8_t*b,uint32_t a,uint32_t v){wr16(b,a,v>>16);wr16(b,a+2,v);}
#define REX_LOAD_U8(a) base[map(a)]
#define REX_LOAD_U16(a) rd16(base,a)
#define REX_LOAD_U32(a) rd32(base,a)
#define REX_STORE_U8(a,v) (base[map(a)]=v)
#define REX_STORE_U16(a,v) wr16(base,a,v)
bool enabled=true;
namespace sw2e::officers {bool GraciaEnabled(){return enabled;} bool YoshimotoEnabled(){return false;}}
bool RageEnabled(){return true;}
bool IsKatsuie(uint32_t,uint8_t*){return false;}
unsigned transitions{};
void __imp__sub_8211CEC8(PPCContext&,uint8_t*){++transitions;}
struct Memory{uint8_t*virtual_membase(){return bytes.data();}uint32_t SystemHeapAlloc(uint32_t n){assert(n==2);return 0x10000;}}fixture_memory;
#define REX_KERNEL_MEMORY() (&fixture_memory)
"""
tail=r"""
int main(){
 auto*base=bytes.data();constexpr uint32_t actor=0x1000,motion=0x2800,header=0x3000,controls=0x4000,attack=0x8000,stats=0x825ad190;
 wr32(base,actor+980,motion);wr32(base,actor+988,68);base[motion+28]=114;
 wr32(base,motion+4,header);wr32(base,motion+8,controls);wr32(base,header+8,290);wr16(base,actor+1092,0);
 wr16(base,stats+6,200);
 for(unsigned state:{203u,204u}){
  wr16(base,controls+state*32+2,14);wr32(base,controls+state*32+20,attack);
  wr32(base,attack+40,state==203?0x40140:0x80140);wr32(base,attack+44,0);
  for(unsigned gauge:{0u,39u,40u,41u,200u}){
   wr16(base,stats+8,gauge);transitions=0;PPCContext c{};c.r3.u32=actor;c.r4.u32=state;sub_8211CEC8(c,base);
   assert(transitions==(gauge>=40?1u:0u));assert(rd16(base,stats+8)==(gauge>=40?gauge-40:gauge));
  }
 }
 // Disabled Gracia, unrelated motion and unrelated state retain native handling.
 for(unsigned mode=0;mode<3;++mode){
  enabled=mode!=0;base[motion+28]=mode==1?112:114;wr16(base,stats+8,200);transitions=0;
  PPCContext c{};c.r3.u32=actor;c.r4.u32=mode==2?205:203;sub_8211CEC8(c,base);
  assert(transitions==1 && rd16(base,stats+8)==200);
 }
 enabled=true;base[motion+28]=114;
 PPCRegister m{};m.u32=114;sw2e_gracia_finisher_voice_gate(m);assert(m.u32==0);
 for(unsigned value:{0u,25u,28u,112u,113u}){m.u32=value;sw2e_gracia_finisher_voice_gate(m);assert(m.u32==value);}
 PPCRegister table{},owner{};table.u32=0x82504d18;owner.u32=actor;sw2e_gracia_finisher_voice_table(table,owner);
 assert(table.u32==0x10000 && base[table.u32]==41 && base[table.u32+1]==46);
 base[motion+28]=112;table.u32=0x82504d18;sw2e_gracia_finisher_voice_table(table,owner);assert(table.u32==0x82504d18);
 std::cout<<"PASS: production stance gates/costs at0/39/40/41/200, both specials, disabled/unrelated preservation; donor-exact finisher frames41/46 and voice event table.\n";
}
"""
(out/'gracia-combat-regression.cpp').write_text(prefix+wrapper+voice+tail,encoding='utf-8')
print(out/'gracia-combat-regression.cpp')

