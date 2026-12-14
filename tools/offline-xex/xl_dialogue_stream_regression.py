"""Exercise real native private-voice boundary, descriptor lookup and stream submission."""
import re,struct,json
from pathlib import Path
from xl_roster_inventory import ROOT
from inspect_ui_archive import lzp2
OUT=ROOT/'empires-rex10/captures/2026-12-14/gracia-stance-audit'
data=ROOT/'empires-xl/game_files/data';idx=(data/'LINKDATA_BNS.IDX').read_bytes();sector,_,size,_=struct.unpack_from('>4I',idx,16+1576*16)
with (data/'LINKDATA_BNS.LNK').open('rb') as f:f.seek(sector*2048);descriptor=lzp2(f.read(size))
meta=(ROOT/'empires-xl/runtime/mods/xl-roster/dialogue-voices.bin').read_bytes();first,count=struct.unpack_from('>II',meta,8)
assert first==7384 and count==62
prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text().split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')].replace('uint16_t u16;','uint16_t u16;uint8_t u8;')
prefix+='''
unsigned submitted{},started{},actual_offset{},actual_bytes{},played_row{};bool ready=true;
namespace sw2e::dialogue {bool IsPrivateVoice(uint32_t cue){return cue>=7384&&cue<7446;}}
void sub_823477F8(PPCContext&c,uint8_t*){c.r3.u64=ready;}
void sub_8234C700(PPCContext&c,uint8_t*){c.r3.u64=0x60000;}
void sub_82346930(PPCContext&c,uint8_t*){c.r3.u64=1234;}
void __savegprlr_28(PPCContext&,uint8_t*){}
void __restgprlr_28(PPCContext&c,uint8_t*){c.r1.u64+=128;}
void sub_8234C670(PPCContext&,uint8_t*){assert(false);}
void sub_8234C6A8(PPCContext&c,uint8_t*){++started;played_row=c.r3.u32;assert(c.r4.u32==0&&c.r6.u32==0&&c.r7.u32==0x60000);}

void sub_82347750(PPCContext&c,uint8_t*){assert(c.r3.u32==0&&c.r4.u32==105&&c.r5.u32==0x60000);++submitted;actual_offset=c.r8.u32;actual_bytes=c.r7.u32;}
'''
def native(name):
 for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
  m=re.search(r'DEFINE_REX_FUNC\(sub_'+name+r'\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
  if m:return m[0]
 raise AssertionError(name)
s=(ROOT/'empires-rex10/src/recomp/XlDialogue.cpp').read_text(encoding='utf-8');hook=s[s.index('void sw2e_xl_dialogue_voice_limit('):s.index('// At most eight rows')]
play=native('82275AB0');assert 'sw2e_xl_dialogue_voice_limit(ctx.cr6, ctx.r31);' in play,'Regenerate code after adding playback hook.'
before=play.replace('DEFINE_REX_FUNC(sub_82275AB0)','DEFINE_REX_FUNC(before_playback_fix)').replace('sw2e_xl_dialogue_voice_limit(ctx.cr6, ctx.r31);','')
fixture=prefix+hook+native('82274FA8')+native('822758B8')+native('82275B30')+before+play
fixture+='unsigned char descriptor[]={'+','.join(map(str,descriptor))+'};\n'
fixture+=r'''
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*base=arena.data();constexpr unsigned table=0x50000;std::memcpy(base+table,descriptor,sizeof(descriptor));put32(base,0x82848f78+8,table);
for(unsigned cue=7384;cue<7446;++cue){PPCContext c{};c.r1.u64=0x10000;c.r3.u64=cue;submitted=0;sub_82275B30(c,base);assert(submitted==1);auto row=table+8+(cue+409)*20;assert(actual_offset==get32(base,row+4)*2048&&actual_bytes==get32(base,row+8)*2048);
 c={};c.r1.u64=0x10000;c.r3.u64=cue;started=0;before_playback_fix(c,base);assert(started==0);
 c={};c.r1.u64=0x10000;c.r3.u64=cue;sub_82275AB0(c,base);assert(started==1&&played_row==row);
}
ready=false;PPCContext c{};c.r1.u64=0x10000;c.r3.u64=7420;submitted=0;sub_82275B30(c,base);assert(submitted==0);started=0;c={};c.r1.u64=0x10000;c.r3.u64=7420;sub_82275AB0(c,base);assert(started==0);
ready=true;for(unsigned invalid:{3576u,7383u,7446u,0xffffffffu}){c={};c.r1.u64=0x10000;c.r3.u64=invalid;started=0;sub_82275AB0(c,base);assert(started==0);}
std::cout<<"PASS: all62 private cues load and START through actual native preload/playback/descriptor paths; old playback rejects all62; file105 offsets, busy channel and invalid cues preserved. Live audibility remains pending.\n";
}
'''
(OUT/'xl-dialogue-stream-regression.cpp').write_text(fixture)
print(OUT/'xl-dialogue-stream-regression.cpp')
