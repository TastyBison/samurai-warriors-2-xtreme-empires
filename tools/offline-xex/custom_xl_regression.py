"""Exercise production custom-XL routes and native saved-record reconstruction."""
from pathlib import Path
import re, shutil
from xl_roster_inventory import Archive, ROOT

OUT=ROOT/'empires-rex10/captures/2026-12-14/custom-xl'
(OUT/'mods').mkdir(parents=True,exist_ok=True)
shutil.copy2(OUT/'new-officer-xl-labels.tl',OUT/'mods/new-officer-xl-labels.tl')
SRC=ROOT/'empires-rex10/src/recomp'
prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text(encoding='utf-8').split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')]
prefix=prefix.replace('uint16_t u16;','uint16_t u16;uint8_t u8;')
prefix=prefix.replace('PPCCRRegister cr6;', 'struct FPR{double f64{};};FPR f1;PPCCRRegister cr6;')
prefix+=r'''
#include "recomp/NewOfficerWeapons.h"
#define REXLOG_INFO(...) ((void)0)
bool extended=true,gracia=true,yoshimoto=true;
namespace sw2e::xl{bool Extended(){return extended;}}
namespace sw2e::officers{bool GraciaEnabled(){return gracia;}bool YoshimotoEnabled(){return gracia&&yoshimoto;}uint32_t ExtraRecord(uint32_t){return gracia?0x1000:0;}}
extern "C" void sub_8215FCA8(PPCContext&,uint8_t*);
unsigned loads{},selected_motion{},selected_equipment{},preview_body{},preview_motion{},preview_equipment{};
void sub_82233830(PPCContext&c,uint8_t*){++loads;selected_motion=c.r3.u32;c.r3.u64=999;c.r4.u64=999;}
void sub_822338F8(PPCContext&c,uint8_t*){++loads;assert(c.r3.u32==selected_motion);c.r5.u64=999;}
void sub_8215CFF8(PPCContext&c,uint8_t*){++loads;selected_equipment=c.r3.u32;c.r6.u64=999;}
void sub_8215D5B0(PPCContext&c,uint8_t*){++loads;assert(c.r3.u32==selected_equipment);c.r7.u64=999;}
void sub_8222F268(PPCContext&,uint8_t*){++loads;}
void sub_8222F3B8(PPCContext&,uint8_t*){++loads;}
void __imp__sub_8215FCA8(PPCContext&c,uint8_t*){c.r3.u64=106;}
void __imp__sub_822A3048(PPCContext&,uint8_t*){}
void __imp__sub_8228A118(PPCContext&,uint8_t*){}
void __imp__sub_8220B578(PPCContext&,uint8_t*);
namespace sw2e::xl{void PrepareActor(PPCContext&,uint8_t*);}
void __imp__sub_8220E328(PPCContext&c,uint8_t*b){sw2e::xl::PrepareActor(c,b);preview_body=c.r4.u32;preview_motion=c.r5.u32;preview_equipment=c.r6.u32;}
void __savegprlr_26(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=26;i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}
void __restgprlr_26(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=26;i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}
void sub_821618D8(PPCContext&c,uint8_t*){if(c.r3.u32>=400&&c.r3.u32<415)c.r3.u64=420+c.r3.u32-400;}
void __imp__sub_8232CFC8(PPCContext&c,uint8_t*){c.r3.u64=0;}
void __imp__sub_822334C8(PPCContext&c,uint8_t*){c.r3.u64=0;}
void __imp__sub_822901F8(PPCContext&,uint8_t*){}
'''

def native(name,rename=None):
    for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
        m=re.search(r'DEFINE_REX_FUNC\(sub_'+name+r'\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
        if m:return m[0].replace('DEFINE_REX_FUNC(sub_'+name+')','DEFINE_REX_FUNC('+rename+')') if rename else m[0]
    raise AssertionError(name)

source=(SRC/'NewOfficerWeapons.cpp').read_text()
source=re.sub(r'^#include "[^\"]+"\n|^#include <rex/[^>]+>\n','',source,flags=re.M)
actor=(SRC/'XlExtended.cpp').read_text().split('void PrepareActor(',1)[1].split('void ProbeAssets(',1)[0]
source+='\nnamespace sw2e::xl{void PrepareActor('+actor+'}\n'
weapon_source=(SRC/'XlWeapons.cpp').read_text()
inventory=weapon_source.split('int Character(',1)[1].split('void Unlock(',1)[0]
identity=re.search(r'constexpr std::array<uint32_t,6> item_officers\{[^}]+\}',weapon_source)[0]+';'
source+='\nnamespace inventory_test{'+identity+'unsigned Characters(){return 6;}int Character('+inventory+'}\n'
move=(SRC/'XlMoveList.cpp').read_text().split('namespace sw2e::xl {',1)[0]
source+=re.sub(r'^#include "[^\"]+"\n','',move,flags=re.M)
e=Archive('empires')
table=e.data[0x1b5ac:0x1b5ac+29*4]
setup='\n'.join(f'b[mapped(0x8251b5acu+{i})]={value};' for i,value in enumerate(table))

tail=r'''
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*b=arena.data();unsigned cases=0;
put32(b,0x827A6B80,0x20000);put32(b,0x8274DD3C,0x30000);
SETUP
sw2e_all_new_officer_weapons=true;
for(unsigned mask=0;mask<64;++mask)for(bool female:{false,true}){
 auto menu=sw2e::edit::MakeMenu(female,mask);assert(menu.count==(female?29:24)+std::popcount(mask));
 for(unsigned i=0;i<6;++i){bool found=false;for(unsigned j=0;j<menu.count;++j)if(menu.styles[j]==sw2e::edit::kXlStyles[i].motion){found=true;assert(menu.labels[j]==282+i);}assert(found==bool(mask&(1<<i)));}
 for(unsigned i=0;i<menu.count;++i)assert(menu.labels[i]<=20||(menu.labels[i]>=256&&menu.labels[i]<288));++cases;
}
PPCRegister table{},count{};count.u64=18;sw2e_edit_weapon_input(table,count);assert(count.u32==35);
for(unsigned i=0;i<count.u32;++i)assert(get32(b,table.u32+i*4)==sw2e::edit::MakeMenu(true,63).styles[i]);
assert(Menus().caption_rows==14&&Menus().caption_atlas);
for(auto style:sw2e::edit::kXlStyles)for(unsigned body=28;body<=56;++body){
 put32(b,0x30000+1060,style.motion);b[0x30000+1070]=7;PPCContext c{};c.r3.u64=body;sub_8220B578(c,b);
 assert(get32(b,0x30000+1060)==style.motion&&b[0x30000+1070]==7);++cases;
}
// Serialize/restore the existing56-byte record, then execute the actual native
// custom-unit reconstruction. No live save file is read or written.
for(unsigned slot=0;slot<15;++slot)for(auto style:sw2e::edit::kXlStyles){
 unsigned raw=0x8266a568+636+slot*56,unit=420+slot,body=61+slot%3;
 put32(b,raw+24,body);put32(b,raw+32,style.motion);put32(b,raw+36,47+slot%4);b[mapped(raw+45)]=0;
 std::array<uint8_t,56>saved{};std::memcpy(saved.data(),b+mapped(raw),56);std::memset(b+mapped(raw),0,56);std::memcpy(b+mapped(raw),saved.data(),56);
 PPCContext c{};c.r1.u64=0x18000;c.r3.u64=slot;sub_821AD6F0(c,b);assert(c.r1.u32==0x18000);
 assert(b[0x20000+unit*44+6]==body&&b[0x20000+unit*44+7]==style.motion&&b[0x20000+unit*44+9]==style.equipment);
 assert(get32(b,raw+36)==47+slot%4);assert(sw2e::edit::CustomMotion(unit,b)==style.motion);
 assert(inventory_test::Character(c,b,400+slot)==int(style.item_character));
 c={};c.r3.u64=400+slot;sub_8232CFC8(c,b);assert(c.r3.u32==(style.motion==112?1:style.motion==114?2:0));++cases;
 for(unsigned tier=0;tier<4;++tier){
  c={};c.r3.u64=0x9000;c.r4.u64=body;c.r5.u64=style.motion;c.r6.u64=style.equipment+tier;c.r9.u64=77;loads=0;
  sw2e::xl::PrepareActor(c,b);assert(loads==4&&c.r3.u32==0x9000&&c.r4.u32==body&&c.r5.u32==style.motion&&c.r6.u32==style.equipment+tier&&c.r9.u32==77);++cases;
 }
 for(unsigned preview:{28u,51u,56u}){
  c={};c.r4.u64=preview;c.r5.u64=style.motion;c.r6.u64=0;sub_8220E328(c,b);
  assert(!custom_preview&&preview_body==preview&&preview_motion==style.motion&&preview_equipment==style.equipment);++cases;
 }
}
for(unsigned flags=0;flags<8;++flags){extended=flags&1;gracia=flags&2;yoshimoto=flags&4;
 for(auto style:sw2e::edit::kXlStyles){bool available=extended&&(style.motion!=114||gracia)&&(style.motion!=115||(gracia&&yoshimoto));assert(sw2e::edit::XlAvailable(style.motion)==available);++cases;}
}
extended=true;gracia=yoshimoto=true;
{PPCContext named{};assert(inventory_test::Character(named,b,35)==2);assert(inventory_test::Character(named,b,36)==3);
 assert(inventory_test::Character(named,b,104)==-1 && inventory_test::Character(named,b,105)==-1);}
b[0x20000+590*44+6]=61;b[0x20000+590*44+7]=112;assert(sw2e::edit::CustomMotion(590,b)==112);
b[0x20000+590*44+6]=66;assert(sw2e::edit::CustomMotion(590,b)==UINT32_MAX);
assert(sw2e::edit::CustomMotion(419,b)==UINT32_MAX&&sw2e::edit::CustomMotion(435,b)==UINT32_MAX);
PPCContext c{};c.r4.u64=2;c.r5.u64=112;c.r6.u64=110;sw2e::xl::PrepareActor(c,b);assert(c.r4.u32==66&&c.r5.u32==112);
extended=false;c={};c.r4.u64=61;c.r5.u64=112;c.r6.u64=104;sw2e::xl::PrepareActor(c,b);assert(c.r4.u32==61&&c.r6.u32==104);
std::cout<<"PASS: "<<cases<<" custom XL menu/body/save-reload/native-unit/inventory/type/preview/tier cases; custom appearance/voice retained, named and disabled paths preserved.\n";
}
'''
(OUT/'custom-xl-regression.cpp').write_text(prefix+native('8220B578','__imp__sub_8220B578')+source+native('821AD6F0')+tail.replace('SETUP',setup),encoding='utf-8')
print(OUT/'custom-xl-regression.cpp')
