"""Execute the actual native root retargeter and the scoped XL named-model hook."""
from pathlib import Path
import re,struct
from xl_roster_inventory import ROOT,Archive
from gracia_slot_regression import PREFIX

OUT=ROOT/'empires-rex10/captures/2026-12-17/counterpart-kit'
OUT.mkdir(parents=True,exist_ok=True)
prefix='#define NOMINMAX\n'+PREFIX[:PREFIX.index('namespace sw2e::hooks')]
prefix=prefix.replace('bool lt{},eq{},gt{};', 'bool lt{},eq{},gt{};void compare(double a,double b){lt=a<b;eq=a==b;gt=a>b;}')
prefix=prefix.replace('uint16_t u16;','uint16_t u16;float f32;double f64;')
prefix=prefix.replace('PPCCRRegister cr6;','struct FPR{double f64{};};FPR f0,f12,f13;struct FPSCR{void disableFlushMode(){}}fpscr;PPCCRRegister cr6;')
native=''
for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
    text=p.read_text();start=text.find('DEFINE_REX_FUNC(sub_82155808)')
    if start>=0:
        end=text.find('\nDEFINE_REX_FUNC',start+1)
        native=text[start:end].replace('DEFINE_REX_FUNC(sub_82155808)','DEFINE_REX_FUNC(__imp__sub_82155808)')
assert native
source=(ROOT/'empires-rex10/src/recomp/XlRoster.cpp').read_text()
hook=source[source.index('extern "C" REX_FUNC(sub_82155808)'):source.index('extern "C" REX_FUNC(sub_82154E20)')]
e=Archive('empires');x=Archive('xl')
factor=struct.unpack_from('>f',x.rdata,0x8800CB5C-x.rbase)[0]
assert factor==0.008512956090271473
assert struct.unpack_from('>f',x.rdata,0x880C5C34-x.rbase)[0]==-1.0
constants=[]
for addr in (0x82027198,0x82027194,0x82027190,0x820B7E64):
    constants.append(f'put32(base,{addr}u,{struct.unpack_from(">I",e.rdata,addr-e.rbase)[0]}u);')
tail=r'''
int main(){auto*base=arena.data();constexpr uint32_t actor=0x1000,state=0x2000,model=0x3000,params=0x4000,
 root=0x5000,alternate=0x6000,control=0x7000,animation=0x8000,body_table=0x20000;
 CONSTANTS
 put32(base,actor+980,state);put32(base,actor+992,model);put32(base,actor+984,params);
 put32(base,model+344,root);put32(base,model+348,alternate);put32(base,animation+48,control);
 put32(base,0x8278e8a8,body_table);
 for(unsigned i=0;i<64;++i)put32(base,body_table+i*160+128,std::bit_cast<uint32_t>(200.f));
 put32(base,params+128,std::bit_cast<uint32_t>(160.f));
 unsigned cases=0,reproduced=0;
 for(bool enabled:{false,true})for(unsigned body:{2u,26u,27u,61u})for(unsigned motion:{0u,104u,105u})
 for(bool alt:{false,true})for(unsigned flags:{0u,0x40000000u})for(unsigned clamp:{0u,0x20u,0x40000u})
 for(float y:{-200.f,-160.f,0.f,80.f,160.f}){
   sw2e_xl_roster=enabled;put32(base,actor+988,body);base[state+28]=uint8_t(motion);
   put32(base,model+372,alt?0x40000000u:0);put32(base,control+24,clamp);put32(base,control+28,flags);
   const unsigned current=alt?alternate:root;put32(base,current+4,std::bit_cast<uint32_t>(y));
   auto c=PPCContext{};c.r3.u64=actor;c.r4.u64=animation;__imp__sub_82155808(c,base);
   const auto old=get32(base,current+4);put32(base,current+4,std::bit_cast<uint32_t>(y));
   c={};c.r3.u64=actor;c.r4.u64=animation;sub_82155808(c,base);
   const bool named=enabled&&((body==26&&motion==104)||(body==27&&motion==105));
   if(named){float expected=y;if(flags)expected=(160.f*0.008512956090271473f)*expected;
     if(!clamp)expected=std::max(expected,-160.f);
     assert(get32(base,current+4)==std::bit_cast<uint32_t>(expected));
     reproduced+=old!=get32(base,current+4);
   }else assert(get32(base,current+4)==old);
   ++cases;
 }
 assert(reproduced>0);
 std::cout<<"PASS: "<<cases<<" actual native/XL root-height cases; old named-model rescaling reproduced "<<reproduced
 <<" times; donor policy, alternate roots, clamping, custom/stock and disabled behavior verified.\n";
}
'''
(OUT/'counterpart-height.cpp').write_text(prefix+'\n#include <algorithm>\nbool sw2e_xl_roster=true;\n'+native+'\n'+hook+tail.replace('CONSTANTS','\n'.join(constants)))
print(OUT/'counterpart-height.cpp')
