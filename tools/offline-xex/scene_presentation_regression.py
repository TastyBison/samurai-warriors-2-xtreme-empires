"""Check production scene subtitle, facial-reference, weapon and motion routing."""
import re,struct,json
from xl_roster_inventory import Archive,ROOT
out=ROOT/'empires-rex10/captures/2026-12-13/scene-presentation';out.mkdir(parents=True,exist_ok=True)
e=Archive('empires');quotes=[]
for event in range(27):
 b=e.get(392+event);endian='<' if struct.unpack_from('<I',b)[0]<len(b) else '>'
 u=lambda at:struct.unpack_from(endian+'I',b,at)[0]
 for char,profile in [(1,5),(2,3),(3,1),(4,3)]:
  p=u(profile*4);s=p+u(p)
  for slot in range(u(s)//4):
   at=s+u(s+slot*4);text=b[at:b.index(0,at)].decode('cp1252')
   quotes.append(dict(character=char,event=event,slot=slot,original=text))
prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text(encoding='utf-8').split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')]
prefix=prefix.replace('uint16_t u16;','uint16_t u16;uint8_t u8;')
prefix+=r'''
bool enabled=true;
namespace sw2e::edit {uint32_t CustomMotion(uint32_t unit,uint8_t*){return enabled&&unit==420?112:UINT32_MAX;}}
namespace sw2e::xl {bool Extended(){return enabled;}}
namespace sw2e::officers {uint32_t ExtraRecord(uint32_t id){return enabled&&(id==416||id==417)?0x7000:0;}}
unsigned calls{},weapon_unit{},classification{},unit{},slot{},rendered{},face_label{};
uint32_t native_string{};
extern "C" void sub_821E6058(PPCContext&,uint8_t*);
extern "C" void sub_821E5580(PPCContext&,uint8_t*);
extern "C" void sub_821ED678(PPCContext&,uint8_t*);
extern "C" void sub_821F7198(PPCContext&,uint8_t*);
void __imp__sub_821F4628(PPCContext&,uint8_t*){++calls;}
void __imp__sub_821F4378(PPCContext&c,uint8_t*){++calls;weapon_unit=c.r4.u32;}
void __imp__sub_821E6058(PPCContext&c,uint8_t*){++calls;c.r3.u64=115;}
void __imp__sub_821EE1D0(PPCContext&c,uint8_t*b){c.r3.u64=unit;sub_821E6058(c,b);classification=c.r3.u32;}
void __imp__sub_821E5580(PPCContext&c,uint8_t*){++calls;c.r3.u64=45;}
void __imp__sub_821ED678(PPCContext&c,uint8_t*){++calls;assert(c.r3.u32==1||c.r3.u32==3||c.r3.u32==5||c.r3.u32==45);c.r3.u64=native_string;}
void __imp__sub_821F7198(PPCContext&,uint8_t*){++calls;}
void __imp__sub_821EF028(PPCContext&c,uint8_t*b){
 c.r3.u64=unit;sub_821E5580(c,b);c.r4.u64=slot;sub_821ED678(c,b);rendered=c.r3.u32;
 const char*raw=reinterpret_cast<char*>(b+rendered);auto*tag=std::strchr(raw,'@');face_label=tag?unsigned(std::strtoul(tag+1,nullptr,10)):0;
 c.r3.u64=0x1000;c.r4.u64=face_label;sub_821F7198(c,b);
}
void __imp__sub_821EF220(PPCContext&,uint8_t*);
void sw2e_xl_inline_scene_speaker(PPCRegister&);
void sw2e_xl_inline_scene_caption(PPCRegister&);
unsigned decode_index{},target_slot{},face_calls{},face_pointer{};
void sub_821F7CA8(PPCContext&c,uint8_t*b){if(!decode_index++)put16(b,c.r3.u32,target_slot);else put32(b,c.r3.u32,0);c.r3.u64=c.r4.u32+4;}
void sub_821F1160(PPCContext&c,uint8_t*){++face_calls;assert(c.r4.u32==target_slot);face_pointer=c.r5.u32;}
void __savegprlr_29(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=29;i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}
void __restgprlr_29(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=29;i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}
'''
source=(ROOT/'empires-rex10/src/recomp/XlScenePresentation.inc').read_text(encoding='utf-8')
native_inline=''
for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
 m=re.search(r'DEFINE_REX_FUNC\(sub_821EF220\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
 if m:
  native_inline=m[0].replace('DEFINE_REX_FUNC(sub_821EF220)','DEFINE_REX_FUNC(__imp__sub_821EF220)')
  native_inline=re.sub(r'\s*sw2e_xl_inline_scene_(?:speaker|caption)\([^;]+;','',native_inline)
  native_inline=native_inline.replace('\t// mr r5,r29','\tsw2e_xl_inline_scene_speaker(ctx.r1);\n\t// mr r5,r29')
  native_inline=native_inline.replace('\t// addi r1,r1,128','\tsw2e_xl_inline_scene_caption(ctx.r31);\n\t// addi r1,r1,128')
  break
assert native_inline
inline_quotes=[]
for event in (25,26):
 b=e.get(365+event)
 for m in re.finditer(rb'[\x20-\x7e]{10,}\x00',b):
  if m[0].count(b' ')>=2 and re.search(rb'[A-Za-z]{4}',m[0]):
   # The byte before each caption belongs to the binary relative-face header.
   inline_quotes.append(dict(event=event,text=m[0][1:-1].decode('ascii')))
assert len(inline_quotes)==6
table=[]
for i,q in enumerate(quotes):
 table.append('{'+','.join([str(q['character']),str(q['event']),str(q['slot']),json.dumps(q['original'])])+'},')
tail=r'''
struct Quote{unsigned character,event,slot;const char* original;};
Quote quotes[]={TABLE};
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*b=arena.data();put32(b,0x827A6B80,0x20000);
for(unsigned u:{590u,595u}){b[0x20000+u*44+6]=68;b[0x20000+u*44+7]=114;}
for(unsigned u:{591u,596u}){b[0x20000+u*44+6]=69;b[0x20000+u*44+7]=115;}
b[0x20000+221*44+6]=66;b[0x20000+221*44+7]=112;
b[0x20000+169*44+6]=67;b[0x20000+169*44+7]=113;
native_string=0x80000;unsigned captions=0,facial=0;
for(auto q:quotes){const auto* authored=SceneSubtitle(q.character,q.event,q.slot);if(!authored||!authored[0])continue;
 assert(std::strlen(authored)<=120);unit=q.character==1?595:q.character==2?596:q.character==3?221:169;slot=q.slot;put32(b,0x8274A06C,q.event);
 std::memcpy(b+native_string,q.original,std::strlen(q.original)+1);PPCContext c{};sub_821EF028(c,b);
 std::string raw(reinterpret_cast<char*>(b+rendered));auto tag=q.original;auto at=std::strchr(tag,'@');
 assert(raw==std::string(authored)+(at?at:""));assert(get32(b,0x1000+76)==5240);
 assert(!xl_scene_dialogue&&!xl_scene_speaker);if(face_label>=4559&&face_label<=5405)++facial;
 ++captions;
}
assert(captions==200&&facial==144);
for(unsigned u:{0u,169u,221u,590u,591u,595u,596u,597u})for(unsigned on=0;on<2;++on){enabled=on;PPCContext c{};calls=0;c.r4.u64=0x1800;c.r5.u64=u;put32(b,0x1800,99);put32(b,0x1804,123);
 sub_821F4628(c,b);bool suppressed=on&&(u==590||u==595||u==169);assert(calls==unsigned(!suppressed));if(suppressed)assert(!get32(b,0x1800)&&!get32(b,0x1804));
 calls=0;c.r4.u64=u;sub_821F4378(c,b);assert(calls==1&&weapon_unit==(on&&(u==591||u==596)?596:u));
 unit=u;sub_821EE1D0(c,b);assert(classification==(on&&(u==591||u==596||u==169)?3:on&&u==221?0:115));assert(!xl_scene_condition);
 c.r3.u64=u;sub_821E6058(c,b);assert(c.r3.u32==115); // Battle/unscoped motion untouched.
}
enabled=true;PPCContext c{};unit=420;sub_821EE1D0(c,b);assert(classification==0);c.r3.u64=420;sub_821E6058(c,b);assert(c.r3.u32==115);
c.r3.u64=595;sub_821E5580(c,b);assert(c.r3.u32==45);
unsigned inline_cases=0;
struct InlineQuote {unsigned event;const char* original;};InlineQuote inline_quotes[]={INLINE_TABLE};
for(auto q:inline_quotes)for(unsigned character:{0u,1u,2u,3u,4u})for(unsigned side:{0u,1u})for(unsigned on:{0u,1u}){
 enabled=on;put32(b,0x8274B9E8,side);auto scene=0x8274BAD8+side*96;
 put32(b,scene,0x3300);put32(b,scene+24,0x3400);put32(b,scene+52,1);put32(b,0x3300,0x8000);
 put16(b,0x3400,character==3?66:character==4?67:character?67+character:0);put32(b,0x8274A06C,q.event);put32(b,0x8274A930,182);
 constexpr unsigned cmd=0x1000,blob=0x90000;put32(b,cmd+4,blob);put32(b,cmd+8,0x3000);b[0x3006]=2;
 put32(b,cmd+12,0);put32(b,cmd+16,0x3100);put32(b,cmd+20,0x3200);b[cmd+80]=0;put32(b,cmd+24,1);
 put32(b,cmd+76,77);
 put32(b,blob,1);put16(b,blob+4,5000);put16(b,blob+6,128);std::memcpy(b+blob+8,q.original,std::strlen(q.original)+1);
 std::array<uint8_t,256> before{};std::memcpy(before.data(),b+blob,before.size());
 decode_index=face_calls=0;target_slot=0;c={};c.r1.u64=0x10000;c.r3.u64=cmd;sub_821EF220(c,b);
 const char* expected=on&&character?InlineSceneSubtitle(character,q.event,q.original):nullptr;
 auto text=get32(b,cmd+32);assert(!std::strcmp(reinterpret_cast<char*>(b+text),expected?expected:q.original));
 assert(get32(b,cmd+76)==(expected?5240u:77u));
 assert(face_calls==1&&face_pointer==blob+4+128);assert(!std::memcmp(before.data(),b+blob,before.size()));
 assert(c.r1.u32==0x10000&&!xl_scene_dialogue&&!xl_scene_speaker);++inline_cases;
}
assert(!InlineSceneSubtitle(1,25,"An unrelated historical line."));
put32(b,0x8274B9E8,2);assert(!ExtraSceneActor(0,b));assert(!ExtraSceneActor(32,b));
std::cout<<"PASS:200 table subtitles,144 facial references; "<<inline_cases<<" actual native inline-opcode cases for24 extra captions, silent cue5240, original facial pointers/raw scripts preserved; event weapons/sword routing and unrelated/disabled paths.\n";
}
'''
tail=tail.replace('INLINE_TABLE',','.join('{'+str(q['event'])+','+json.dumps(q['text'])+'}' for q in inline_quotes))
tail=tail.replace('TABLE','\n'.join(table))
(out/'scene-presentation-regression.cpp').write_text(prefix+source+native_inline+tail,encoding='utf-8')
(out/'native-caption-reference.json').write_text(json.dumps(quotes,indent=2),encoding='utf-8')
print(out/'scene-presentation-regression.cpp')
