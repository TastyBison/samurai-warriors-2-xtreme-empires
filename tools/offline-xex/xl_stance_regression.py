"""Audit all XL stance costs/sounds and execute production buff/effect adapters."""
from pathlib import Path
import struct,json,re
from xl_roster_inventory import ROOT,Archive
from prepare_xl_voices import parse
OUT=ROOT/'empires-rex10/captures/2026-12-14/gracia-stance-audit'
OUT.mkdir(parents=True,exist_ok=True)
x=Archive('xl');e=Archive('empires');bullet=x.get(454)
assert struct.unpack_from('>f',x.rdata,0x8800c9f4-x.rbase)[0]==0.06981316953897476
characters=[('Toshiie',112,886),('Motochika',113,888),('Gracia',114,890),('Yoshimoto',115,892),('Kojiro',104,894),('Katsuie',105,896)]
rows=[];audit=[]
for name,motion,entry in characters:
 b=x.get(entry);start=struct.unpack_from('>I',b,16)[0]+16;at=start+290*32;special=[]
 for i in range(140):
  a=b[at+i*60:at+(i+1)*60];state=struct.unpack_from('>H',a,2)[0];flags=struct.unpack_from('>3I',a,48)
  cost=0 if not flags[1]&0x40 else 70 if flags[2]&0x10 else 90 if flags[2]&0x20 else 40
  animation=struct.unpack_from('>H',b,start+state*32+2)[0]
  rows.append((motion,state,animation,flags[1],flags[2],cost))
  if cost and animation!=65535:special.append(dict(state=state,cost=cost))
 codes={b[start+i*32+j] for i in range(290) for j in (12,14) if b[start+i*32+j+1]!=255}
 ids={struct.unpack_from('>H',b,at+i*60+24)[0] for i in range(140)}-{65535};todo=list(ids)
 while todo:
  child=struct.unpack_from('>H',bullet,16+todo.pop()*84+82)[0]
  if child!=65535 and child not in ids:ids.add(child);todo.append(child)
 codes|={bullet[16+i*84+33] for i in ids};assert 98 not in codes
 audit.append(dict(name=name,motion=motion,special_costs=special,xl_sound_codes=sorted(codes&set(range(113,120)))))
# Every referenced shared sound has donor-exact wave bytes and gain in Empires.
a=[]
for arc in (e,x):
 h=next(arc.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes();ps,ss=parse(h[6144:14336]);a.append((ps,ss,next(arc.path.parent.glob('*SEBANK.[bB][dD][xX]'))))
with a[0][2].open('rb') as ef,a[1][2].open('rb') as xf:
 for i in set(range(73))-{58}:
  waves=[]
  for ps,ss,f in [(a[0][0],a[0][1],ef),(a[1][0],a[1][1],xf)]:
   sample=ss[struct.unpack_from('<I',ps[i],12)[0]];offset=struct.unpack_from('<I',sample)[0];size=struct.unpack_from('<I',sample,68)[0]
   f.seek(0xe3*2048+offset);waves.append(f.read(size))
  assert waves[0]==waves[1]
  assert x.rdata[0x88031818-x.rbase+i*4:0x88031818-x.rbase+(i+1)*4]==e.rdata[0x82052fa0-e.rbase+i*4:0x82052fa0-e.rbase+(i+1)*4]

prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text().split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix='#define NOMINMAX\n'+prefix[:prefix.index('namespace sw2e::hooks')]
prefix=prefix.replace('uint16_t u16;','uint16_t u16;uint8_t u8;float f32;double f64;')
prefix+='''
#include <algorithm>
#include <unordered_map>
#include "recomp/XlOrbs.h"
#include "recomp/XlRage.h"
bool active=true,gracia=true,yoshimoto=true,xl_sound=false,sound_probe=false;
namespace sw2e::officers {bool GraciaEnabled(){return gracia;}bool YoshimotoEnabled(){return yoshimoto;}}
namespace sw2e::xl {bool Extended(){return active;}}
bool RageEnabled(){return active;}bool Enabled(){return active;}
unsigned transitions{},native_shields{},created{},retired{};
void __imp__sub_8211CEC8(PPCContext&,uint8_t*){++transitions;}
void __imp__sub_82129E90(PPCContext&,uint8_t*){++native_shields;}
void sub_82154AB8(PPCContext&c,uint8_t*){c.r3.u64=0x80000;}
void sub_821B83E8(PPCContext&c,uint8_t*base){auto node=0x90000+(created++)*512;put32(base,node+36,c.r3.u32);put32(base,node+240,c.r4.u32);c.r3.u64=node;}
unsigned angle_constructors{};
void sub_821B82C8(PPCContext&c,uint8_t*b){++angle_constructors;auto angles=c.r5.u32;assert(angles);sub_821B83E8(c,b);put32(b,c.r3.u32+244,angles);}
void sub_821B7238(PPCContext&,uint8_t*){++retired;}
'''
source=(ROOT/'empires-rex10/src/recomp/XlRoster.cpp').read_text(encoding='utf-8');cost=source[source.index('extern "C" REX_FUNC(sub_8211CEC8)'):source.index('extern "C" REX_FUNC(sub_82121008)')]
source=(ROOT/'empires-rex10/src/recomp/XlExtended.cpp').read_text(encoding='utf-8');effects=source[source.index('struct GraciaEffect {'):source.index('void StopRageEffect(')]
audio=(ROOT/'empires-rex10/src/recomp/XlAudio.cpp').read_text(encoding='utf-8')
is_actor=audio[audio.index('bool IsXlSoundActor('):audio.index('struct SoundScope {')]
mapper=audio[audio.index('extern "C" REX_FUNC(sub_82118E50)'):audio.index('extern "C" REX_FUNC(sub_8211C540)')]
def native(name):
 for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
  match=re.search(r'DEFINE_REX_FUNC\(sub_'+name+r'\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
  if match:return match[0]
 raise AssertionError(name)
mapper_native=native('82118E50').replace('DEFINE_REX_FUNC(sub_82118E50)','DEFINE_REX_FUNC(__imp__sub_82118E50)')
fixture=prefix+'namespace sw2e::xl {\n'+effects+'}\n'+cost+is_actor+mapper_native+mapper
fixture+='struct Row{unsigned motion,state,animation,f52,f56,cost;};\nRow rows[]={'+','.join('{'+','.join(map(str,r))+'}' for r in rows)+'};\n'
fixture+=r'''
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*base=arena.data();constexpr unsigned actor=0x1000,state=0x2000,header=0x3000,controls=0x4000,attack=0x8000,stats=0x825ad190;unsigned costs=0,sounds=0;
put32(base,actor+980,state);put32(base,state+4,header);put32(base,state+8,controls);put32(base,header+8,290);put16(base,actor+1092,0);put16(base,stats+6,300);
for(auto r:rows)for(unsigned gauge:{0u,39u,40u,69u,70u,89u,90u,300u}){
 base[state+28]=uint8_t(r.motion);put16(base,controls+r.state*32+2,r.animation);put32(base,controls+r.state*32+20,attack);put32(base,attack+40,r.f52);put32(base,attack+44,r.f56);put16(base,stats+8,gauge);transitions=0;
 PPCContext c{};c.r3.u64=actor;c.r4.u64=r.state;sub_8211CEC8(c,base);bool accepted=r.animation!=65535&&gauge>=r.cost;
 assert(transitions==unsigned(accepted));assert(get16(base,stats+8)==(accepted?gauge-r.cost:gauge));++costs;
}
for(unsigned motion:{0u,104u,105u,112u,113u,114u,115u})for(unsigned code=0;code<256;++code){
 base[state+28]=uint8_t(motion);xl_sound=IsXlSoundActor(actor,base);assert(xl_sound==(motion!=0));put32(base,0x6000,0xabcd);PPCContext c{};c.r3.u64=0x6000;c.r4.u64=code;sub_82118E50(c,base);
 if(code==255)assert(c.r3.u32==1&&get32(base,0x6000)==0xabcd);
 else {unsigned expected=code<40?code+256:code<(xl_sound?120u:113u)?code+472:code+1636;assert(c.r3.u32==0&&get32(base,0x6000)==expected);}++sounds;
}
base[state+28]=114;PPCContext c{};c.r3.u64=actor;sub_82129E90(c,base);assert(native_shields==0&&get16(base,actor+1120)==600&&base[actor+1055]==15);assert(created==1);
put32(base,actor+1248,controls+72*32);put32(base,controls+72*32+24,0x1048000e);sw2e::xl::UpdateGraciaEffects(c,base,actor);assert(created==2);
auto angles=sw2e::xl::gracia_symbol_angles.at(actor);assert(angle_constructors==1&&get32(base,angles+4)==0);
float expected_angle=0;
for(unsigned i=0;i<100;++i){expected_angle+=0.06981316953897476f;sw2e::xl::UpdateGraciaEffects(c,base,actor);assert(std::bit_cast<float>(get32(base,angles+4))==expected_angle);}
assert(created==2&&retired==0&&angle_constructors==1);
assert(get32(base,sw2e::xl::gracia_symbols.at(actor).node+244)==angles);
put32(base,controls+72*32+24,0);sw2e::xl::UpdateGraciaEffects(c,base,actor);assert(retired==1);
put16(base,actor+1120,0);sw2e::xl::UpdateGraciaEffects(c,base,actor);assert(retired==2);
// Retire only our own effect: a recycled node must remain alive.
put32(base,controls+72*32+24,0x10000000);sw2e::xl::UpdateGraciaEffects(c,base,actor);
assert(sw2e::xl::gracia_symbol_angles.at(actor)==angles&&get32(base,angles+4)==0);
auto reused=sw2e::xl::gracia_symbols.at(actor).node;put32(base,reused+36,99);auto before=retired;
put32(base,controls+72*32+24,0);sw2e::xl::UpdateGraciaEffects(c,base,actor);assert(retired==before);
base[state+28]=112;c.r3.u64=actor;sub_82129E90(c,base);assert(native_shields==1);
// Third Gracia Y and Toshiie's special share XL's timed1800-frame damage buff.
sw2e::xl::RageTimers timers;
assert(!timers.Activate(actor,114,239,8,36,36,1));assert(!timers.Activate(actor,114,240,8,36,35,1));assert(timers.Activate(actor,114,240,8,36,36,1));
for(unsigned i=0;i<1799;++i){assert(timers.Active(actor));assert(!timers.Tick(actor));}assert(timers.Tick(actor)&&!timers.Active(actor));
assert(timers.Activate(actor,112,203,0x28,43,43,1));timers.Reset(actor);assert(!timers.Active(actor));
std::cout<<"PASS: "<<costs<<" donor-action cost cases, "<<sounds<<" native sound mappings; donor shield15/600, symbols100 donor-angle updates/restart/storage reuse, Gracia/Toshiie damage-buff timing.\n";
}
'''
(OUT/'xl-stance-regression.cpp').write_text(fixture)
(OUT/'xl-six-character-audit.json').write_text(json.dumps(dict(characters=audit,shared_sfx_waves_and_gains_verified=72,unreferenced_changed_sound=98),indent=2)+'\n')
print(OUT/'xl-stance-regression.cpp')
