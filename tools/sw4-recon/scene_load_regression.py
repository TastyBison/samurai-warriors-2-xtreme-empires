"""Exercise actual SW4 scene hooks against independent preload/parse phases."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-sw4-ujiyasu/captures/crash-2151'


def extract(text,marker):
    start=text.index(marker);brace=text.index('{',start);depth=1;end=brace+1
    while depth:
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[start:end]


PREFIX=r'''
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <stdexcept>
union Reg {uint64_t u64{};uint32_t u32;};
struct PPCContext {Reg r3,r4,r5,r6;uint64_t lr{},nonvolatile{};};
#define REX_FUNC(name) void name(PPCContext& ctx,uint8_t* base)
#define REXLOG_WARN(...) ((void)0)
#define REXLOG_ERROR(...) ((void)0)
std::array<uint8_t,0x10000> arena{};
constexpr uint32_t body=0x1000+65*160;
uint32_t read32(uint32_t at){return uint32_t(arena[at])<<24|uint32_t(arena[at+1])<<16|uint32_t(arena[at+2])<<8|arena[at+3];}
void write32(uint32_t at,uint32_t v){for(int i=0;i<4;++i)arena[at+i]=uint8_t(v>>(24-i*8));}
#define REX_LOAD_U32(at) read32(at)
namespace sw2e::xl {
enum class Pool {body};
struct Storage {std::array<uint32_t,8> pools{0x1000};};
bool enabled=true;
bool Extended(){return enabled;}
const Storage& Assets(){static const Storage s;return s;}
}
bool fail_load=false;
int loads{},parses{},bad_parses{};
void __imp__sub_8215C7C8(PPCContext& ctx,uint8_t*){ctx.r3.u64=0x1111;ctx.lr=0x2222;}
void __imp__sub_8215CB10(PPCContext& ctx,uint8_t*){ctx.r3.u64=0x3333;ctx.lr=0x4444;}
void sub_8222F268(PPCContext& ctx,uint8_t*){
 if(ctx.r3.u32!=65 || ctx.r5.u32!=1)throw std::runtime_error("bad load args");
 ++loads;
 if(!read32(body+24)&&!fail_load){write32(body,0x1110);write32(body+4,0x2220);}
 ctx.r3.u64=0xdead;ctx.r4.u64=0xbeef;ctx.lr=0xbad;
}
void sub_8222F3B8(PPCContext& ctx,uint8_t*){
 if(ctx.r3.u32!=65 || ctx.r4.u32!=1)throw std::runtime_error("bad parse args");
 if(!read32(body+24)){
  if(!read32(body)||!read32(body+4)){++bad_parses;throw std::runtime_error("null texture stream");}
  ++parses;write32(body+24,1);write32(body,0);write32(body+4,0);
 }
 ctx.r3.u64=0xdead;ctx.r4.u64=0xbeef;ctx.lr=0xbad;
}
void check(bool okay){if(!okay)throw std::runtime_error("regression check failed");}
'''

SUFFIX=r'''
int main(){
 PPCContext old{};old.r3.u64=65;old.r4.u64=1;bool reproduced=false;
 try{sub_8222F3B8(old,arena.data());}catch(const std::runtime_error&){reproduced=true;}
 check(reproduced&&bad_parses==1);
 int cases=0;
 for(int seed=0;seed<32;++seed)for(int mode=0;mode<6;++mode){
  arena.fill(0);loads=parses=bad_parses=0;fail_load=mode==2;sw2e::xl::enabled=mode!=5;
  PPCContext ctx{};ctx.r3.u64=seed;ctx.r4.u64=seed+7;ctx.r5.u64=seed+19;ctx.r6.u64=seed+31;ctx.nonvolatile=0x12340000+seed;
  if(mode==1)sub_8215C7C8(ctx,arena.data());
  if(mode==3)write32(body+24,1);
  if(mode==4){sub_8215C7C8(ctx,arena.data());arena.fill(0);}
  PPCContext expected=ctx;__imp__sub_8215CB10(expected,arena.data());
  sub_8215CB10(ctx,arena.data());
  check(std::memcmp(&ctx,&expected,sizeof(ctx))==0);
  check(!bad_parses);
  check(parses==((mode==2||mode==3||mode==5)?0:1));
  if(mode!=2){sub_8215CB10(ctx,arena.data());check(!bad_parses);}
  ++cases;
 }
 std::cout<<"PASS: old parse-only path reproduces null stream; "<<cases<<" production-hook lifecycle/context cases pass\n";
}
'''


def main():
    source=(ROOT/'empires-sw4-ujiyasu/src/recomp/XlExtended.cpp').read_text(encoding='utf-8')
    hooks='\n'.join(extract(source,'extern "C" REX_FUNC('+name+')')
                    for name in ('sub_8215C7C8','sub_8215CB10'))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'scene-load-regression.cpp').write_text(PREFIX+hooks+SUFFIX,encoding='utf-8')
    print(OUT/'scene-load-regression.cpp')


if __name__=='__main__':main()
