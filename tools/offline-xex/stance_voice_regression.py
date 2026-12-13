"""Run the production stance-voice adapter through the real native queue route."""
from pathlib import Path
import re,struct
from xl_roster_inventory import Archive,ROOT
from prepare_xl_voices import parse

out=ROOT/'empires-rex10/captures/2026-12-12/stance-voices'
out.mkdir(parents=True,exist_ok=True)
audio=(ROOT/'empires-rex10/src/recomp/XlAudio.cpp').read_text(encoding='utf-8')
wrapper=audio[audio.index('extern "C" REX_FUNC(sub_82272BC0)'):audio.index('extern "C" REX_FUNC(sub_8225E2F8)')]
queue=audio[audio.index('extern "C" REX_FUNC(sub_82272890)'):audio.index('extern "C" REX_FUNC(sub_82272BC0)')]
native=''
for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
    m=re.search(r'DEFINE_REX_FUNC\(sub_82272BC0\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(encoding='utf-8'),re.S)
    if m:native=m[0].replace('DEFINE_REX_FUNC(sub_82272BC0)','DEFINE_REX_FUNC(__imp__sub_82272BC0)');break
assert native
# Prove the stance controls and installed program11 samples are donor-exact.
x=Archive('xl');mods=ROOT/'empires-gracia-test/runtime/mods/xl-roster';data=ROOT/'empires-gracia-test/game_files/data'
v=struct.unpack('>7If',(mods/'voice-bank.bin').read_bytes()[4:])
h=(data/'LINK_SEBANK.HDX').read_bytes();p,s=parse(h[v[1]*2048:(v[1]+v[2])*2048])
xh=next(x.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes()
for entry,selector,program in [(890,28,128),(892,29,140)]:
    b=x.get(entry);start=struct.unpack_from('>I',b,16)[0];at=start+16+290*32
    a=next(b[at+i*60:at+(i+1)*60] for i in range(140) if struct.unpack_from('>H',b,at+i*60+2)[0]==204)
    assert a[33]==13 and a[34]==(40 if selector==28 else 1)
    row=struct.unpack_from('>13I',x.data,0xDE90+(41+selector)*52)
    dp,ds=parse(xh[row[3]*2048:(row[3]+row[4])*2048])
    assert p[program+11][:12]==dp[11][:12] and p[program+11][16:]==dp[11][16:]
    installed=s[struct.unpack_from('<I',p[program+11],12)[0]]
    donor=ds[struct.unpack_from('<I',dp[11],12)[0]]
    assert installed[4:]==donor[4:]
    size=struct.unpack_from('<I',installed,68)[0]
    with (data/'LINK_SEBANK.BDX').open('rb') as f:
        f.seek(v[3]*2048+struct.unpack_from('<I',installed)[0]);wave=f.read(size)
    with next(x.path.parent.glob('*SEBANK.[bB][dD][xX]')).open('rb') as f:
        f.seek(row[5]*2048+struct.unpack_from('<I',donor)[0]);assert wave==f.read(size)

prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text(encoding='utf-8').split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')]
prefix=prefix.replace('uint16_t u16;','uint16_t u16;uint8_t u8;')
prefix+=r'''
uint32_t voice_program{},voice_owner{},queued{},globals{},last_cue{};
void __savegprlr_28(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=28;i<32;++i)put64(b,c.r1.u32-8*(33-i),r[i].u64);put32(b,c.r1.u32-8,c.r12.u32);}
void __restgprlr_28(PPCContext&c,uint8_t*b){auto*r=&c.r0;for(unsigned i=28;i<32;++i)r[i].u64=get64(b,c.r1.u32-8*(33-i));c.lr=get32(b,c.r1.u32-8);}
void sub_82272B10(PPCContext&c,uint8_t*){c.r3.u64=(c.r3.u32<<8)+c.r4.u32;}
void sub_82276048(PPCContext&,uint8_t*){++globals;}
void __imp__sub_82272890(PPCContext&c,uint8_t*){++queued;last_cue=c.r4.u32;c.r3.u64=1;}
extern "C" void sub_82272890(PPCContext&,uint8_t*);
void __imp__sub_82272BC0(PPCContext&,uint8_t*);
'''
tail=r'''
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*base=arena.data();unsigned cases=0;
for(unsigned program:{0u,80u,92u,104u,116u,128u,140u})for(unsigned actor:{0u,1u,2u,180u})for(unsigned bank:{0u,51u,203u})for(unsigned event:{0u,1u,10u,11u,12u}){
 std::fill(arena.begin(),arena.end(),0);queued=globals=last_cue=0;voice_program=program;voice_owner=actor;
 auto record=0x828318d0u+160+actor*256;put32(base,record+224,0x30000);
 PPCContext c{};c.r1.u64=0x10000;c.r3.u64=actor;c.r4.u64=(bank<<8)+event;c.r5.u64=0;
 sub_82272BC0(c,base);
 bool patched=(program==128||program==140)&&bank==0&&event==11;
 bool global=bank==0&&event==11&&!patched;
 bool accepted=!global&&bank!=203&&(!program||event<12);
 assert(globals==unsigned(global));assert(queued==unsigned(accepted));
 assert(get32(base,record+228)==unsigned(accepted));assert(c.r1.u32==0x10000);
 if(accepted&&program){assert(last_cue==512+program+event);assert(get32(base,record+244)==last_cue);}
 ++cases;
}
// The unpatched native path demonstrably misroutes literal event11 globally.
globals=queued=0;PPCContext c{};c.r1.u64=0x10000;c.r4.u64=11;__imp__sub_82272BC0(c,base);assert(globals==1&&queued==0);
std::cout<<"PASS: "<<cases<<" production/native stance queue cases; old-path failure reproduced; exact XL program11 recordings verified.\n";
}
'''
(out/'stance-voice-regression.cpp').write_text(prefix+native+queue+wrapper+tail)
print(out/'stance-voice-regression.cpp')

