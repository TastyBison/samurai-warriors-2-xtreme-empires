// Strategy scripts also use 595..603 for fixed speakers. Track the opcode's
// speaker domain so Gracia/Yoshimoto never silence a fixed adviser by collision.
namespace {
thread_local bool strategy_actual[2]{};
thread_local bool strategy_mute{};
thread_local uint32_t strategy_group{};
thread_local int strategy_identity_side{-1};
constexpr uint32_t kStrategyDialogue=0x8274A0B0;
struct StrategyEvent {uint32_t event{},slots{},groups[4]{};};
struct StrategyText {uint32_t count{};std::array<StrategyEvent,64> events{};};
const StrategyText& StrategyTexts() {
  static const StrategyText result=[] {
    StrategyText out;
    std::ifstream file("mods/xl-roster/strategy-dialogue-v2.bin",std::ios::binary|std::ios::ate);
    if(!file) file=std::ifstream("mods/xl-roster/strategy-dialogue.bin",std::ios::binary|std::ios::ate);
    if(!file || file.tellg()<16 || file.tellg()>65536) return out;
    std::vector<uint8_t> data(size_t(file.tellg()));file.seekg(0);
    if(!file.read(reinterpret_cast<char*>(data.data()),data.size())) return out;
    auto word=[&](size_t at) {return uint32_t(data[at])<<24|uint32_t(data[at+1])<<16|uint32_t(data[at+2])<<8|data[at+3];};
    if(std::memcmp(data.data(),"XSDG",4) || (word(4)!=1 && word(4)!=2) || !word(8) || word(8)>64) return out;
    const uint32_t characters=word(4)==1?2:word(12);
    if(characters!=2 && characters!=4) return out;
    const uint32_t stride=8+characters*4,count=word(8),header=16+count*stride;
    if(data.size()<header) return out;
    for(uint32_t i=0;i<count;++i) {
      auto& entry=out.events[i];entry.event=word(16+i*stride);entry.slots=word(20+i*stride);
      if(entry.event<27 || entry.event>374 || !entry.slots || entry.slots>2) return StrategyText{};
      for(uint32_t j=0;j<i;++j) if(out.events[j].event==entry.event) return StrategyText{};
      for(unsigned character=0;character<characters;++character) {
        const uint32_t group=word(24+i*stride+character*4);entry.groups[character]=group;
        if(group<header || group%4 || uint64_t(group)+entry.slots*4>data.size()) return StrategyText{};
        for(uint32_t slot=0;slot<entry.slots;++slot) {
          const uint32_t offset=word(group+slot*4);
          if(offset<entry.slots*4 || offset%4 || uint64_t(group)+offset>=data.size()) return StrategyText{};
          const uint32_t at=group+offset;
          const auto* end=static_cast<const uint8_t*>(std::memchr(data.data()+at,0,data.size()-at));
          if(!end || end-data.data()-at>250) return StrategyText{};
          const size_t metadata=(size_t(end-data.data())+4)&~size_t(3);
          if(metadata+4>data.size() || word(metadata)!=UINT32_MAX) return StrategyText{};
        }
      }
    }
    auto* memory=REX_KERNEL_MEMORY();const uint32_t address=memory->SystemHeapAlloc(data.size());
    if(!address) return StrategyText{};
    std::memcpy(memory->virtual_membase()+address,data.data(),data.size());
    for(uint32_t i=0;i<count;++i) for(auto& group:out.events[i].groups) if(group) group+=address;
    out.count=count;
    REXLOG_WARN("SM2 XL strategy subtitles loaded: {} events, four-character support; silent speech",count);
    return out;
  }();
  return result;
}
int StrategyCharacter(uint32_t unit) {
  if(!sw2e::xl::Extended()) return -1;
  if(unit==595 && sw2e::officers::GraciaEnabled()) return 0;
  if(unit==596 && sw2e::officers::YoshimotoEnabled()) return 1;
  if(unit==221) return 2;
  if(unit==169) return 3;
  return -1;
}
uint32_t StrategyGroup(uint8_t* base,uint32_t opcode) {
  const unsigned side=REX_LOAD_U16(opcode+4)!=0;
  const uint32_t unit=REX_LOAD_U32(kStrategyDialogue+20+side*4);
  const int character=StrategyCharacter(unit);
  if(!strategy_actual[side] || character<0) return 0;
  const uint32_t event=REX_LOAD_U32(kStrategyDialogue);
  for(const auto& entry:StrategyTexts().events)
    if(entry.slots && entry.event==event) return entry.groups[character];
  return 0;
}
bool StrategyMute(uint8_t* base,uint32_t opcode) {
  const unsigned side=REX_LOAD_U16(opcode+4)!=0;
  if(!strategy_actual[side]) return false;
  const uint32_t unit=REX_LOAD_U32(kStrategyDialogue+20+side*4);
  return StrategyCharacter(unit)>=0;
}
}
int sw2e_strategy_xl_character(uint32_t unit,unsigned side) {
  return side<2 && strategy_actual[side]?StrategyCharacter(unit):-1;
}
uint32_t sw2e_strategy_extra_officer(uint32_t unit,unsigned side) {
  if(side>1 || !strategy_actual[side]) return 415;
  if(unit==595 && sw2e::officers::GraciaEnabled()) return 416;
  if(unit==596 && sw2e::officers::YoshimotoEnabled()) return 417;
  return 415;
}
void sw2e_strategy_render_side(PPCRegister& side) {strategy_identity_side=side.u32<2?int(side.u32):-1;}
extern "C" REX_FUNC(sub_821E8FD0) {
  const uint32_t officer=sw2e_strategy_extra_officer(ctx.r3.u32,unsigned(strategy_identity_side));
  if(const uint32_t name=sw2e::officers::ExtraName(officer)) {ctx.r3.u64=name;return;}
  __imp__sub_821E8FD0(ctx,base);
}
extern "C" REX_FUNC(sub_821E9048) {
  const int previous=strategy_identity_side;strategy_identity_side=-1;
  __imp__sub_821E9048(ctx,base);strategy_identity_side=previous;
}
#define XL_STRATEGY_SPEAKER(symbol,offset,actual) \
extern "C" REX_FUNC(symbol) { \
  const unsigned side=REX_LOAD_U16(ctx.r3.u32+offset)!=0; \
  const int previous=strategy_identity_side;strategy_identity_side=int(side); \
  strategy_actual[side]=actual;__imp__##symbol(ctx,base);strategy_identity_side=previous; \
}
XL_STRATEGY_SPEAKER(sub_821E7098,4,true)
XL_STRATEGY_SPEAKER(sub_821E6D80,4,true)
XL_STRATEGY_SPEAKER(sub_821E6D18,4,true)
XL_STRATEGY_SPEAKER(sub_821E7068,4,true)
XL_STRATEGY_SPEAKER(sub_821E6FB8,4,false)
XL_STRATEGY_SPEAKER(sub_821E7428,4,false)
XL_STRATEGY_SPEAKER(sub_821E70F8,2,false)
XL_STRATEGY_SPEAKER(sub_821E6E10,2,false)
#undef XL_STRATEGY_SPEAKER
#define XL_STRATEGY_RESET(symbol) \
extern "C" REX_FUNC(symbol) { \
  strategy_actual[0]=strategy_actual[1]=false;__imp__##symbol(ctx,base); \
}
XL_STRATEGY_RESET(sub_821E7628)
XL_STRATEGY_RESET(sub_821E75B8)
#undef XL_STRATEGY_RESET
#define XL_STRATEGY_LINE(symbol) \
extern "C" REX_FUNC(symbol) { \
  const bool previous=strategy_mute;const uint32_t previous_group=strategy_group; \
  const int previous_side=strategy_identity_side;strategy_identity_side=REX_LOAD_U16(ctx.r3.u32+4)!=0; \
  strategy_mute=StrategyMute(base,ctx.r3.u32);strategy_group=StrategyGroup(base,ctx.r3.u32); \
  __imp__##symbol(ctx,base);strategy_mute=previous;strategy_group=previous_group;strategy_identity_side=previous_side; \
}
XL_STRATEGY_LINE(sub_821E7190)
XL_STRATEGY_LINE(sub_821E72E8)
XL_STRATEGY_LINE(sub_821E7930)
XL_STRATEGY_LINE(sub_821E7D30)
#undef XL_STRATEGY_LINE
// At each audited site r11 is the selected native character's grouped string
// table, before reading the chosen primary/conditional line offset. Substitute
// only that table: event selection, branches, formatting and UI stay native.
void sw2e_strategy_dialogue_group(PPCRegister& group) {
  if(strategy_group) group.u64=strategy_group;
}
extern "C" REX_FUNC(sub_821E6C68) {
  const uint32_t output=ctx.r4.u32;
  __imp__sub_821E6C68(ctx,base);
  if(strategy_mute) REX_STORE_U32(output,UINT32_MAX);
}
