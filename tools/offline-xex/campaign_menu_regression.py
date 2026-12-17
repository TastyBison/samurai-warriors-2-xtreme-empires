"""Native player setters, clan validity/allocation, menu tile and transfer fixture."""
from pathlib import Path
import json,re,shutil
from xl_roster_inventory import ROOT
SOURCE=ROOT/'empires-rex10/src/recomp'
OUT=ROOT/'empires-rex10/captures/2026-12-11/campaign-menu'
OUT.mkdir(parents=True,exist_ok=True)
old=(ROOT/'empires-rex10/captures/2026-12-04/gracia-slot/gracia-slot-regression.cpp').read_text()
prefix=old[:old.index('int main(){')].replace('uint16_t u16;','uint16_t u16;int16_t s16;uint8_t u8;')
prefix=prefix.replace('base[uint32_t(a)]=uint8_t(v)','base[mapped(uint32_t(a))]=uint8_t(v)')
prefix=prefix.replace('PPCCRRegister cr6;','PPCCRRegister cr0,cr6;')
stubs=r'''
namespace sw2e::xl {bool Extended(){return sw2e::officers::GraciaEnabled();}}
bool strategy_identity_probe{};
uint32_t sw2e_strategy_extra_officer(uint32_t unit,unsigned side){return strategy_identity_probe&&side<2&&unit>=595&&unit<=596?416+unit-595:415;}
int sw2e_strategy_xl_character(uint32_t unit,unsigned side){auto id=sw2e_strategy_extra_officer(unit,side);return id==416?2:id==417?3:-1;}
void __imp__sub_822A3248(PPCContext&,uint8_t*){}
void __imp__sub_822A2108(PPCContext&,uint8_t*){}
void __imp__sub_8222B8B8(PPCContext&,uint8_t*);
void __imp__sub_8222AC88(PPCContext&,uint8_t*){}
extern "C" void sub_8222AC88(PPCContext&,uint8_t*);
void __imp__sub_82224B98(PPCContext&,uint8_t*){}
void __imp__sub_823022C0(PPCContext&,uint8_t*){}
void __imp__sub_821668E8(PPCContext&c,uint8_t*){c.r3.u64=0;}
void __imp__sub_821617C8(PPCContext&c,uint8_t*){c.r3.u64=0x825BF330;}
#define REX_CALL_INDIRECT_FUNC(p) predicate_call(ctx,base,p)
void predicate_call(PPCContext&,uint8_t*,uint32_t);
void sub_821669D0(PPCContext&,uint8_t*);
void sub_82166CD8(PPCContext&,uint8_t*);
void sub_82166E30(PPCContext&,uint8_t*);
void sub_82166C20(PPCContext&,uint8_t*);
void sub_82162598(PPCContext&,uint8_t*);
void sub_82162548(PPCContext&,uint8_t*);
void sub_821625E8(PPCContext&,uint8_t*);
void sub_82179408(PPCContext&c,uint8_t*){c.r3.u64=3;}
bool connected_fiefs=true;
void sub_82167530(PPCContext&c,uint8_t*){c.r3.u64=0;}
void sub_82168A28(PPCContext&c,uint8_t*){c.r3.u64=0;}
void sub_82179F00(PPCContext&c,uint8_t*){c.r3.u64=connected_fiefs;}
void sub_82179F98(PPCContext&c,uint8_t*){c.r3.u64=connected_fiefs;}
void sub_821679F8(PPCContext&c,uint8_t*){c.r3.u64=24;}
void sub_82165080(PPCContext&,uint8_t*);
void sub_82196F20(PPCContext&,uint8_t*);
void sub_82199D30(PPCContext&c,uint8_t*){c.r3.u64=0;}
void sub_8217D8A0(PPCContext&,uint8_t*);
void sub_8233A008(PPCContext&,uint8_t*);
void native_battle_set_unit(PPCContext&,uint8_t*);
void native_set_troops(PPCContext&,uint8_t*);
void native_set_max_troops(PPCContext&,uint8_t*);
void sub_8216D960(PPCContext&c,uint8_t*){c.r3.u64=0x80000;}
void sub_82192E58(PPCContext&c,uint8_t*){c.r3.u64=1;} // Actual OK has been pressed.
void sub_82192120(PPCContext&,uint8_t*);
void sub_82192170(PPCContext&,uint8_t*);
void sub_82192180(PPCContext&,uint8_t*);
void sub_8217FE98(PPCContext&,uint8_t*);
void sub_8219D9E0(PPCContext&c,uint8_t*){c.r3.u64=415;}
void sub_8217FD40(PPCContext&c,uint8_t*){c.r3.u64=0;}
void sub_82162270(PPCContext&,uint8_t*);
void sub_821936D8(PPCContext&,uint8_t*);
void sub_821938B0(PPCContext&,uint8_t*);
void sub_821E5D70(PPCContext&,uint8_t*);
void sub_8219D9C8(PPCContext&,uint8_t*);
void sub_82165740(PPCContext&,uint8_t*);
void ppc_trap(PPCContext&,uint8_t*,int){assert(false);}
void sub_821D77F0(PPCContext&,uint8_t*);
void sub_821E4EB0(PPCContext&,uint8_t*);
void sub_8233A438(PPCContext&,uint8_t*);
void sub_8233A0E0(PPCContext&,uint8_t*);
void sub_8233A090(PPCContext&,uint8_t*);
void sub_821623D0(PPCContext&,uint8_t*);
void sub_821D64D0(PPCContext&c,uint8_t*){c.r3.u64=0;} // Test nonallied clans.
unsigned sorted_queries{};
void sub_82165378(PPCContext&c,uint8_t*){++sorted_queries;assert(c.r5.u32==0x82165130);}
void sub_822A9EB0(PPCContext&,uint8_t*){}
void sub_823028A0(PPCContext&c,uint8_t*){c.r3.u64=1;}
void sub_82225E48(PPCContext&,uint8_t*){}
void sub_82162648(PPCContext&,uint8_t*);
void sub_823023B8(PPCContext&,uint8_t*);
void sub_821639F8(PPCContext&,uint8_t*);
void sub_82163918(PPCContext&,uint8_t*);
void sub_82165BF8(PPCContext&,uint8_t*);
void sub_821627F8(PPCContext&,uint8_t*);
void sub_821621F8(PPCContext&,uint8_t*){} // Unrelated initial troop calculation.
void sub_82164A60(PPCContext&,uint8_t*){} // Unrelated friendship update.
void sub_82176F28(PPCContext&,uint8_t*){} // Unrelated policy update.
void sub_82161890(PPCContext&,uint8_t*);
void sub_8222B238(PPCContext&,uint8_t*);
void sub_8222A770(PPCContext&c,uint8_t*){c.r3.u64=0;} // No fief reassignment in copy test.
void sub_82178940(PPCContext&,uint8_t*){}
void sub_8219EF28(PPCContext&,uint8_t*){}
void sub_8222B130(PPCContext&,uint8_t*){}
void sub_82179310(PPCContext&,uint8_t*){}
void sub_8248E500(PPCContext&c,uint8_t*b){std::memmove(b+mapped(c.r3.u32),b+mapped(c.r4.u32),c.r5.u32);}
void sub_8248E9D0(PPCContext&c,uint8_t*b){std::memset(b+mapped(c.r3.u32),c.r4.u32,c.r5.u32);}
int handoff_phase=-1,battle_entry_calls{},setup_calls{},handoff_action=19;
void sub_8219DE10(PPCContext&,uint8_t*){}
void sub_8217FD90(PPCContext&c,uint8_t*){handoff_phase=c.r3.u32;}
void sub_8219E998(PPCContext&c,uint8_t*){c.r3.u64=handoff_action;}
void sub_82198C08(PPCContext&,uint8_t*){++battle_entry_calls;}
void sub_8219A020(PPCContext&,uint8_t*){++setup_calls;}
void sub_82339FE8(PPCContext&,uint8_t*);
void sub_82180120(PPCContext&,uint8_t*);
void sub_82180170(PPCContext&,uint8_t*);
void sub_82180558(PPCContext&,uint8_t*);
unsigned assigned_unit{},assigned_troops{},assigned_max_troops{};
void sub_8233A008(PPCContext&c,uint8_t*b){assigned_unit=c.r5.u32;native_battle_set_unit(c,b);}
void sub_8233A0E0(PPCContext&c,uint8_t*b){assigned_troops=c.r5.u32;native_set_troops(c,b);}
void sub_8233A090(PPCContext&c,uint8_t*b){assigned_max_troops=c.r5.u32;native_set_max_troops(c,b);}
uint32_t portrait_atlas{},portrait_tile{},portrait_x{},portrait_y{};
void sub_82224710(PPCContext&c,uint8_t*){c.r3.u64=0xabc;}
void sub_8217DC88(PPCContext&c,uint8_t*){c.r3.u64=0xdef;}
void sub_822CF618(PPCContext&c,uint8_t*){c.r3.u64=0;}
void sub_822A2FC0(PPCContext&c,uint8_t*){portrait_atlas=c.r3.u32;portrait_tile=c.r4.u32;portrait_x=c.r5.u32;portrait_y=c.r6.u32;}
'''
for start in [17,21,22,23,24,26,27,28,29,30]:
 if f'void __savegprlr_{start}(' in prefix:continue
 stubs+=f'''void __savegprlr_{start}(PPCContext&c,uint8_t*b){{auto*r=&c.r0;for(unsigned i={start};i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}}
void __restgprlr_{start}(PPCContext&c,uint8_t*b){{auto*r=&c.r0;for(unsigned i={start};i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}}
'''
production=(SOURCE/'TerritorySetup.inc').read_text().replace('#include "recomp/TerritorySetupHooks.inc"',(SOURCE/'TerritorySetupHooks.inc').read_text())
production+='\n'+(SOURCE/'CampaignBattleEligibility.inc').read_text()
production+='\n'+(SOURCE/'ExtraCampaignImport.inc').read_text().replace('#include "recomp/ExtraCampaignMenuHooks.inc"',(SOURCE/'ExtraCampaignMenuHooks.inc').read_text())
portrait=(SOURCE/'XlPortraits.cpp').read_text();portrait=portrait[portrait.index('namespace {'):]
wanted={'821E5D70','821D77F0','821D8468','821E5200','8233A438','8217FE98','82192FB0','82192120','82192170','82192180','8233A1A8','8233A110','821936D8','821938B0','82193C48','82162270','82339FE8','82180120','82180170','821801C0','82180558','82196F20','82165080','82165740','82192190','821927D8','8217D8A0','821623D0','8219A380','82162548','821625E8','821D6740','821D6810','821D68E0','821D6998','821D6A80','821627B0','8219EDE0','8219D9C8','8219EE70','8219EE98','8219EF80','8219DDD8','82169330','8216A060','821639F8','82163918','82163998','82166630','82165BF8','821627F8','821669D0','82166CD8','82166E30','82166C20','82162598','821E4EB0','822206A8','822D0258','82226A20','823023B8','82162648','82161890','8222B238'}
native=[];portrait_windows=[]
for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
 for m in re.finditer(r'DEFINE_REX_FUNC\(sub_([A-F0-9]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S):
  if m[1] in wanted:native.append(m[0].rstrip())
  if m[1]=='821D77F0':
   before=m[0].rstrip().replace('sub_821D77F0','before_patch_rally_speaker')
   before=re.sub(r'\s*sw2e_extra_campaign_id_821D(?:7818|78DC|7940)\(ctx.cr6, ctx.r(?:31|4)\);','',before)
   native.append(before)
  if m[1]=='8217FE98':
   before=m[0].rstrip().replace('sub_8217FE98','before_patch_roster_copy')
   before=re.sub(r'\s*sw2e_extra_campaign_id_8217FEC4\(ctx.cr6, ctx.r30\);','',before)
   native.append(before)
  if m[1]=='8233A0E0':native.append(m[0].rstrip().replace('sub_8233A0E0','native_set_troops'))
  if m[1]=='8233A090':native.append(m[0].rstrip().replace('sub_8233A090','native_set_max_troops'))
  if m[1]=='8233B698':
   window=m[0][m[0].index('loc_8233B6C0:'):m[0].index('\t// bl 0x8232c9c8')]
   portrait_windows.append('void battle_player_cache(PPCContext&ctx,uint8_t*base){\n'+window+'\n}')
  if m[1]=='82180558':
   before=m[0].rstrip().replace('sub_82180558','before_patch_battle_phase')
   before=re.sub(r'\s*sw2e_extra_campaign_id_821805(?:7C|90)\(ctx.cr6, ctx.r3\);','',before)
   native.append(before)
  if m[1]=='8233A008':native.append(m[0].rstrip().replace('sub_8233A008','native_battle_set_unit'))
  if m[1]=='82207880':
   for name,start,end in [('post_ok_transition','// li r3,2','// bl 0x823345e8'),('battle_phase_dispatch','// bl 0x82180120','// bl 0x8219e998')]:
    # Exact windows are located by original addresses, not ambiguous opcodes.
    if name=='post_ok_transition':
     window=m[0][m[0].index('loc_82207C44:'):m[0].index('loc_82207C74:')]
    else:window=m[0][m[0].index('loc_82207CEC:'):m[0].index('loc_82207D20:')]
    portrait_windows.append('void '+name+'(PPCContext&ctx,uint8_t*base){\n'+window+'\nloc_82207D94:handoff_phase=ctx.r31.u32;return;\nloc_82207D9C:return;\nloc_82207D90:return;\n}')

  if m[1]=='82192940':
   window=m[0][m[0].index('\t// li r27,0'):]
   window=window[:window.index('\t// cmpwi cr6,r31,0')]
   portrait_windows.append('void visible_battle_picker(PPCContext&ctx,uint8_t*base){\n'+window+'\n}')
  if m[1] in {'822F8AE8','822F8E40'}:
   # Compile the real direct-draw instruction window after native tile lookup,
   # including the inserted hook and final call. Other UI/text work is irrelevant.
   start='\t// li r11,112' if m[1]=='822F8AE8' else '\t// li r5,1'
   window=m[0][m[0].index(start):]
   window=window[:window.index('sub_822A2FC0(ctx, base);')+len('sub_822A2FC0(ctx, base);')]
   assert 'sw2e_xl_menu_portrait' in window
   portrait_windows.append('void portrait_window_'+m[1]+'(PPCContext&ctx,uint8_t*base){\n'+window+'\n}')
assert len(native)==len(wanted)+6
assert len(portrait_windows)==6
fixture=r'''
void predicate_call(PPCContext&c,uint8_t*b,uint32_t p){
 if(p==0x821669D0)sub_821669D0(c,b);
 else if(p==0x82166CD8)sub_82166CD8(c,b);
 else if(p==0x82166E30)sub_82166E30(c,b);
 else if(p==0x82166C20)sub_82166C20(c,b);
 else c.r3.u64=0;
}
void __imp__sub_8222B8B8(PPCContext&c,uint8_t*b){
 sub_8222AC88(c,b); // Capture while the edited rows still exist.
 sub_8217D6E8(c,b); // Native base-scenario load resets the extra rows too.
 // Run the actual source-address add, hook and memcpy at BOTH native call sites.
 // Poison the adjacent stock bytes: the old pre-add hook copied these instead.
 const uint32_t state=0x827532C8,header=0x30000,snapshot=0x70000;
 put32(b,state,header);put32(b,state+8,snapshot);
 for(unsigned id:{416u,417u})std::memset(b+snapshot+id*156,0xcd,156);
 put32(b,header+24,1);put32(b,header+28,1);
 for(unsigned first:{416u,417u}) {
  const unsigned second=first==416?417:416;
  put32(b,header+32,first);put32(b,header+128,second);
  sub_8222B238(c,b);
  assert(get16(b,sw2e::officers::ExtraRecord(first))==(first==416?595:596));
  assert(get16(b,sw2e::officers::ExtraRecord(second))==(second==416?595:596));
 }
 c.r3.u64=0xfeed;
}
int main(){SetErrorMode(SEM_FAILCRITICALERRORS|SEM_NOGPFAULTERRORBOX);auto*base=arena.data();using namespace sw2e::officers;
 sw2e_gracia_slot=true;sw2e_yoshimoto_slot=true;
 const auto gracia=ExtraRecord(416),yoshimoto=ExtraRecord(417);assert(gracia&&yoshimoto);
 assert(base[gracia+81]==0&&base[yoshimoto+81]==0&&base[gracia+82]==25&&base[yoshimoto+82]==25);
 assert(base[gracia+83]==25&&base[yoshimoto+83]==25); // No default post/fief.

 assert(StrategyPortraits()!=0);


 // After OK: execute actual battle-slot conversion, transition predicates and
 // the exact two campaign-dispatch instruction windows that chose next turn.
 const uint32_t battle_config=0x82900CA8;
 for(unsigned main:{0u,414u,415u,416u,417u,418u})for(unsigned enemy:{1u,415u,416u,417u,418u}) {
   put16(base,battle_config,main);put16(base,battle_config+16,enemy);
   bool good_main=main<415||main==416||main==417;
   bool good_enemy=enemy<415||enemy==416||enemy==417;
   auto c=context(0);sub_82180120(c,base);assert(c.r3.u32==(good_main&&good_enemy));
   c=context(0);sub_82180170(c,base);assert(c.r3.u32==(good_main&&!good_enemy));
   c=context(0);sub_82180558(c,base);assert(c.r3.u32==(good_main&&good_enemy?8:0));
   handoff_phase=-1;c=context(0);post_ok_transition(c,base);
   assert(handoff_phase==(good_main&&good_enemy?9:0));
   for(int action:{6,7,19}) {
     handoff_action=action;battle_entry_calls=setup_calls=0;c=context(0);battle_phase_dispatch(c,base);
     assert(battle_entry_calls==(good_main&&good_enemy&&action==19?1:0));
     assert(setup_calls==(good_main&&good_enemy&&action!=19?1:0));
   }
 }
 for(unsigned id:{416u,417u}) {
   put16(base,battle_config,id);put16(base,battle_config+16,1);
   auto old_transition=context(0);before_patch_battle_phase(old_transition,base);assert(old_transition.r3.u32==0);
   auto new_transition=context(0);sub_82180558(new_transition,base);assert(new_transition.r3.u32==8);
   auto p=ExtraRecord(id);base[p+80]=2;base[p+81]=3;base[p+82]=3;base[p+83]=4;
   auto c=context(0);c.r4.u64=0;c.r5.u64=id==416?595:596;sub_8233A008(c,base);
   assert(get16(base,battle_config)==id);
   c=context(0);c.r4.u64=0;sub_82339FE8(c,base);assert(c.r3.u32==id);
   c=context(0);c.r4.u64=0;sub_8233A060(c,base);assert(c.r3.u32==(id==416?595:596));
   c=context(0);sub_821801C0(c,base);assert(c.r3.u32==1); // New ruler really participates.
 }
 for(unsigned side=0;side<2;++side)for(unsigned slot=0;slot<8;++slot)put16(base,battle_config+side*16+slot*2,415);

 // Normal campaign path: real OK callback -> selected request copy -> actual
 // bulk roster transfer -> actual ID/unit/troop storage -> phase dispatch.
 const uint32_t selected_ui=0x825D3308,request=0x825D3344;
 put32(base,0x80000+1696,0x81000);
 for(unsigned id:{416u,417u})for(unsigned slot:{0u,1u,2u,6u,7u}) {
   const auto ptr=ExtraRecord(id);put16(base,ptr+74,2000);
   for(unsigned i=0;i<9;++i)put32(base,request+12+i*4,415);
   for(unsigned i=0;i<8;++i)put32(base,selected_ui+28+i*4,415);
   put32(base,selected_ui+28+slot*4,id);put32(base,selected_ui+16,200);put32(base,selected_ui+20,0);
   auto c=context(0);sub_82192FB0(c,base);
   assert(get32(base,0x81000)==3&&get32(base,0x81004)==200);
   assert(get32(base,request+12+slot*4)==id);
   for(unsigned side=0;side<2;++side)for(unsigned i=0;i<8;++i)put16(base,battle_config+side*16+i*2,415);
   c=context(0);c.r4.u64=request+12;c.r5.u64=9;before_patch_roster_copy(c,base);
   assert(get16(base,battle_config+slot*2)==415); // Reproduce remaining lost roster bug.
   c=context(0);c.r4.u64=request+12;c.r5.u64=9;sub_8217FE98(c,base);
   assert(get16(base,battle_config+slot*2)==id);
   c=context(0);c.r4.u64=slot;sub_8233A060(c,base);assert(c.r3.u32==(id==416?595:596));
   c=context(0);c.r4.u64=slot;sub_8233A110(c,base);assert(c.r3.u32==2000);
   if(slot==0) {
     put16(base,battle_config+16,1);
     handoff_phase=-1;c=context(0);post_ok_transition(c,base);assert(handoff_phase==9);
     handoff_action=19;battle_entry_calls=0;c=context(0);battle_phase_dispatch(c,base);assert(battle_entry_calls==1);
   }
 }
 // Automatic defender selection must also retain imported enemy generals.
 for(unsigned id:{416u,417u}){auto p=ExtraRecord(id);base[p+80]=2;base[p+81]=2;base[p+82]=3;base[p+83]=4;put16(base,p+74,id==416?2000:1500);}
 put16(base,0x20000+3*120+4,415);
 auto defenders=context(3);defenders.r4.u64=4;defenders.r5.u64=3;defenders.r6.u64=0x72000;
 sub_82193C48(defenders,base);
 assert((get32(base,0x72000)==416||get32(base,0x72000)==417));
 assert((get32(base,0x72004)==416||get32(base,0x72004)==417)&&get32(base,0x72000)!=get32(base,0x72004));
 // Player cache copies true IDs and correctly recognizes a second extra player.
 for(unsigned second_player:{8u,1u}) {
   put16(base,battle_config,416);put16(base,battle_config+2,417);put16(base,battle_config+16,1);
   auto c=context(0);c.r4.u64=0;sub_8233A1A8(c,base);c=context(1);c.r4.u64=second_player;sub_8233A1A8(c,base);
   c=context(0);c.r29.u64=battle_config;c.r31.u64=0x8266A568;c.r11.u64=0x8266A568+176;c.r8.u64=415;c.r9.u64=0;
   battle_player_cache(c,base);
   assert(get32(base,0x8266A568+176)==416&&get32(base,0x8266A568+248)==(second_player==8?415:417));
   assert((get32(base,0x8266A568+552)&3)==(second_player==8?1:2));
 }
 for(unsigned id:{416u,417u}){auto p=ExtraRecord(id);base[p+80]=2;base[p+81]=0;base[p+82]=25;base[p+83]=25;}

 // Pre-battle event37 must select the real extra commander, not stale Sanada.
 const uint32_t speaker_cache=0x8274A090;
 for(unsigned id:{416u,417u}) {
   const auto ptr=ExtraRecord(id);base[ptr+80]=2;base[ptr+81]=3;base[ptr+82]=3;
   put16(base,0x8266A568+0x252AC,id);
   for(unsigned side=0;side<2;++side)for(unsigned slot=0;slot<8;++slot)put16(base,battle_config+side*16+slot*2,415);
   put16(base,battle_config,id);put16(base,battle_config+16,1);base[mapped(battle_config+99)]=0;
   put32(base,speaker_cache,0);
   auto before=context(0);put32(base,before.r1.u32-176+80,0);before_patch_rally_speaker(before,base);
   assert(get32(base,speaker_cache)==0); // Exact previous cached-Sanada fallback.
   auto c=context(0);sub_821D8468(c,base);
   assert(c.r3.u32==1&&get32(base,speaker_cache)==id);
   c=context(1);sub_821E5200(c,base);assert(c.r3.u32==(id==416?595:596));
   // Actual ally/leader relation retains clan and identity constraints.
   c=context(id);c.r4.u64=id;c.r5.u64=1;sub_821E5D70(c,base);assert(c.r3.u32==1);
   c=context(id);c.r4.u64=415;c.r5.u64=1;sub_821E5D70(c,base);assert(c.r3.u32==0);
 }
 for(unsigned id:{416u,417u}){auto p=ExtraRecord(id);base[p+80]=2;base[p+81]=0;base[p+82]=25;base[p+83]=25;}
 // Actual geography-based list used by the visible Invade/Defend officer menu.
 const uint32_t candidates=0x825BF330,picker=0x825D3308,display=0x60000;
 for(unsigned id:{416u,417u}) {
   for(unsigned other:{416u,417u})base[ExtraRecord(other)+80]=0;
   const auto ptr=ExtraRecord(id);base[ptr+80]=2;base[ptr+81]=3;base[ptr+82]=3;base[ptr+83]=4;put16(base,ptr+74,2000);
   for(unsigned mode:{0u,1u}) {
     connected_fiefs=true;
     auto c=context(mode);c.r4.u64=3;c.r5.u64=4;c.r6.u64=candidates;
     put32(base,candidates+4,0xcafebabe);sub_82196F20(c,base);
     assert(c.r3.u32==1&&get32(base,candidates)==id&&get32(base,candidates+4)==0xcafebabe);
     put32(base,picker+4,4);for(unsigned slot=0;slot<8;++slot)put32(base,picker+28+slot*4,0xffffffff);
     c=context(mode);c.r30.u64=mode;c.r31.u64=3;c.r29.u64=picker;c.r24.u64=display;c.r25.u64=2;
     visible_battle_picker(c,base);assert(c.r31.u32==1&&get32(base,display+12)==id);
     c=context(mode);c.r30.u64=mode;c.r31.u64=3;c.r29.u64=picker;c.r24.u64=display;c.r25.u64=1;
     visible_battle_picker(c,base);assert(c.r31.u32==0); // General cannot appear as lieutenant.
     put32(base,picker+28,id);
     c=context(mode);c.r30.u64=mode;c.r31.u64=3;c.r29.u64=picker;c.r24.u64=display;c.r25.u64=2;
     visible_battle_picker(c,base);assert(c.r31.u32==0); // No duplicate battle assignment.
     put32(base,picker+28,0xffffffff);
     base[ptr+82]=5;c=context(mode);c.r4.u64=3;c.r5.u64=4;c.r6.u64=candidates;sub_82196F20(c,base);assert(c.r3.u32==0);base[ptr+82]=3;
     base[ptr+83]=5;connected_fiefs=false;c=context(mode);c.r4.u64=3;c.r5.u64=4;c.r6.u64=candidates;sub_82196F20(c,base);assert(c.r3.u32==0);base[ptr+83]=4;
   }
   // Selection confirmation and troop-cost calculation read the real extra ID.
   put32(base,picker,0);put32(base,picker+16,0);put32(base,picker+28,id);
   auto c=context(0);sub_821927D8(c,base);assert(get32(base,picker+16)==200);
   c=context(0);sub_82192190(c,base);assert(c.r3.u32==1);
   c=context(0);c.r4.u64=0;c.r5.u64=id;sub_8217D8A0(c,base);
   assert(assigned_unit==(id==416?595:596)&&assigned_troops==2000);
   assigned_unit=0;put32(base,0x70000,3);
   c=context(0);c.r4.u64=1;c.r5.u64=0x70000;c.r6.u64=1;c.r7.u64=2000;c.r8.u64=0;
   sub_8219A380(c,base);assert(assigned_unit==(id==416?595:596));

 }
 for(unsigned id:{416u,417u}) {auto p=ExtraRecord(id);base[p+80]=2;base[p+81]=0;base[p+82]=25;base[p+83]=25;}

 // The native role sorter must read actual private roles alongside stock rows.
 auto saved_role=base[native_pool+81];base[native_pool+81]=2;
 base[gracia+81]=3;base[yoshimoto+81]=2;
 put32(base,candidates,0);put32(base,candidates+4,416);put32(base,candidates+8,417);
 auto sort=context(0);sort.r4.u64=candidates;sort.r5.u64=3;sub_82165080(sort,base);
 assert(get32(base,candidates)==416);base[native_pool+81]=saved_role;
 // An entirely full native result buffer cannot spill into adjacent storage.
 std::vector<uint8_t> saved_stock(base+native_pool,base+native_pool+415*156);
 for(unsigned id=0;id<415;++id){auto ptr=native_pool+id*156;base[ptr+80]=2;base[ptr+81]=2;base[ptr+82]=3;base[ptr+83]=4;}
 for(unsigned id:{416u,417u}){auto ptr=ExtraRecord(id);base[ptr+80]=2;base[ptr+81]=2;base[ptr+82]=3;base[ptr+83]=4;}
 put32(base,candidates+415*4,0xdeadbeef);
 auto full=context(0);full.r4.u64=3;full.r5.u64=4;full.r6.u64=candidates;sub_82196F20(full,base);
 assert(full.r3.u32==415&&get32(base,candidates+415*4)==0xdeadbeef);
 auto count_only=context(0);count_only.r4.u64=3;count_only.r5.u64=4;count_only.r6.u64=0;sub_82196F20(count_only,base);assert(count_only.r3.u32==417);
 std::memcpy(base+native_pool,saved_stock.data(),saved_stock.size());
 for(unsigned id:{416u,417u}) {auto p=ExtraRecord(id);base[p+80]=2;base[p+81]=0;base[p+82]=25;base[p+83]=25;}
 // All six are classified as general-only and cannot be assigned lieutenant.
 for(unsigned id:{92u,93u,104u,105u,169u,221u})assert(!sw2e_xl_general_only(id));
 for(unsigned id:{26u,27u,157u,209u,416u,417u}) {
   auto ptr=id<415?native_pool+id*156:ExtraRecord(id);
   base[ptr+81]=2;
   PPCRegister r{};r.u64=id;PPCCRRegister cc{true,false,false};
   sw2e_xl_lieutenant_exclude(cc,r);assert(cc.gt&&!cc.lt);
   r.u64=id-28;cc={true,false,false};sw2e_xl_lieutenant_biased(cc,r);assert(cc.gt&&!cc.lt);
   auto c=context(id);sub_821627B0(c,base);assert(c.r3.u32==1);
   c=context(id);c.r4.u64=1;sub_82165BF8(c,base);assert(base[ptr+81]==2);
 }
 // Each additional officer alone must pass actual Defend/Invade availability
 // loops. Inactive, wrong clan/post, low troops and lieutenant exclusions stay.
 for(unsigned id:{416u,417u}) {
   for(unsigned other:{416u,417u}) {auto p=ExtraRecord(other);base[p+80]=0;}
   auto ptr=ExtraRecord(id);base[ptr+80]=2;base[ptr+81]=2;base[ptr+82]=3;base[ptr+83]=4;put16(base,ptr+74,2000);
   for(unsigned pc:{0x821D6740u,0x821D68E0u,0x821D6998u,0x821D6A80u}) {
     auto run=[&](unsigned minimum){auto c=context(2);c.r4.u64=3;c.r5.u64=minimum;
       c.r6.u64=c.r7.u64=c.r8.u64=c.r9.u64=415;
       if(pc==0x821D6740u){c.r3.u64=4;c.r4.u64=minimum;sub_821D6740(c,base);}
       if(pc==0x821D68E0u)sub_821D68E0(c,base);
       if(pc==0x821D6998u)sub_821D6998(c,base);
       if(pc==0x821D6A80u)sub_821D6A80(c,base);
       return c.r3.u32;};
     assert(run(2000)==1);assert(run(2001)==0);
     base[ptr+80]=3;assert(run(1)==0);base[ptr+80]=2;
     base[ptr+82]=5;assert(run(1)==0);base[ptr+82]=3;
     base[ptr+81]=1;assert(run(1)==0);base[ptr+81]=2;
     if(pc==0x821D6740u){base[ptr+83]=5;assert(run(1)==0);base[ptr+83]=4;}
   }
   auto c=context(4);c.r4.u64=1;sub_821D6810(c,base);assert(c.r3.u32==0);
 }
 // Restore default rows for the remaining fixtures.
 for(unsigned id:{416u,417u}){auto p=ExtraRecord(id);base[p+80]=2;base[p+81]=0;base[p+82]=25;base[p+83]=25;}
 // Actual home-fief setters must work by both ID and private record pointer.
 // Previously the pointer utility used the stock pool base and rejected extras.
 for(unsigned id:{4u,414u,416u,417u}) {
  auto ptr=id<415?native_pool+id*156:ExtraRecord(id);
  for(unsigned fief:{0u,12u,23u,24u,25u}) {
   auto assign=context(id);assign.r4.u64=fief;sub_82163998(assign,base);
   assert(base[ptr+83]==fief);
   assign=context(ptr);assign.r4.u64=fief;sub_82163918(assign,base);
   assert(base[ptr+83]==fief);
  }
  for(unsigned bad:{26u,0xffffffffu}) {
   auto assign=context(ptr);assign.r4.u64=bad;sub_82163918(assign,base);
   assert(base[ptr+83]==25);
  }
 }
 for(unsigned id:{415u,416u,417u,418u}) {
  const unsigned ptr=native_pool+id*156;base[ptr+83]=99;
  auto assign=context(ptr);assign.r4.u64=12;sub_82163918(assign,base);
  assert(base[ptr+83]==99); // Reject sentinel and out-of-pool aliases.
 }
 // The campaign's real assignment call must set role, clan AND home territory.
 for(unsigned id:{416u,417u})for(unsigned fief:{0u,12u,23u}) {
  const auto ptr=ExtraRecord(id);base[ptr+81]=0;base[ptr+82]=25;base[ptr+83]=25;
  auto assign=context(id);assign.r4.u64=3;assign.r5.u64=fief;assign.r6.u64=3;
  sub_82166630(assign,base);
  assert(base[ptr+81]==3&&base[ptr+82]==3&&base[ptr+83]==fief);
 }
 sorted_queries=0;
 // Station and faction queries execute their real native predicates, so a
 // ruling officer counts as a stationed general and can enter scene casting.
 for(unsigned predicate:{0x821669D0u,0x82166CD8u,0x82166E30u,0x82166C20u}) {
  base[gracia+80]=base[yoshimoto+80]=2;
  base[gracia+81]=base[yoshimoto+81]=3;
  base[gracia+82]=base[yoshimoto+82]=3;
  base[gracia+83]=base[yoshimoto+83]=0;
  const bool fief=predicate==0x821669D0||predicate==0x82166C20;
  auto query=context(0);query.r4.u64=predicate;query.r5.u64=fief?0:3;query.r7.u64=1;
  sub_821668E8(query,base);assert(query.r3.u32==2);
  sub_821617C8(query,base);assert(query.r3.u32==0x825BF330);
  assert(get32(base,query.r3.u32)==416&&get32(base,query.r3.u32+4)==417);
  base[yoshimoto+(fief?83:82)]=4;
  query=context(0);query.r4.u64=predicate;query.r5.u64=fief?0:3;
  sub_821668E8(query,base);assert(query.r3.u32==1);
 }
 assert(sorted_queries==4);
 base[gracia+83]=0;put32(base,0x825BF330,0x12345678);
 auto offset_query=context(1);offset_query.r4.u64=0x82166C20;offset_query.r5.u64=0;
 sub_821668E8(offset_query,base);assert(offset_query.r3.u32==1);
 assert(get32(base,0x825BF330)==0x12345678&&get32(base,0x825BF334)==416);
 for(unsigned slot:{0u,1u,4u})for(unsigned id:{416u,417u}) {
  auto speaker=context(slot);speaker.r4.u64=id;sub_821E4EB0(speaker,base);
  assert(get32(base,0x8274A090+4*slot)==id);
 }
 assert(get16(base,gracia+74)==2000&&get16(base,yoshimoto+74)==2000);
 for(unsigned id:{4u,416u,417u}) {
  auto selected=context(id);sub_822206A8(selected,base);
  selected=context(415);sub_822206A8(selected,base);assert(selected.r3.u32==id);
 }
 // Real native confirmation writes the chosen ID into the actual seven-slot
 // destination and updates eligibility; testing display guards alone missed it.
 const uint32_t selector=0x82900000u-18604u,choices=0x380000;
 const uint32_t flags=TerritoryStorage();
 for(unsigned slot:{0u,1u,2u,3u})for(unsigned officer:{416u,417u}) {
  put32(base,kTerritoryState+9024+4*slot,415);
  base[mapped(kTerritoryState+148)]=slot;base[mapped(kTerritoryState+150)]=1;
  put32(base,kTerritoryState+7220,2);base[flags+officer]=1;
  put16(base,selector+36,0);put32(base,selector+44,choices);put32(base,choices,officer);
  auto confirm=context(0);sub_82226A20(confirm,base);
  assert(get32(base,kTerritoryState+9024+4*slot)==officer);
  assert(base[mapped(kTerritoryState+150)]==0);
  if(slot){assert(base[flags+officer]==0);assert(get32(base,kTerritoryState+7220)==1);}
 }
 // Real native player setter must retain IDs AND refresh the displayed name.
 for(unsigned id:{416u,417u}) {
  auto c=context(id);sub_8219EDE0(c,base);c=context(0);sub_8219D9C8(c,base);assert(c.r3.u32==id);
  assert(!std::strcmp(reinterpret_cast<char*>(base+mapped(0x82670000u-23192u+0x25307u)),id==416?"Gracia":"Yoshimoto Imagawa"));
  c=context(id);sub_8219EE70(c,base);c=context(id);c.r4.u64=2;sub_8219EE98(c,base);
 }
 // Real clan validity/allocation: extra rulers occupy slots; sentinel415 doesn't.
 for(unsigned i=0;i<26;++i)put16(base,0x20000+i*120,415);
 put16(base,0x20000,416);put16(base,0x20000+120,417);put16(base,0x20000+240,4);
 for(unsigned clan:{0u,1u,2u,3u,25u,0xffffffffu}) {
  auto c=context(clan);sub_82169330(c,base);assert(c.r3.u32==(clan<3));
 }
 auto c=context(0);sub_8216A060(c,base);assert(c.r3.u32==3);
 // Ruler's home fief must resolve through the actual added record.
 base[gracia+83]=22;base[yoshimoto+83]=23;
 put16(base,0x20000+4*120,417);base[mapped(0x82670000u-23192u+0x252c4u)]=4;
 c=context(0);sub_8219EF80(c,base);assert(c.r3.u32==23);
 // Capture -> scenario reset -> restoration retains complete separate rows.
 base[gracia+81]=2;base[gracia+82]=4;base[gracia+89]=101;
 base[yoshimoto+81]=3;base[yoshimoto+82]=4;base[yoshimoto+89]=177;
 Record g{},y{};std::memcpy(g.data(),base+gracia,156);std::memcpy(y.data(),base+yoshimoto,156);
 c=context(0);sub_8222B8B8(c,base);assert(c.r3.u32==0xfeed);
 assert(!std::memcmp(g.data(),base+gracia,156)&&!std::memcmp(y.data(),base+yoshimoto,156));
 PPCRegister unrelated{},id{};unrelated.u64=0xbeef;id.u64=416;
 sw2e_extra_campaign_source(unrelated,id);assert(unrelated.u32==gracia);
 id.u64=4;unrelated.u64=0xbeef;sw2e_extra_campaign_source(unrelated,id);assert(unrelated.u32==0xbeef);
 PPCRegister count{},clan{};count.u64=3;clan.u64=4;
 sw2e_extra_campaign_population(count,clan);assert(count.u32==5&&get16(base,gracia+72)==1&&get16(base,yoshimoto+72)==1);
 // Execute the real menu-portrait caller with the real private portrait loader.
 for(unsigned side:{0u,1u})for(unsigned unit:{4u,595u,596u})for(bool actual:{false,true}) {
  strategy_identity_probe=actual;
  PPCRegister atlas{},first{},second{},speaker{},which{};
  atlas.u64=0xdef;first.u64=3;second.u64=7;speaker.u64=unit;which.u64=side;
  sw2e_xl_strategy_portrait(atlas,first,second,speaker,which);
  const bool changed=actual&&(unit==595||unit==596);
  assert(atlas.u32==(changed?StrategyPortraits():0xdef));
  assert(first.u32==(changed?(unit==595?2:3):3));
  assert(second.u32==(changed?(unit==595?2:3):7));
 }
 strategy_identity_probe=false;
 for(unsigned officer:{4u,415u,416u,417u}) {
  c=context(0x1000);c.r4.u64=120;c.r5.u64=106;c.r6.u64=0;c.r7.u64=0;c.r8.u64=1;c.r9.u64=officer;
  sub_822D0258(c,base);
  assert(portrait_x==0x1000&&portrait_y==120);
  assert(portrait_tile==(officer==416?8u:officer==417?12u:0u));
  assert(portrait_atlas==((officer==416||officer==417)?Portraits():0xdef));
  c=context(0xdef);c.r31.u64=officer;c.r29.u64=0;
  portrait_window_822F8AE8(c,base);
  assert(portrait_x==376&&portrait_y==216);
  assert(portrait_tile==(officer==416?8u:officer==417?12u:0u));
  assert(portrait_atlas==((officer==416||officer==417)?Portraits():0xdef));
  c=context(0xdef);c.r26.u64=officer;c.r31.u64=0;c.r24.u64=128;c.r27.u64=88;
  portrait_window_822F8E40(c,base);
  assert(portrait_x==128&&portrait_y==88);
  assert(portrait_tile==(officer==416?8u:officer==417?12u:0u));
  assert(portrait_atlas==((officer==416||officer==417)?Portraits():0xdef));
 }
 GUARD_MATRIX
 sw2e_gracia_slot=false;
 for(unsigned id:{26u,27u,157u,209u,416u,417u}){PPCRegister r{};r.u64=id;PPCCRRegister cc{false,false,true};sw2e_xl_general_class(cc,r);assert(!cc.lt&&cc.gt);}
 for(unsigned id:{414u,415u,416u,417u,418u}){PPCRegister r{};r.u64=id;sw2e_extra_battle_cursor(r);assert(r.u32==id);PPCCRRegister cc{false,false,true};sw2e_extra_battle_continue(cc,r);assert(!cc.lt&&cc.gt);}
 c=context(417);sub_8219EDE0(c,base);c=context(0);sub_8219D9C8(c,base);assert(c.r3.u32==417); // Existing value unchanged on rejection.
 c=context(0);sub_82169330(c,base);assert(c.r3.u32==0);
 c=context(0);sub_8216A060(c,base);assert(c.r3.u32==0);
 std::cout<<"PASS: actual pre-battle rally selector/cache and unit595/596 resolution (old Sanada fallback reproduced); normal campaign OK callback + bulk roster copy + ID/unit/troop transfer, automatic defenders and actual player cache; actual post-OK campaign transitions and battle dispatch; native battle-slot unit roundtrip; actual visible Invade/Defend candidate loop, duplicate/role filter, selection confirmation and troop cost; 415-result capacity protection; actual native battle availability and exclusions for both extra officers; six generals-only classifications/lieutenant rejection; separate strategy bust atlas; home-fief setters by ID/pointer with invalid-input isolation; actual campaign role/clan/fief assignment; native confirmation (8 cases), transfer at both copy sites, player/name setters, clan validity/non-reuse, active population, all three portrait paths and audited guards.\n";
}
'''
matrix=[]
for h in json.loads((ROOT/'tools/offline-xex/gracia/campaign-menu-hook-audit.json').read_text()):
 matrix.append('for(unsigned id:{0u,414u,415u,416u,417u,418u,0xffffffffu}){PPCRegister reg{};reg.u64=id;PPCCRRegister cr{false,false,true};'+f'sw2e_extra_campaign_id_{h["address"]:08X}(cr,reg);'+'assert(cr.lt==(id==416||id==417));assert(reg.u32==id);}')
(OUT/'campaign-menu-regression.cpp').write_text(prefix+stubs+production+portrait+'\n'+'\n'.join(native+portrait_windows)+fixture.replace('GUARD_MATRIX','\n'.join(matrix)))
for name in ['gracia','yoshimoto']:
 target=OUT/'mods'/name;target.mkdir(parents=True,exist_ok=True)
 shutil.copy2(ROOT/f'empires-gracia-test/runtime/mods/{name}/default-officer.bin',target/'default-officer.bin')
target=OUT/'mods/xl-roster';target.mkdir(parents=True,exist_ok=True)
for name in ['portraits.tl','portrait-plate-ids.bin','strategy-portraits.tl']:shutil.copy2(ROOT/f'empires-gracia-test/runtime/mods/xl-roster/{name}',target/name)
shutil.copy2(ROOT/'empires-xl/runtime/mods/xl-roster/strategy-portraits-xl.tl',target/'strategy-portraits-xl.tl')
print(OUT/'campaign-menu-regression.cpp')
