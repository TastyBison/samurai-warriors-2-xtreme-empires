"""Compare production Musou adapters with bounded native emitter/timestep paths.

Reads local donor assets, generates a synthetic-memory fixture; never launches
or changes the game. Vector position setup is outside the voice cue fixture.
"""
from pathlib import Path
import re, struct
from xl_roster_inventory import Archive, ROOT
from prepare_xl_voices import parse

OUT=ROOT/'empires-rex10/captures/2026-12-14/musou-voice-step'
OUT.mkdir(parents=True,exist_ok=True)

def native(name,directory='empires-rex10/generated/default'):
    for p in (ROOT/directory).glob('*recomp.*.cpp'):
        m=re.search(r'DEFINE_REX_FUNC\(sub_'+name+r'\) \{.*?(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
        if m:
            return re.sub(r"^\s*sw2e_xl_(?:projectile_step|musou_voice_cue)\(ctx[^;]*;\n", "", m[0], flags=re.M)
    raise AssertionError(name)

def instruction(source,comment):
    start=source.index('// '+comment+'\n')
    return source[start:source.index('\n\t// ',start+3)]+'\n'

# Validate both installed Musou recordings against each character's donor bank.
x=Archive('xl');runtime=ROOT/'empires-xl/runtime';data=ROOT/'empires-xl/game_files/data'
v=struct.unpack('>7If',(runtime/'mods/xl-roster/voice-bank.bin').read_bytes()[4:])
h=(data/'LINK_SEBANK.HDX').read_bytes();p,s=parse(h[v[1]*2048:(v[1]+v[2])*2048])
xh=next(x.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes()
for selector,program in [(26,80),(27,92),(30,104),(31,116),(28,128),(29,140)]:
    row=struct.unpack_from('>13I',x.data,0xDE90+(41+selector)*52)
    dp,ds=parse(xh[row[3]*2048:(row[3]+row[4])*2048])
    for event in (5,6):
        installed_program=p[program+event];donor_program=dp[event]
        assert installed_program[:12]==donor_program[:12] and installed_program[16:]==donor_program[16:]
        installed=s[struct.unpack_from('<I',installed_program,12)[0]]
        donor=ds[struct.unpack_from('<I',donor_program,12)[0]]
        assert installed[4:]==donor[4:]
        size=struct.unpack_from('<I',installed,68)[0]
        with (data/'LINK_SEBANK.BDX').open('rb') as f:
            f.seek(v[3]*2048+struct.unpack_from('<I',installed)[0]);wave=f.read(size)
        with next(x.path.parent.glob('*SEBANK.[bB][dD][xX]')).open('rb') as f:
            f.seek(row[5]*2048+struct.unpack_from('<I',donor)[0]);assert wave==f.read(size)
assert struct.unpack_from('>f',x.rdata,0x8800AC4C-x.rbase)[0]==struct.unpack('f',struct.pack('f',0.00001))[0]
assert struct.unpack_from('>f',x.data,0x884ADC20-x.dbase)[0]==1.0

audio=(ROOT/'empires-rex10/src/recomp/XlAudio.cpp').read_text(encoding='utf-8')
voice=audio[audio.index('void sw2e_xl_musou_voice_cue('):audio.index('extern "C" REX_FUNC(sub_8225EAC0)')]
roster=(ROOT/'empires-rex10/src/recomp/XlRoster.cpp').read_text(encoding='utf-8')
step=roster[roster.index('void sw2e_xl_projectile_step('):roster.index('// These hooks run immediately')]
banks=roster[roster.index('uint32_t ProjectileBank('):roster.index('uint32_t PrivateProjectile(')]
ns=native('82132A48');donor=native('881424E8','sw2xl-recomp-main/generated/sw2xl_us')
ns=ns[ns.index('// lwz r11,136(r31)'):ns.index('// cmplwi cr6,r11,0',ns.index('// fmuls f25,f0,f1'))]
ds=donor[donor.index('// lwz r27,112(r31)'):donor.index('// stfs f26,604(r1)')]
# Native load -> cancellation store -> delayed positional descriptor copy.
nv=native('822743B0')
voice_path=''.join(instruction(nv,c) for c in ['rlwinm r11,r6,8,0,23','add r11,r11,r26'])
voice_path+='if(patched)sw2e_xl_musou_voice_cue(ctx.r11);\n'+instruction(nv,'stw r11,0(r29)')
voice_path+='for(unsigned slot=0;slot<2;++slot){ctx.r6.u64=0x30000+slot*32;\n'
voice_path+=instruction(nv,'lwz r4,0(r29)')+'ctx.r3=ctx.r6;sub_82272A20(ctx,base);\n'
voice_path+=''.join(instruction(nv,c) for c in ['stw r3,16(r6)','stw r4,20(r6)'])+'}\n'

prefix=(ROOT/'tools/offline-xex/gracia_slot_regression.py').read_text().split("PREFIX=r'''",1)[1].split("'''",1)[0]
prefix=prefix[:prefix.index('namespace sw2e::hooks')]
prefix=prefix.replace('uint16_t u16;','uint16_t u16;uint8_t u8;float f32;double f64;')
prefix=prefix.replace('PPCCRRegister cr6;','PPCCRRegister cr0,cr6;struct {void disableFlushMode(){}}fpscr;PPCRegister f0,f1,f22,f25,f26;')
prefix=prefix.replace('template<class T>void compare(T a,T b,const XER&)','template<class T>void compare(T a,T b,const XER& = XER{})')
prefix+='''
uint32_t voice_program{},voice_owner{};
bool extended=true,gracia=true,yoshimoto=true,sw2e_xl_roster=true,sw2e_xl_projectiles=true;
namespace sw2e::xl {bool Extended(){return extended;}}
namespace sw2e::officers {bool GraciaEnabled(){return gracia;}bool YoshimotoEnabled(){return yoshimoto;}}
'''
fixture=prefix+banks+voice+step+native('82272A20')
fixture+='void NativeVoice(PPCContext&ctx,uint8_t*base,bool patched){'+voice_path+'}\n'
fixture+='void NativeStep(PPCContext&ctx,uint8_t*base,bool patched){PPCRegister temp{};'+ns.replace('// fmuls f25,f0,f1','if(patched)sw2e_xl_projectile_step(ctx.f0,ctx.r31);\n\t// fmuls f25,f0,f1')+'}\n'
fixture+='void DonorStep(PPCContext&ctx,uint8_t*base){PPCRegister temp{};'+ds+'}\n'
fixture+=r'''
int main(){SetErrorMode(SEM_NOGPFAULTERRORBOX);auto*base=arena.data();unsigned voices=0,steps=0;
for(unsigned program:{0u,80u,92u,104u,116u,128u,140u})for(unsigned bank:{0u,26u,51u})for(unsigned event:{5u,6u}){
 std::fill(arena.begin(),arena.end(),0);voice_program=program;
 put32(base,0x828318d0+95568,310); // native next positional-emitter index
 PPCContext c{};c.r29.u64=0x20000;c.r6.u64=bank;c.r26.u64=event;
 NativeVoice(c,base,true);voice_program=0; // playback happens after scope ends
 const unsigned expected=program?512+program+event:(bank<<8)+event;
 assert(get32(base,0x20000)==expected);
 for(unsigned slot=0;slot<2;++slot){auto descriptor=0x30000+slot*32;assert(get32(base,descriptor+20)==expected);assert(get32(base,descriptor+16)==310+slot);}
 ++voices;
}
// Reproduce the old deferred path: clearing voice scope leaves the stock cue.
voice_program=128;put32(base,0x828318d0+95568,310);PPCContext old{};old.r29.u64=0x20000;old.r26.u64=5;NativeVoice(old,base,false);assert(get32(base,0x30000+20)==5);
PPCRegister unrelated{};unrelated.u64=11;sw2e_xl_musou_voice_cue(unrelated);assert(unrelated.u32==11);
constexpr unsigned actor=0x8000,state=0x9000,bullet=0xA000;
put32(base,actor+980,state);put32(base,bullet+136,actor);
put32(base,0x8800ac4c,std::bit_cast<uint32_t>(0.00001f));
for(unsigned motion:{104u,105u,112u,113u,114u,115u})for(unsigned id:{0u,93u,255u})for(float scale:{-1.f,0.f,0.000001f,0.00001f,0.1f,0.5f,1.f,2.f})for(float outer:{0.f,0.25f,1.f}){
 base[state+28]=uint8_t(motion);const auto bank=ProjectileBank(motion);assert(bank);
 put32(base,bullet+112,bank+16+id*72);put32(base,actor+1308,std::bit_cast<uint32_t>(scale));put32(base,actor+1340,std::bit_cast<uint32_t>(scale));
 put32(base,0x825193f0,std::bit_cast<uint32_t>(1.f));put32(base,0x884adc20,std::bit_cast<uint32_t>(1.f));
 PPCContext a{},b{};a.r31.u64=b.r31.u64=bullet;a.r1.u64=b.r1.u64=0x10000;a.f1.f64=b.f1.f64=outer;
 NativeStep(a,base,true);DonorStep(b,base);assert(a.f25.f64==b.f26.f64);++steps;
 if(motion==114&&id==0&&scale==0&&outer==1){auto unpatched=a;NativeStep(unpatched,base,false);assert(unpatched.f25.f64==0&&a.f25.f64==1);}
}
// Scope boundaries: stock/misaligned/out-of-bank prototype, disabled options,
// missing owner/state, disabled extra slots and non-XL motions stay native.
base[state+28]=114;auto bank=ProjectileBank(114);PPCRegister bulletreg{};bulletreg.u64=bullet;
for(unsigned scenario=0;scenario<11;++scenario){
 extended=gracia=yoshimoto=sw2e_xl_roster=sw2e_xl_projectiles=true;
 base[state+28]=114;put32(base,bullet+136,actor);put32(base,actor+980,state);put32(base,bullet+112,bank+16);
 switch(scenario){case 0:put32(base,bullet+112,0x4000);break;case 1:put32(base,bullet+112,bank+17);break;case 2:put32(base,bullet+112,bank+16+256*72);break;case 3:sw2e_xl_roster=false;break;case 4:sw2e_xl_projectiles=false;break;case 5:extended=false;break;case 6:gracia=false;break;case 7:put32(base,bullet+136,0);break;case 8:put32(base,actor+980,0);break;case 9:base[state+28]=0;break;case 10:yoshimoto=false;base[state+28]=115;break;}
 PPCRegister scale{};scale.f64=0;sw2e_xl_projectile_step(scale,bulletreg);assert(scale.f64==0);++steps;
}
std::cout<<"PASS: "<<voices<<" native deferred voice cases; 12 donor-exact Musou recordings; "<<steps<<" production/native XL timestep and scope cases; both old failures reproduced.\n";
}
'''
(OUT/'musou-voice-step-regression.cpp').write_text(fixture)
print(OUT/'musou-voice-step-regression.cpp')
