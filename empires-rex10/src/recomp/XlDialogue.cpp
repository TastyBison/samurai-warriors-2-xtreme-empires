#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/XlDialogue.h"
#include "recomp/XlExtended.h"
#include "recomp/AdditionalOfficerSlots.h"
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <array>
#include <fstream>
#include <vector>
#include <cstring>
namespace sw2e::hooks {bool GuestRangeIsCommitted(uint8_t*,uint32_t,size_t,bool);}
namespace {
uint32_t Word(const uint8_t* p){return uint32_t(p[0])<<24|uint32_t(p[1])<<16|uint32_t(p[2])<<8|p[3];}
struct Dialogue {uint32_t data{},size{},first{},count{};std::array<int32_t,3576> native_slots{};};
const Dialogue& Data(){
 static const Dialogue result=[] {
  Dialogue d;std::ifstream f("mods/xl-roster/dialogue.bin",std::ios::binary|std::ios::ate);
  if(!f || f.tellg()<std::streampos(1120) || f.tellg()>std::streampos(131072)) return d;
  std::vector<uint8_t> b(size_t(f.tellg()));f.seekg(0);if(!f.read(reinterpret_cast<char*>(b.data()),b.size()))return d;
  const unsigned characters=sw2e::officers::YoshimotoEnabled()?4:3;
  const unsigned header=16+characters*92*4;
  if(b.size()<header||std::memcmp(b.data(),"XLDG",4)||Word(b.data()+4)!=1||Word(b.data()+8)!=characters||Word(b.data()+12)!=92)return d;
  for(unsigned i=0;i<characters*92;++i){auto at=Word(b.data()+16+4*i);if(at<header||at>=b.size()||!std::memchr(b.data()+at,0,b.size()-at))return d;}
  std::array<uint8_t,16> v{};std::ifstream voices("mods/xl-roster/dialogue-voices.bin",std::ios::binary);
  if(!voices.read(reinterpret_cast<char*>(v.data()),v.size())||std::memcmp(v.data(),"XLDV",4)||Word(v.data()+4)!=1)return d;
  const uint32_t first=Word(v.data()+8),count=Word(v.data()+12);
  if(first!=7384||!count||count>512)return d;
  std::array<uint8_t,12+3576*4> slots{};std::ifstream original("mods/xl-roster/native-comment-slots.bin",std::ios::binary);
  if(!original.read(reinterpret_cast<char*>(slots.data()),slots.size())||std::memcmp(slots.data(),"XLNS",4)||Word(slots.data()+4)!=1||Word(slots.data()+8)!=3576)return d;
  for(unsigned i=0;i<3576;++i){d.native_slots[i]=int32_t(Word(slots.data()+12+4*i));if(d.native_slots[i]<-1||d.native_slots[i]>=92)return Dialogue{};}
  auto* memory=REX_KERNEL_MEMORY();auto address=memory->SystemHeapAlloc(b.size());if(!address)return d;
  std::memcpy(memory->virtual_membase()+address,b.data(),b.size());
  d.data=address;d.size=uint32_t(b.size());d.first=first;d.count=count;
  REXLOG_WARN("SM2 XL dialogue: private character tables, {} recordings, first cue={}",count,first);
  return d;
 }();return result;
}
int CharacterId(uint32_t id,uint8_t* base){
 switch(id){case 596:return sw2e::officers::YoshimotoEnabled()?3:-1;case 221:return 0;case 169:return 1;case 595:return sw2e::officers::GraciaEnabled()?2:-1;default:break;}
 if(id==590||id==591){
  // Native8233A1C0/82339FE8: player template -> force slot -> officer.
  // The template can retain a generic body even after our actor constructor
  // selects Gracia. Resolve identity from the actual selected officer first.
  const uint32_t force=0x82900CA8;
  const uint32_t slot=REX_LOAD_U8(force+96+id-590);
  if(slot<8){
   const uint32_t officer=REX_LOAD_U16(force+slot*2);
   if(officer==417&&sw2e::officers::YoshimotoEnabled())return 3;
   if(officer==416&&sw2e::officers::GraciaEnabled())return 2;
   const uint32_t pool=REX_LOAD_U32(0x825D20A4);
   if(officer<415&&pool){
    const uint32_t unit=REX_LOAD_U16(pool+officer*156);
    if(unit==221)return 0;if(unit==169)return 1;
    // Existing named officers, including Kojirō/Katsuie, remain native.
    if(unit!=594)return -1;
   }
  }
  const uint32_t units=REX_LOAD_U32(0x827A6B80);
  if(units){
   const uint32_t unit=units+id*44;
   auto body=REX_LOAD_U8(unit+6),motion=REX_LOAD_U8(unit+7);
   if(body==66&&motion==112)return 0;if(body==67&&motion==113)return 1;
   if(body==69&&motion==115&&sw2e::officers::YoshimotoEnabled())return 3;
   if(body==68&&motion==114&&sw2e::officers::GraciaEnabled())return 2;
  }
 }
 return -1;
}
int Character(uint32_t unit,uint8_t* base){
 const uint32_t units=REX_LOAD_U32(0x827A6B80);
 if(!units||unit<units||(unit-units)%44||(unit-units)/44>=(sw2e::officers::YoshimotoEnabled()?597u:596u))return -1;
 return CharacterId((unit-units)/44,base);
}
uint32_t CallerUnit(const PPCContext& ctx,uint8_t* base){
 // Audited unitbase-pointer locals at the six native shared-comment callers.
 uint32_t offset{};
 switch(uint32_t(ctx.lr)){
 case 0x8225FAA0:offset=88;break;case 0x82261CF0:offset=116;break;
 case 0x822607DC:offset=1232;break;case 0x82261130:offset=88;break;
 case 0x822616E4:offset=96;break;case 0x8226136C:offset=92;break;
 default:return 0;
 }
 auto address=ctx.r1.u32+offset;
 return sw2e::hooks::GuestRangeIsCommitted(base,address,4,false)?REX_LOAD_U32(address):0;
}
}
namespace sw2e::dialogue {
bool HasReplacement(uint32_t unit,uint8_t* base){return sw2e::xl::Extended()&&CharacterId(unit,base)>=0;}
bool PrepareMessage(uint32_t record,uint8_t* base){
 if(!sw2e::xl::Extended()||!record||!sw2e::hooks::GuestRangeIsCommitted(base,record,288,true))return false;
 const uint32_t unit=REX_LOAD_U32(record+276),cue=REX_LOAD_U32(record+272);
 const int character=CharacterId(unit,base);const auto& d=Data();
 static uint32_t misses{};
 if(character<0||!d.data||cue>=3576){
  if(sw2e::officers::GraciaEnabled()&&cue<3576&&misses++<24)REXLOG_WARN("SM2 XL dialogue route: unit={} body={} cue={} character={} player_slots={}/{} selected={}/{}",unit,REX_LOAD_U32(record+284),cue,character,REX_LOAD_U8(0x82900CA8+96),REX_LOAD_U8(0x82900CA8+97),REX_LOAD_U16(0x82900CA8),REX_LOAD_U16(0x82900CA8+2));
  return false;
 }
 const int slot=d.native_slots[cue];
 if(slot<0)return false;
 const uint32_t raw=d.data+REX_LOAD_U32(d.data+16+4*(character*92+slot));
 const char* text=reinterpret_cast<const char*>(base+raw)+2;
 const char* tag=std::strrchr(text,'@');const size_t length=tag?size_t(tag-text):std::strlen(text);
 if(length>=256)return false;
 uint32_t voice=0xffffffff;
 if(tag){voice=0;for(const char* digit=tag+1;*digit;++digit){if(*digit<'0'||*digit>'9')return false;voice=voice*10+uint32_t(*digit-'0');}if(!voice)return false;--voice;if(voice<d.first||voice-d.first>=d.count)return false;}
 //8225EAB0 returns record+8;264/268 are existing panel controls. Preserve them.
 std::memcpy(base+record+8,text,length);base[record+8+length]=0;
 REX_STORE_U32(record+272,voice);REX_STORE_U32(record+284,66+character);
 static uint32_t traces{};if(traces++<32)REXLOG_WARN("SM2 XL dialogue message: unit={} character={} source_cue={} slot={} voice={}",unit,character,cue,slot,voice);
 return true;
}
bool IsPrivateVoice(uint32_t cue){if(!sw2e::xl::Extended())return false;const auto& d=Data();return d.data&&cue>=d.first&&cue-d.first<d.count;}
}
extern "C" REX_FUNC(sub_8225EBA0){
 if(sw2e::xl::Extended()&&ctx.r5.u32<92){
  const int character=Character(CallerUnit(ctx,base),base);const auto& d=Data();
  if(character>=0&&d.data){static uint32_t traces{};if(traces++<24)REXLOG_WARN("SM2 XL dialogue row: caller={:#x} character={} slot={}",uint32_t(ctx.lr),character,ctx.r5.u32);ctx.r3.u64=d.data+REX_LOAD_U32(d.data+16+4*(character*92+ctx.r5.u32));return;}
 }
 __imp__sub_8225EBA0(ctx,base);
}
// Native preload82275B6C and playback82275AEC independently check3576.
void sw2e_xl_dialogue_voice_limit(PPCCRRegister& condition,PPCRegister& cue){
 if(sw2e::dialogue::IsPrivateVoice(cue.u32)){condition.lt=true;condition.gt=false;condition.eq=false;}
}

// At most eight rows per launch, only on a native matched-voice playback call.
extern "C" REX_FUNC(sub_82274FA8) {
  const uint32_t descriptor=ctx.r3.u32;
  static uint32_t traces{};
  if(descriptor>=409 && sw2e::dialogue::IsPrivateVoice(descriptor-409) && traces++<8) {
    const uint32_t table=REX_LOAD_U32(0x82848f78+8);
    const uint32_t count=table?REX_LOAD_U32(table):0;
    const uint32_t row=table+8+descriptor*20;
    REXLOG_WARN("SM2 XL matched voice playback: cue={} descriptor={} count={} sector={} sectors={}",
      descriptor-409,descriptor,count,descriptor<count?REX_LOAD_U32(row+4):0,
      descriptor<count?REX_LOAD_U32(row+8):0);
  }
  __imp__sub_82274FA8(ctx,base);
}
