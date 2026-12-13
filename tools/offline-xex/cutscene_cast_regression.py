"""Execute native campaign cutscene cast construction with extra officers."""
import re
from xl_roster_inventory import ROOT

out=ROOT/'empires-rex10/captures/2026-12-13/cutscene-cast';out.mkdir(parents=True,exist_ok=True)
prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text(encoding='utf-8').split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')]
prefix=prefix.replace('uint16_t u16;','uint16_t u16;uint8_t u8;')
prefix+=r'''
bool enabled=true,patched=true;
namespace sw2e::officers {uint32_t ExtraRecord(uint32_t id){return enabled&&(id==416||id==417)?0x7000+(id-416)*156:0;}}
void __savegprlr_27(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=27;i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}
void __restgprlr_27(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=27;i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}
void __savegprlr_26(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=26;i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}
void __restgprlr_26(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=26;i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}
void sub_8233AAC0(PPCContext&,uint8_t*b){for(unsigned i=0;i<16;++i)put16(b,0x82900ca8+i*2,415);}
void sub_821E5200(PPCContext&,uint8_t*){} // Fixture supplies resolved actual unit IDs.
void sub_8233A1A8(PPCContext&c,uint8_t*b){put32(b,0x21000+c.r3.u32*4,c.r4.u32);}
void sub_821E5020(PPCContext&c,uint8_t*){c.r3.u64=18;}
void sub_8233A1D8(PPCContext&,uint8_t*){}
void sub_8233A1C0(PPCContext&c,uint8_t*){c.r3.u64=8;}
void sub_82193020(PPCContext&c,uint8_t*){auto id=c.r3.u32;c.r3.u64=id==595?(enabled?416:415):id==596?(enabled?417:415):id<415?id:415;}
void sub_8233A428(PPCContext&,uint8_t*){}
void sub_8233A448(PPCContext&,uint8_t*){}
void sub_8233A4A8(PPCContext&,uint8_t*){}
void sub_8233A540(PPCContext&,uint8_t*){}
'''
hook=(ROOT/'empires-rex10/src/recomp/ExtraCampaignMenuHooks.inc').read_text(encoding='utf-8')
hook=re.search(r'void sw2e_extra_campaign_id_821E63BC\(.*?\n\}',hook,re.S)[0]
def native(fn):
 for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
  m=re.search(r'DEFINE_REX_FUNC\(sub_'+fn+r'\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
  if m:
   body=m[0]
   if fn=='821E62D0':
    marker='\t// bgt cr6,0x821e63dc'
    assert marker in body
    # Remove any generated hook at this address before inserting the test switch.
    body=re.sub(r'\s*sw2e_extra_campaign_id_821E63BC\(ctx.cr6, ctx.r3\);','',body)
    body=body.replace(marker,'\tif(patched) sw2e_extra_campaign_id_821E63BC(ctx.cr6,ctx.r3);\n'+marker)
   return body
 raise AssertionError(fn)
tail=r'''
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*b=arena.data();unsigned cases=0;
for(unsigned active=0;active<2;++active)for(unsigned position=0;position<7;++position)for(unsigned first:{595u,596u}){
 std::fill(arena.begin(),arena.end(),0);enabled=active;
 constexpr uint32_t state=0x8274a06c,table=0x20000;
 // Native context: event0, resource list pointer at context+24.
 put32(b,state,0);put32(b,state+24,table);
 for(unsigned i=0;i<15;++i)put32(b,table+i*4,i<9?44:0xffffffff);
 put32(b,table+position*4,first);put32(b,table+(position+1)*4,first==595?596:595);
 put32(b,table+(position+2)*4,415); // Invalid officer must never become an actor.
 for(unsigned old=0;old<2;++old){patched=old;PPCContext c{};c.r1.u64=0x10000;
  sub_821E62D0(c,b);assert(c.r1.u32==0x10000);
  unsigned count=0,gracia=0,yoshi=0;
  for(unsigned i=0;i<8;++i){unsigned id=get16(b,0x82900ca8+i*2);if(id!=415)++count;gracia+=id==416;yoshi+=id==417;}
  assert(gracia==unsigned(active&&old)&&yoshi==unsigned(active&&old));
  assert(count==(active&&old?8u:6u)); // Six stock actors, two imported, one invalid415.
  ++cases;
 }
}
std::cout<<"PASS: "<<cases<<" native cutscene cast cases; both extra officers in all cast positions, disabled paths, invalid415 and old omission reproduced.\n";
}
'''
(out/'cutscene-cast-regression.cpp').write_text(prefix+hook+native('82339FC8')+native('821E62D0')+tail,encoding='utf-8')
print(out/'cutscene-cast-regression.cpp')
