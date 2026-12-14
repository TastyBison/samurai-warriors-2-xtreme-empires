#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlExtended.h"
#include "recomp/NewOfficerWeapons.h"
#include "recomp/AdditionalOfficerSlots.h"
#include <array>
#include <cstring>
#include <fstream>
#include <vector>

namespace {
constexpr uint32_t first=160;
uint32_t Count(){return sw2e::officers::YoshimotoEnabled()?24:sw2e::officers::GraciaEnabled()?20:16;}
uint32_t Characters(){return Count()/4;}
constexpr std::array<uint32_t,6> item_officers{221,169,104,105,595,596},categories{0,2,0,0,2,0};
thread_local bool probe_active=false;
thread_local uint32_t preload_texture=0;
bool Private(uint32_t id) {return id>=first && id<first+Count() && sw2e::xl::Extended();}
struct Inventory {uint32_t records{},saved{},defaults{},names{},attack{},pictures{};};
bool ValidRecord(const uint8_t* bytes,uint32_t index) {
  if(bytes[0]!=first+index && bytes[0]!=127) return false;
  if(bytes[1]>4 || bytes[18]!=2*(index%4+1)) return false;
  for(uint32_t j=0;j<8;++j) if(bytes[2+j]>10 || bytes[10+j]>99) return false;
  return true;
}
Inventory& Items() {
  static Inventory result=[] {
    Inventory out;std::vector<uint8_t> data(8+Count()*96);
    std::ifstream source("mods/xl-roster/weapon-items.bin",std::ios::binary);
    if(!source.read(reinterpret_cast<char*>(data.data()),data.size()) ||
       std::memcmp(data.data(),"XLWI",4) || data[7]!=Count()) return out;
    auto* memory=REX_KERNEL_MEMORY();auto* base=memory->virtual_membase();
    const uint32_t allocation=memory->SystemHeapAlloc(5120);if(!allocation) return out;
    std::memset(base+allocation,0,5120);
    out.names=allocation;out.attack=allocation+1024;out.defaults=allocation+1280;
    out.records=allocation+1792;out.saved=allocation+2304;
    std::memcpy(base+out.names,base+0x8203F9D8,121*4);
    std::memcpy(base+out.attack,base+0x82029F98,121);
    for(uint32_t i=0;i<Count();++i) {
      const auto* row=data.data()+8+i*96;const uint32_t name=allocation+2816+i*64;
      std::memcpy(base+name,row+32,64);REX_STORE_U32(out.names+(first+i)*4,name);
      base[out.attack+first+i]=row[11];
      std::memcpy(base+out.defaults+i*20,row+12,20);
      std::memcpy(base+out.saved+i*20,row+12,20);
      if(i%4) base[out.saved+i*20]=127;
    }
    std::ifstream existing("mods/xl-roster/weapon-progress.bin",std::ios::binary|std::ios::ate);
    if(existing && (existing.tellg()==std::streampos(328) || existing.tellg()==std::streampos(408) || existing.tellg()==std::streampos(488))) {
      std::vector<uint8_t> progress(static_cast<size_t>(existing.tellg()));existing.seekg(0);
      existing.read(reinterpret_cast<char*>(progress.data()),progress.size());
      const uint32_t rows=(progress.size()-8)/20;
      if(existing && !std::memcmp(progress.data(),"XLWP\0\0\0\1",8) && rows<=Count()) {
        bool valid=true;for(uint32_t i=0;i<rows;++i) valid &= ValidRecord(progress.data()+8+i*20,i);
        if(valid) std::memcpy(base+out.saved,progress.data()+8,rows*20);
      }
    }
    std::memcpy(base+out.records,base+out.saved,Count()*20);
    std::ifstream artwork("mods/xl-roster/weapon-pictures.tl",std::ios::binary|std::ios::ate);
    if(artwork && artwork.tellg()>0 && artwork.tellg()<std::streampos(2000000)) {
      std::vector<uint8_t> bytes(static_cast<size_t>(artwork.tellg()));artwork.seekg(0);
      artwork.read(reinterpret_cast<char*>(bytes.data()),bytes.size());
      if(artwork && bytes.size()>144 && !std::memcmp(bytes.data(),"\0\3\73\131",4) && bytes[7]==Count()) {
        out.pictures=memory->SystemHeapAlloc(static_cast<uint32_t>(bytes.size()));
        if(out.pictures) std::memcpy(base+out.pictures,bytes.data(),bytes.size());
      }
    }
    REXLOG_WARN("SM2 XL inventory:16 separate items160..175; four tiers; blacksmith categories Sword/Special/Sword/Sword");
    return out;
  }();return result;
}
uint32_t Record(uint32_t id,bool saved=false) {
  const auto& items=Items();const uint32_t pool=saved?items.saved:items.records;
  return pool?pool+(id-first)*20:0;
}
void Persist(uint8_t* base) {
  if(probe_active || !Items().saved) return;
  std::ofstream file("mods/xl-roster/weapon-progress.bin",std::ios::binary|std::ios::trunc);
  if(file) {file.write("XLWP\0\0\0\1",8);file.write(reinterpret_cast<const char*>(base+Items().saved),Count()*20);}
  if(!file) REXLOG_ERROR("SM2 XL: could not save private weapon progression");
}
int Character(PPCContext& ctx,uint8_t* base,uint32_t officer) {
  if(!sw2e::xl::Extended() || (officer>=415 && !sw2e::officers::ExtraRecord(officer))) return -1;
  const auto saved=ctx;ctx.r3.u64=officer;sub_821618D8(ctx,base);
  const uint32_t id=ctx.r3.u32;ctx=saved;
  if(const auto* style=sw2e::edit::FindXl(sw2e::edit::CustomMotion(id,base)))
    if(style->item_character<Characters()) return int(style->item_character);
  for(uint32_t i=0;i<Characters();++i) if(id==item_officers[i]) return i;
  return -1;
}
void Unlock(uint32_t tier,uint32_t category,uint8_t* base) {
  if(tier<1 || tier>2 || category>2 || !Items().records) return;
  bool changed=false;
  for(uint32_t c=0;c<Characters();++c) if(categories[c]==category) {
    const uint32_t id=first+c*4+tier,row=Record(id),saved=Record(id,true);
    changed |= REX_LOAD_U8(saved)!=id;REX_STORE_U8(row,id);REX_STORE_U8(saved,id);
  }
  if(changed) Persist(base);
}
void SyncBlacksmith(PPCContext& ctx,uint8_t* base,uint32_t c) {
  if(probe_active) return;
  const auto saved=ctx;sub_8219DA38(ctx,base);
  if(ctx.r3.u32) {
    ctx=saved;sub_8219DDD8(ctx,base);ctx.r4.u64=categories[c];sub_82167E10(ctx,base);
    const uint32_t level=ctx.r3.u32;
    for(uint32_t tier=1;tier<=2 && tier<level;++tier) Unlock(tier,categories[c],base);
  }
  ctx=saved;
}
}
void sw2e_xl_weapon_valid(PPCCRRegister& condition,PPCRegister& id) {
  if(Private(id.u32)) {condition.lt=true;condition.eq=false;condition.gt=false;}
}
void sw2e_xl_weapon_preload_index(PPCRegister& id) {
  preload_texture=0;
  if(!Private(id.u32) || !Items().pictures) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  const uint32_t index=id.u32-first;
  preload_texture=Items().pictures+REX_LOAD_U32(Items().pictures+16+index*8)*16;
  // Native lookup stays within its original121-picture temporary bundle.
  // Replace only the final copy source, before the fixed-size cache copy.
  id.u64=0;
}
void sw2e_xl_weapon_preload_source(PPCRegister& pointer) {
  if(preload_texture) pointer.u64=preload_texture;
  preload_texture=0;
}
void sw2e_xl_weapon_names(PPCRegister& pointer) {
  if(sw2e::xl::Extended() && pointer.u32==0x8203F9D8 && Items().names) pointer.u64=Items().names;
}
void sw2e_xl_weapon_attack(PPCRegister& pointer) {
  if(sw2e::xl::Extended() && pointer.u32==0x82029F98 && Items().attack) pointer.u64=Items().attack;
}
void sw2e_xl_fourth_item(PPCRegister& category,PPCRegister& item,PPCRegister& menu,PPCRegister& player) {
  if(!sw2e::xl::Extended() || player.u32>1) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  const uint32_t row=menu.u32+4104+player.u32*82,index=REX_LOAD_U8(row+81);
  if(index>=4) return;
  const uint32_t id=REX_LOAD_U8(row+index*20);
  if(Private(id)) {category.u64=id/4;item.u64=id|3;}
}
extern "C" REX_FUNC(sub_821636E0) {
  const int c=Character(ctx,base,ctx.r3.u32);
  if(c>=0) {ctx.r3.u64=40+c;return;}__imp__sub_821636E0(ctx,base);
}
extern "C" REX_FUNC(sub_82177410) {
  if(sw2e::xl::Extended() && ctx.r3.u32>=40 && ctx.r3.u32<40+Characters()) {ctx.r3.u64=categories[ctx.r3.u32-40];return;}
  __imp__sub_82177410(ctx,base);
}
extern "C" REX_FUNC(sub_82177438) {
  if(Private(ctx.r3.u32)) {ctx.r3.u64=categories[(ctx.r3.u32-first)/4];return;}__imp__sub_82177438(ctx,base);
}
extern "C" REX_FUNC(sub_8219E530) {
  const int c=Character(ctx,base,ctx.r3.u32);
  if(c>=0 && ctx.r4.u32<4) {const uint32_t tier=ctx.r4.u32;SyncBlacksmith(ctx,base,c);ctx.r3.u64=first+c*4+tier;return;}
  __imp__sub_8219E530(ctx,base);
}
#define PRIVATE_RETURN(fn,expression) \
extern "C" REX_FUNC(fn) { \
  if(Private(ctx.r3.u32) && Items().records) {ctx.r3.u64=(expression);return;} \
  __imp__##fn(ctx,base); \
}
PRIVATE_RETURN(sub_821616F0,ctx.r3.u32/4)
PRIVATE_RETURN(sub_82161728,(ctx.r3.u32-first)%4)
PRIVATE_RETURN(sub_8219E410,Record(ctx.r3.u32))
PRIVATE_RETURN(sub_8219E4E0,REX_LOAD_U8(Record(ctx.r3.u32))!=127)
PRIVATE_RETURN(sub_821A4A50,REX_LOAD_U8(Record(ctx.r3.u32,true))!=127)
PRIVATE_RETURN(sub_821A0740,REX_LOAD_U8(Record(ctx.r3.u32,true)))
PRIVATE_RETURN(sub_821A0820,REX_LOAD_U8(Record(ctx.r3.u32,true)+1))
#undef PRIVATE_RETURN
extern "C" REX_FUNC(sub_8219E488) {
  if(Private(ctx.r3.u32) && Items().records) {const uint32_t id=ctx.r3.u32;REX_STORE_U8(Record(id),ctx.r4.u32?id:127);return;}
  __imp__sub_8219E488(ctx,base);
}
extern "C" REX_FUNC(sub_821A07A0) {
  if(Private(ctx.r3.u32) && Items().saved) {REX_STORE_U8(Record(ctx.r3.u32,true)+1,ctx.r4.u8);Persist(base);return;}
  __imp__sub_821A07A0(ctx,base);
}
#define PRIVATE_ATTRIBUTE(fn,offset) \
extern "C" REX_FUNC(fn) { \
  if(Private(ctx.r3.u32) && Items().saved && ctx.r4.u32<8) {ctx.r3.u64=REX_LOAD_U8(Record(ctx.r3.u32,true)+offset+ctx.r4.u32);return;} \
  __imp__##fn(ctx,base); \
}
PRIVATE_ATTRIBUTE(sub_821A08D0,2)
PRIVATE_ATTRIBUTE(sub_821A0960,10)
#undef PRIVATE_ATTRIBUTE
extern "C" REX_FUNC(sub_821A09F0) {
  if(Private(ctx.r3.u32) && Items().saved) {ctx.r3.s64=int8_t(REX_LOAD_U8(Record(ctx.r3.u32,true)+19));return;}
  __imp__sub_821A09F0(ctx,base);
}
extern "C" REX_FUNC(sub_821A16B8) {
  if(Private(ctx.r3.u32) && Items().saved) {if(ctx.r4.u32) std::memcpy(base+ctx.r4.u32,base+Record(ctx.r3.u32,true),20);return;}
  __imp__sub_821A16B8(ctx,base);
}
extern "C" REX_FUNC(sub_821A27C8) {
  if(Private(ctx.r3.u32) && Items().records) {const uint32_t id=ctx.r3.u32;std::memcpy(base+Record(id,true),base+Record(id),20);Persist(base);return;}
  __imp__sub_821A27C8(ctx,base);
}
extern "C" REX_FUNC(sub_821A4580) {
  __imp__sub_821A4580(ctx,base);
  if(sw2e::xl::Extended() && Items().records) std::memcpy(base+Items().records,base+Items().saved,Count()*20);
}
extern "C" REX_FUNC(sub_82186740) {
  const uint32_t level=ctx.r3.u32,category=ctx.r4.u32;__imp__sub_82186740(ctx,base);
  if(sw2e::xl::Extended() && (level==2 || level==3)) Unlock(level-1,category,base);
}
extern "C" REX_FUNC(sub_82216458) {
  if(Private(ctx.r3.u32) && Items().records) {const uint32_t id=ctx.r3.u32;std::memcpy(base+Record(id),base+Items().defaults+(id-first)*20,20);return;}
  __imp__sub_82216458(ctx,base);
}
extern "C" REX_FUNC(sub_8219ECA8) {
  if(Private(ctx.r3.u32) && Items().defaults && ctx.r4.u32) {std::memcpy(base+ctx.r4.u32,base+Record(ctx.r3.u32,true),20);return;}
  __imp__sub_8219ECA8(ctx,base);
}
extern "C" REX_FUNC(sub_822A2FC0) {
  const uint32_t id=ctx.r4.u32;
  if(Private(id) && Items().pictures && ctx.r3.u32 && REX_LOAD_U32(ctx.r3.u32)==0x33B59 && REX_LOAD_U32(ctx.r3.u32+4)==121) {
    ctx.r3.u64=Items().pictures;ctx.r4.u64=id-first;
  }
  __imp__sub_822A2FC0(ctx,base);
}
namespace sw2e::xl {
void ProbeWeapons(PPCContext& ctx,uint8_t* base) {
  if(!Extended() || !Items().records) return;
  const auto incoming=ctx;std::array<uint8_t,320> stock{};std::memcpy(stock.data(),base+Items().records,320);
  uint32_t checked=0;
  for(uint32_t id=first;id<first+Count();++id) {
    ctx=incoming;ctx.r3.u64=id;sub_8219E410(ctx,base);if(ctx.r3.u32==Record(id)) ++checked;
    ctx=incoming;ctx.r3.u64=id;sub_82161728(ctx,base);if(ctx.r3.u32==(id-first)%4) ++checked;
    ctx=incoming;ctx.r3.u64=id;sub_82177438(ctx,base);if(ctx.r3.u32==categories[(id-first)/4]) ++checked;
    ctx=incoming;ctx.r3.u64=id;sub_821616F0(ctx,base);if(ctx.r3.u32==id/4) ++checked;
    ctx=incoming;ctx.r3.u64=id;sub_82216458(ctx,base);
    if(!std::memcmp(base+Record(id),base+Items().defaults+(id-first)*20,20)) ++checked;
    PPCRegister names{},attack{};names.u64=0x8203F9D8;attack.u64=0x82029F98;
    sw2e_xl_weapon_names(names);sw2e_xl_weapon_attack(attack);
    if(REX_LOAD_U32(names.u32+id*4) && REX_LOAD_U8(attack.u32+id)>0) ++checked;
  }
  std::memcpy(base+Items().records,stock.data(),320);ctx=incoming;
  if(checked==96) REXLOG_WARN("SM2 XL weapon item probe: PASS 96/96 inventory/tier/category/fourth-stats/name/attack checks");
  else REXLOG_ERROR("SM2 XL weapon item probe: FAIL {}/96",checked);
  // Run the real Equipment-list constructor using isolated officer records.
  // This catches the native >=127 filters that primitive item getters miss.
  constexpr uint32_t pool_global=0x825D20A4;
  const uint32_t old_pool=REX_LOAD_U32(pool_global);
  const uint32_t fixture=REX_KERNEL_MEMORY()->SystemHeapAlloc(416*156+128);
  std::array<uint8_t,320> saved_records{};std::memcpy(saved_records.data(),base+Items().saved,320);
  uint32_t menu_passed=0,blacksmith_passed=0;
  probe_active=true;
  if(fixture) {
    std::memset(base+fixture,0,416*156+128);REX_STORE_U32(pool_global,fixture);
    const uint32_t menu=fixture+416*156;
    for(uint32_t c=0;c<Characters();++c) {
      REX_STORE_U16(fixture+400*156,item_officers[c]);REX_STORE_U8(fixture+400*156+148,3);
      for(uint32_t tier=0;tier<4;++tier) {
        const uint32_t id=first+c*4+tier;REX_STORE_U8(Record(id),id);
      }
      ctx=incoming;ctx.r3.u64=menu;ctx.r4.u64=400;sub_8228D530(ctx,base);
      if(REX_LOAD_U8(menu+80)==4 && REX_LOAD_U8(menu+81)==3) ++menu_passed;
      for(uint32_t tier=0;tier<4;++tier) if(REX_LOAD_U8(menu+tier*20)==first+c*4+tier) ++menu_passed;
      for(uint32_t tier=1;tier<4;++tier) REX_STORE_U8(Record(first+c*4+tier),127);
      ctx=incoming;ctx.r3.u64=menu;ctx.r4.u64=400;sub_8228D530(ctx,base);
      if(REX_LOAD_U8(menu+80)==1 && REX_LOAD_U8(menu+81)==0) ++menu_passed;
    }
    REX_STORE_U32(pool_global,old_pool);
    ctx=incoming;ctx.r3.u64=0;sub_8219E410(ctx,base);
    const uint32_t native_records=ctx.r3.u32;
    std::array<uint8_t,121*20> native_backup{};
    std::memcpy(native_backup.data(),base+native_records,native_backup.size());
    for(uint32_t category=0;category<3;++category) for(uint32_t level=2;level<=3;++level) {
      for(uint32_t i=0;i<Count();++i) {REX_STORE_U8(Items().records+i*20,127);REX_STORE_U8(Items().saved+i*20,127);}
      ctx=incoming;ctx.r3.u64=level;ctx.r4.u64=category;sub_82186740(ctx,base);
      for(uint32_t i=0;i<Count();++i) {
        const bool expected=categories[i/4]==category && i%4==level-1;
        if((REX_LOAD_U8(Items().records+i*20)!=127)==expected &&
           (REX_LOAD_U8(Items().saved+i*20)!=127)==expected) ++blacksmith_passed;
      }
    }
    std::memcpy(base+native_records,native_backup.data(),native_backup.size());
  }
  std::memcpy(base+Items().records,stock.data(),320);
  std::memcpy(base+Items().saved,saved_records.data(),320);probe_active=false;ctx=incoming;
  if(menu_passed==24) REXLOG_WARN("SM2 XL Equipment-list probe: PASS 24/24 native four-tier selection and locked-tier checks");
  else REXLOG_ERROR("SM2 XL Equipment-list probe: FAIL {}/24",menu_passed);
  if(blacksmith_passed==96) REXLOG_WARN("SM2 XL blacksmith probe: PASS 96/96 native Sword/Spear/Special unlock cases");
  else REXLOG_ERROR("SM2 XL blacksmith probe: FAIL {}/96",blacksmith_passed);
  uint32_t preload_passed=0;
  for(uint32_t round=0;round<2;++round) {
    // The title-screen probe has no Equipment archive-request context.
    // Exercise its native fixed-size preview cache allocation/copy/free only.
    for(uint32_t i=0;i<16;++i) {
      ctx=incoming;ctx.r3.u64=16;ctx.r4.u64=65572;sub_8210F1D8(ctx,base);
      const uint32_t cache=ctx.r3.u32;
      if(!cache) break;
      PPCRegister index{},source{};index.u64=first+i;
      sw2e_xl_weapon_preload_index(index);
      source.u64=0;
      sw2e_xl_weapon_preload_source(source);
      const uint32_t expected=Items().pictures+REX_LOAD_U32(Items().pictures+16+i*8)*16;
      if(index.u32==0 && source.u32==expected) ++preload_passed;
      ctx=incoming;ctx.r3.u64=cache;ctx.r4=source;ctx.r5.u64=65572;
      sub_82348058(ctx,base);
      if(!std::memcmp(base+cache,base+expected,65572)) ++preload_passed;
      ctx=incoming;ctx.r3.u64=cache;sub_8210F1E0(ctx,base);
    }
  }
  ctx=incoming;
  if(preload_passed==64) REXLOG_WARN("SM2 XL weapon preview probe: PASS 64/64 native repeated load/copy/free checks");
  else REXLOG_ERROR("SM2 XL weapon preview probe: FAIL {}/64",preload_passed);
  constexpr std::array<uint32_t,4> templates{141,145,133,137};
  uint32_t models_passed=0;
  for(uint32_t c=0;c<2;++c) for(uint32_t tier=0;tier<4;++tier) {
    ctx=incoming;ctx.r3.u64=templates[c]+tier;ctx.r4.u64=1;sub_8215CFF8(ctx,base);
    ctx=incoming;ctx.r3.u64=templates[c]+tier;ctx.r4.u64=uint32_t(-1);ctx.r5.u64=0;
    sub_8215D5B0(ctx,base);if(ctx.r3.u32==1) ++models_passed;
    if(c<2) for(uint32_t form=0;form<2;++form) {
      ctx=incoming;ctx.r3.u64=0;ctx.r4.u64=2;ctx.r5.u64=112+c;
      ctx.r6.u64=form?templates[c]+tier:first+c*4+tier;
      PrepareActor(ctx,base);
      if(ctx.r6.u32==templates[c]+tier) ++models_passed;
    }
  }
  ctx=incoming;
  if(models_passed==24) REXLOG_WARN("SM2 XL tier model probe: PASS 24/24 native Toshiie/Motochika model loads and tier selections");
  else REXLOG_ERROR("SM2 XL tier model probe: FAIL {}/24",models_passed);
}
}
