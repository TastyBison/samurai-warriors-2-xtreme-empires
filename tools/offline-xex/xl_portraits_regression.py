"""Compile production portrait routes against real privately prepared XL atlases."""
from pathlib import Path
import re,shutil
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-rex10/captures/2026-12-14/xl-coverage/portraits'
(OUT/'mods/xl-roster').mkdir(parents=True,exist_ok=True)
for f in ['portraits.tl','portrait-plate-ids.bin']:
 shutil.copy2(ROOT/'empires-xl/runtime/mods/xl-roster'/f,OUT/'mods/xl-roster'/f)
shutil.copy2(OUT.parent/'strategy-portraits-xl.tl',OUT/'mods/xl-roster/strategy-portraits-xl.tl')
source=(ROOT/'empires-rex10/src/recomp/XlPortraits.cpp').read_text()
source=re.sub(r'^#include "[^\"]+"\n','',source,flags=re.M)
prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text(encoding='utf-8').split("PREFIX=r\'\'\'",1)[1].split("\'\'\'",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')]
prefix+=r'''
bool extended=true,actual=true;
namespace sw2e::xl{bool Extended(){return extended;}}
namespace sw2e::officers{bool GraciaEnabled(){return true;}bool YoshimotoEnabled(){return true;}uint32_t ExtraRecord(uint32_t id){return id==416||id==417?0x1000:0;}}
void sub_821618D8(PPCContext&c,uint8_t*){c.r3.u64=221;}
void __imp__sub_822A3248(PPCContext&,uint8_t*){}
void __imp__sub_822A2108(PPCContext&,uint8_t*){}
int sw2e_strategy_xl_character(uint32_t unit,unsigned side){return !actual||side>1?-1:unit==595?0:unit==596?1:unit==221?2:unit==169?3:-1;}

'''
tail=r'''

int main(){auto*b=arena.data();put32(b,0x825D20A4,0x1000);put16(b,0x1000+221*156,221);put16(b,0x1000+169*156,169);
assert(StrategyPortraits()&&Portraits());unsigned cases=0;
for(unsigned enabled:{0u,1u})for(unsigned is_actual:{0u,1u})for(unsigned side:{0u,1u,2u})for(unsigned unit:{0u,169u,221u,595u,596u,603u}){
 extended=enabled;actual=is_actual;PPCRegister atlas{},first{},second{},u{},bank{};atlas.u64=0xdead;first.u64=77;second.u64=78;u.u64=unit;bank.u64=side;
 sw2e_xl_strategy_portrait(atlas,first,second,u,bank);int character=sw2e_strategy_xl_character(unit,side);
 bool changed=enabled&&character>=0;assert(atlas.u32==(changed?StrategyPortraits():0xdead));
 assert(first.u32==(changed?unsigned(character):77)&&second.u32==(changed?unsigned(character):78));++cases;
}
for(unsigned enabled:{0u,1u})for(unsigned officer:{0u,104u,105u,169u,221u,415u,416u,417u,418u}){
 extended=enabled;PPCRegister a{},t{},o{};a.u64=0xdead;t.u64=77;o.u64=officer;sw2e_xl_menu_portrait(a,t,o);
 int character=officer==221?0:officer==169?1:officer==416?2:officer==417?3:-1;bool changed=enabled&&character>=0;
 assert(a.u32==(changed?Portraits():0xdead)&&t.u32==(changed?unsigned(character)*4:77));++cases;
}
std::cout<<"PASS: "<<cases<<" production portrait routes, real four-character XL atlas, stock/fixed speakers, sentinel and disabled paths.\n";
}

'''
(OUT/'xl-portraits-regression.cpp').write_text(prefix+source+tail,encoding='utf-8')
print(OUT/'xl-portraits-regression.cpp')
