"""Check native-ready dialogue assets and actual production routing in a fixture."""
from pathlib import Path
import json,struct,hashlib,shutil,subprocess,wave
from xl_roster_inventory import ROOT,Archive
from inspect_ui_archive import lzp2
out=ROOT/'empires-rex10/captures/2026-12-06/dialogue';out.mkdir(exist_ok=True)
target=ROOT/'empires-gracia-test';plan=json.loads((ROOT/'Voice Line Mapping/Installed dialogue/dialogue-plan.json').read_text())
yoshi=json.loads((target/'yoshimoto-dialogue-install.json').read_text()) if (target/'yoshimoto-dialogue-install.json').exists() else None
if yoshi:
 plan['clips']+=yoshi['clips'];plan['characters']['Yoshimoto']=yoshi['rows']
journal=json.loads((target/'dialogue-install.json').read_text());idx=(target/'game_files/data/LINKDATA_BNS.IDX').read_bytes();before=(ROOT/'Voice Line Mapping/Installed Yoshimoto dialogue/before.idx').read_bytes() if yoshi else Path(journal['backup_index']).read_bytes()
assert len(idx)==len(before) and idx[16:16+1576*16]==before[16:16+1576*16] and idx[16+1577*16:]==before[16+1577*16:]
sector,blocks,size,flags=struct.unpack_from('>4I',idx,16+1576*16)
with (target/'game_files/data/LINKDATA_BNS.LNK').open('rb') as f:f.seek(sector*2048);desc=lzp2(f.read(size))
native=Archive('empires').get(1576);assert desc[4:len(native)]==native[4:] and struct.unpack_from('>I',desc)[0]==7793+len(plan['clips'])
# Every original voiced byte remains unchanged, including headers and padding.
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with (target/'game_files/data/LINK_VODAT.BDX').open('rb') as f:
 assert hashlib.sha256(f.read(journal['base_voice_bytes'])).hexdigest()==sha(ROOT/'empires-xl-test-data/data/LINK_VODAT.BDX')
 for clip in plan['clips']:
  index=clip['cue']+409;assert index>=7793
  row=struct.unpack_from('>5I',desc,8+index*20);assert row[0]==index and row[4]==48000
  f.seek(row[1]*2048);audio=f.read(row[3]);assert hashlib.sha256(audio).hexdigest()==clip['sha256']
  source=(ROOT/'Voice Line Mapping/Installed Yoshimoto dialogue'/clip['file']) if yoshi and clip in yoshi['clips'] else ROOT/'Voice Line Mapping/Installed dialogue/Audio'/clip['file']
  r=subprocess.run([str(ROOT/'tools/vgmstream-win64/vgmstream-cli.exe'),'-i','-O',str(source)],capture_output=True)
  assert r.returncode==0,(clip['label'],r.stderr)
fixture=out/'routing-fixture/mods/xl-roster';fixture.mkdir(parents=True,exist_ok=True)
for n in ['dialogue.bin','dialogue-voices.bin','native-comment-slots.bin']:shutil.copy2(target/'runtime/mods/xl-roster'/n,fixture/n)
source=(ROOT/'empires-rex10/src/recomp/XlDialogue.cpp').read_text(encoding='utf-8');source=source[source.index('namespace sw2e::hooks'):]
audio=(ROOT/'empires-rex10/src/recomp/XlAudio.cpp').read_text(encoding='utf-8')
for begin,end in [('extern "C" REX_FUNC(sub_8225EAC0)','extern "C" REX_FUNC(sub_82272890)'),('extern "C" REX_FUNC(sub_8225E2F8)','extern "C" REX_FUNC(sub_82118E50)')]:
 source+='\n'+audio[audio.index(begin):audio.index(end)]
prefix=r"""
#include <array>
#include <fstream>
#include <vector>
#include <cstring>
#include <cstdint>
#include <cassert>
#include <filesystem>
#include <string>
#include <iostream>
union PPCRegister{uint64_t u64{};uint32_t u32;int64_t s64;};
struct PPCCRRegister{bool lt{},gt{},eq{};};
struct PPCContext{PPCRegister r1,r3,r4,r5;uint64_t lr{};};
#define REX_FUNC(n) void n(PPCContext&ctx,uint8_t*base)
#define REXLOG_WARN(...) ((void)0)
std::array<uint8_t,0x800000> bytes{};
uint32_t map(uint32_t a){return a>=0x80000000?0x700000+(a&0xffff):a;}
uint16_t rd16(uint8_t*b,uint32_t a){a=map(a);return uint16_t(b[a])<<8|b[a+1];}
uint32_t rd32(uint8_t*b,uint32_t a){return uint32_t(rd16(b,a))<<16|rd16(b,a+2);}
void wr32(uint8_t*b,uint32_t a,uint32_t v){a=map(a);b[a]=v>>24;b[a+1]=v>>16;b[a+2]=v>>8;b[a+3]=v;}
#define REX_LOAD_U8(a) base[map(a)]
#define REX_LOAD_U32(a) rd32(base,a)
#define REX_LOAD_U16(a) rd16(base,a)
#define REX_STORE_U32(a,v) wr32(base,a,v)
bool active=true,gracia=true;unsigned calls{};
namespace sw2e::xl {bool Extended(){return active;}}
namespace sw2e::officers {bool GraciaEnabled(){return gracia;} bool YoshimotoEnabled(){return true;}}
namespace sw2e::hooks {bool GuestRangeIsCommitted(uint8_t*,uint32_t a,size_t n,bool){return a&&uint64_t(a)+n<=bytes.size();}}
struct Memory{uint8_t*virtual_membase(){return bytes.data();}uint32_t SystemHeapAlloc(uint32_t n){assert(n<131072);return 0x200000;}}fixture_memory;
#define REX_KERNEL_MEMORY() (&fixture_memory)
bool VoiceEnabled(){return active;}
void __imp__sub_82274FA8(PPCContext&,uint8_t*){}
void __imp__sub_8225EAC0(PPCContext&ctx,uint8_t*base){ctx.r3.u64=REX_LOAD_U32(ctx.r3.u32+272);}
void __imp__sub_8225E2F8(PPCContext&,uint8_t*){++calls;}
void __imp__sub_8225EBA0(PPCContext&ctx,uint8_t*){++calls;ctx.r3.u64=0xdead;}
"""
tail=r"""
int main(){
 auto*base=bytes.data();constexpr uint32_t units=0x10000,stack=0x1000;wr32(base,0x827a6b80,units);
 constexpr std::array<unsigned,6> returns={0x8225faa0,0x82261cf0,0x822607dc,0x82261130,0x822616e4,0x8226136c};
 constexpr std::array<unsigned,6> offsets={88,116,1232,88,96,92};
 constexpr std::array<unsigned,4> ids={221,169,595,596};
 for(unsigned caller=0;caller<6;++caller)for(unsigned character=0;character<4;++character){
  wr32(base,stack+offsets[caller],units+ids[character]*44);
  for(unsigned slot=0;slot<92;++slot){PPCContext c{};c.r1.u32=stack;c.r3.u32=1;c.r4.u32=30;c.r5.u32=slot;c.lr=returns[caller];
   sub_8225EBA0(c,base);const auto& d=Data();assert(c.r3.u32==d.data+rd32(base,d.data+16+4*(character*92+slot)));
   std::string text(reinterpret_cast<char*>(base+c.r3.u32));assert(text.starts_with("00"));
   if(auto at=text.find('@');at!=std::string::npos){auto cue=unsigned(std::stoul(text.substr(at+1)))-1;assert(sw2e::dialogue::IsPrivateVoice(cue));}
  }
 }
 // Kojirō/Katsuie and their copied player records retain native unique dialogue.
 for(unsigned id:{35u,36u,104u,105u,100u}){
  wr32(base,stack+88,units+id*44);PPCContext native{};native.r1.u32=stack;native.r4.u32=26;native.r5.u32=0;native.lr=0x8225faa0;
  sub_8225EBA0(native,base);assert(native.r3.u32==0xdead);
 }
 for(unsigned id:{590u,591u}){
  base[units+id*44+6]=26;base[units+id*44+7]=104;wr32(base,stack+88,units+id*44);
  PPCContext native{};native.r1.u32=stack;native.r5.u32=0;native.lr=0x8225faa0;sub_8225EBA0(native,base);assert(native.r3.u32==0xdead);
 }
 // Same generic voice-group number must not change an unrelated officer.
 wr32(base,stack+88,units+100*44);PPCContext c{};c.r1.u32=stack;c.r4.u32=30;c.r5.u32=28;c.lr=0x8225faa0;
 sub_8225EBA0(c,base);assert(c.r3.u32==0xdead);
 c.lr=0x1234;sub_8225EBA0(c,base);assert(c.r3.u32==0xdead);
 c.lr=0x8225faa0;wr32(base,stack+88,units+595*44);gracia=false;sub_8225EBA0(c,base);assert(c.r3.u32==0xdead);gracia=true;
 active=false;sub_8225EBA0(c,base);assert(c.r3.u32==0xdead);active=true;
 for(unsigned cue:{0u,3575u,3576u,7383u,7384u,7452u,7453u,0xffffffffu}){PPCRegister r{};r.u32=cue;PPCCRRegister cr{false,true,false};auto original=cr;
  sw2e_xl_dialogue_voice_limit(cr,r);assert(r.u32==cue);
  if(cue>=Data().first&&cue-Data().first<Data().count)assert(cr.lt&&!cr.gt&&!cr.eq);else assert(!std::memcmp(&cr,&original,sizeof cr));
 }
 // Reproduce the missed native player template: generic body/motion, selected416.
 constexpr uint32_t force=0x82900ca8,record=0x5000;
 base[map(force+96)]=1; // Set the selected slot as a big-endian officer halfword below.
 base[map(force+2)]=1;base[map(force+3)]=160; // Officer416 in allied slot1.
 base[units+590*44+6]=15;base[units+590*44+7]=8;
 wr32(base,stack+88,units+590*44);
 PPCContext player{};player.r1.u32=stack;player.r5.u32=28;player.lr=0x8225faa0;sub_8225EBA0(player,base);
 assert(player.r3.u32==Data().data+rd32(base,Data().data+16+4*(2*92+28)));
 // Every native shared-comment cue is mapped late, even outside audited callers.
 unsigned translated=0;
 for(unsigned cue=0;cue<3576;++cue){
  wr32(base,record+276,590);wr32(base,record+272,cue);wr32(base,record+284,15);
  wr32(base,record+264,1234);wr32(base,record+268,5678);std::memcpy(base+record+8,"generic line",13);
  bool changed=sw2e::dialogue::PrepareMessage(record,base);
  assert(changed==(Data().native_slots[cue]>=0));
  if(changed){++translated;assert(rd32(base,record+284)==68);assert(rd32(base,record+264)==1234&&rd32(base,record+268)==5678);}
 }
 assert(translated==3393);
 // Real final voice getter must replace BOTH generic text and its male cue.
 wr32(base,record+276,590);wr32(base,record+272,2620);wr32(base,record+284,15);
 PPCContext spoken{};spoken.r3.u32=record;sub_8225EAC0(spoken,base);
 assert(sw2e::dialogue::IsPrivateVoice(spoken.r3.u32));assert(rd32(base,record+284)==68);
 // Native Kojirō/Katsuie units must stay unchanged through the late path, too.
 for(unsigned unit:{35u,36u,104u,105u}){wr32(base,record+276,unit);wr32(base,record+272,2620);std::memcpy(base+record+8,"native unique line",19);
  assert(!sw2e::dialogue::PrepareMessage(record,base));assert(!std::strcmp(reinterpret_cast<char*>(base+record+8),"native unique line"));}
 // Yoshimoto uses a fourth table through both scripted and copied-player identities.
 base[map(force+3)]=161; // officer417
 assert(CharacterId(590,base)==3 && CharacterId(596,base)==3);
 for(unsigned cue=0;cue<3576;++cue){
  wr32(base,record+276,590);wr32(base,record+272,cue);wr32(base,record+284,15);
  bool changed=sw2e::dialogue::PrepareMessage(record,base);
  assert(changed==(Data().native_slots[cue]>=0));
  if(changed) assert(rd32(base,record+284)==69);
 }
 // Every enemy/shared cue must either use Yoshimoto's exact assigned audio
 // or be silent. Cover direct enemy identity and both copied player templates,
 // including unmapped generic cues, rather than checking only sample lines.
 base[map(force+96)]=1;base[map(force+97)]=2;
 base[map(force+2)]=1;base[map(force+3)]=161;
 base[map(force+4)]=1;base[map(force+5)]=161;
 unsigned yoshimoto_audio_cases=0;
 for(unsigned speaker:{596u,590u,591u})for(unsigned cue=0;cue<3576;++cue){
  const int slot=Data().native_slots[cue];uint32_t expected=0xffffffff;
  if(slot>=0){
   auto raw=Data().data+rd32(base,Data().data+16+4*(3*92+slot));
   std::string subtitle(reinterpret_cast<char*>(base+raw)+2);
   if(auto at=subtitle.rfind('@');at!=std::string::npos)expected=unsigned(std::stoul(subtitle.substr(at+1)))-1;
  }
  wr32(base,record+276,speaker);wr32(base,record+272,cue);wr32(base,record+284,15);
  PPCContext voice{};voice.r3.u32=record;sub_8225EAC0(voice,base);
  assert(voice.r3.u32==expected);
  ++yoshimoto_audio_cases;
 }
 assert(yoshimoto_audio_cases==10728);

 // Reset the force context and record fields for legacy mute-path checks.
 base[map(force+96)]=255;wr32(base,record+276,0);
 // Production audio getters must pass installed cues through the old mute path.
 for(unsigned body:{66u,67u,68u,69u}){
  wr32(base,record+284,body);wr32(base,record+272,Data().first);PPCContext audio{};audio.r3.u32=record;
  sub_8225EAC0(audio,base);assert(audio.r3.u32==Data().first);
  wr32(base,record+272,2621);audio.r3.u32=record;sub_8225EAC0(audio,base);assert(audio.r3.u32==0xffffffff);
 }
 for(unsigned speaker:{221u,169u,595u,596u,417u}){
  wr32(base,0x827a6b70+6556,speaker);PPCContext audio{};audio.r3.u32=0x827a6b70+7440;audio.r4.u32=Data().first;audio.r5.u32=1;
  sub_8225E2F8(audio,base);assert(audio.r4.u32==Data().first);
  audio.r4.u32=2621;sub_8225E2F8(audio,base);assert(audio.r4.u32==0xffffffff);
 }
 wr32(base,record+284,26);wr32(base,record+272,2621);PPCContext native_voice{};native_voice.r3.u32=record;sub_8225EAC0(native_voice,base);assert(native_voice.r3.u32==2621);
 std::cout<<"PASS: production dialogue routing,2208 character/slot/caller cases; unrelated officers/callers/disabled paths unchanged; 6786 late-message cue cases,10728 exhaustive Yoshimoto audio/mute cases, player identity with generic template, cue limits and zero-based caption IDs.\n";
}
"""
(out/'dialogue-regression.cpp').write_text(prefix+source+tail,encoding='utf-8')
report=dict(status='PASS: installed asset validation',clips=len(plan['clips']),spoken_slots=sum(r['voice']>=0 for rows in plan['characters'].values() for r in rows),original_voice_bytes_preserved=journal['base_voice_bytes'],native_descriptor_rows_preserved=7793,all_xma_decode=True,game_launched=False)
(out/'asset-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))

