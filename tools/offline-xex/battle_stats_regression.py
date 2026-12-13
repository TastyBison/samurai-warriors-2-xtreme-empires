"""Compile the actual battle-stat logger and wrappers with synthetic native data."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-rex10/captures/2026-12-04/battle-stats'
s=(ROOT/'empires-rex10/src/recomp/BattleStatsDiagnostics.cpp').read_text()
source=s[s.index('namespace sw2e::hooks {'):]
prefix=r'''
#include <windows.h>
#include <array>
#include <atomic>
#include <bit>
#include <chrono>
#include <cstring>
#include <fstream>
#include <mutex>
#include <cassert>
#include <filesystem>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
bool enabled=false;
unsigned queries=0,calls=0;
#define REXCVAR_GET(name) enabled
#define REXLOG_WARN(...) ((void)0)
union Reg {uint64_t u64{};uint32_t u32;};
struct PPCContext {Reg r1,r3,r4;uint64_t lr{};};
#define REX_FUNC(name) void name(PPCContext& ctx,uint8_t* base)
std::vector<std::pair<uint32_t,size_t>> regions;
namespace sw2e::hooks {
bool GuestRangeIsCommitted(uint8_t*,uint32_t a,size_t n,bool){
 ++queries;for(auto [start,size]:regions)if(a>=start && uint64_t(a)+n<=uint64_t(start)+size)return true;return false;
}
}
void put16(uint8_t*b,uint32_t a,unsigned v){b[a]=uint8_t(v>>8);b[a+1]=uint8_t(v);}
void put32(uint8_t*b,uint32_t a,uint32_t v){put16(b,a,v>>16);put16(b,a+2,v);}
void putfloat(uint8_t*b,uint32_t a,float v){put32(b,a,std::bit_cast<uint32_t>(v));}
void native_return(PPCContext&c){++calls;c.r3.u64=0x99999999;c.r4.u64=0x88888888;c.r1.u64=0x77777777;c.lr=0x66666666;}
void __imp__sub_823175B8(PPCContext&c,uint8_t*){native_return(c);}
void __imp__sub_82318A60(PPCContext&c,uint8_t*b){put16(b,c.r4.u32+84,123);native_return(c);}
void __imp__sub_82140770(PPCContext&c,uint8_t*b){put16(b,c.r4.u32+138,500);native_return(c);}
'''
main=r'''
std::vector<std::vector<std::string>> rows(){
 std::ifstream f("battle-officer-stats.csv");std::vector<std::vector<std::string>> result;std::string line;
 while(std::getline(f,line)){std::stringstream in(line);std::string field;std::vector<std::string> row;while(std::getline(in,field,','))row.push_back(field);result.push_back(row);}return result;
}
int main(){
 std::filesystem::create_directory("harness-output");std::filesystem::current_path("harness-output");
 std::filesystem::remove("battle-officer-stats.csv");
 auto*base=static_cast<uint8_t*>(VirtualAlloc(nullptr,0x83000000ull,MEM_RESERVE,PAGE_NOACCESS));assert(base);
 for(uint32_t a:{0x10000u,0x20000u,0x8266A000u,0x828FC000u,0x82900000u}){
  assert(VirtualAlloc(base+a,4096,MEM_COMMIT,PAGE_READWRITE)==base+a);regions.emplace_back(a,4096);
 }
 constexpr uint32_t ids=0x82900CA8,profile=0x828FC590,g=0x8266A568;
 for(unsigned i=0;i<16;++i)put16(base,ids+i*2,65535);
 put16(base,ids,221);put16(base,ids+(8+2)*2,169);
 for(unsigned index:{0u,39u}){put16(base,profile+index*30,index);put16(base,profile+index*30+4,300);put16(base,profile+index*30+14,51);put16(base,profile+index*30+16,74);}
 base[g+37]=3;put32(base,g+588,7);put32(base,g+592,19);putfloat(base,g+596,2.025f);putfloat(base,g+600,1.13f);putfloat(base,g+604,1.13f);
 put32(base,0x829008E4,12000);put32(base,0x829008E8,24000);
 auto unit=[&](uint32_t u,unsigned side,unsigned slot,uint32_t flags){base[u+117]=uint8_t(slot);base[u+121]=uint8_t(side);put32(base,u+128,flags);put16(base,u+76,600);put16(base,u+84,100);put16(base,u+86,90);};
 unit(0x10000,0,0,0x800);unit(0x10100,1,2,0x10000000);unit(0x10200,1,2,0x20001);
 for(auto a:{0x20000u,0x20100u}){put16(base,a+128,734);put16(base,a+130,700);put16(base,a+140,227);putfloat(base,a+152,1.0f);putfloat(base,a+156,1.0f);put32(base,a+184,0x81);}
 auto ctx=[](uint32_t u,uint32_t a){PPCContext c{};c.r3.u32=u;c.r4.u32=a;return c;};
 sw2e::stats::Initialize();
 for(unsigned i=0;i<10000;++i){auto c=ctx(0x10000,0x20000);sub_82140770(c,base);}
 assert(queries==0 && !std::filesystem::exists("battle-officer-stats.csv"));
 // Simulate the real failing route: no call to StateBattleInitialize/BeginBattle.
 enabled=true;
 auto c=ctx(0,0);sub_823175B8(c,base);LogStatsProfiles(base);
 auto check=[&](auto wrapper,uint32_t u,uint32_t a){
  auto c=ctx(u,a),expected=c;wrapper==sub_82140770?__imp__sub_82140770(expected,base):__imp__sub_82318A60(expected,base);
  std::array<uint8_t,4096> expected_units{},expected_actors{};std::memcpy(expected_units.data(),base+0x10000,4096);std::memcpy(expected_actors.data(),base+0x20000,4096);
  wrapper(c,base);assert(std::memcmp(&c,&expected,sizeof(c))==0);
  assert(std::memcmp(expected_units.data(),base+0x10000,4096)==0 && std::memcmp(expected_actors.data(),base+0x20000,4096)==0);
 };
 check(sub_82318A60,0,0x10000);check(sub_82318A60,0,0x10100);
 // A soldier actor belonging to an officer group must not consume that officer's row.
 base[0x20100+127]=1;put32(base,0x20100+184,1);LogStatsUnit(base,0x10100,0x20100);assert(actor_seen==0);
 base[0x20100+127]=0;put32(base,0x20100+184,0x81);
 check(sub_82140770,0x10000,0x20000);check(sub_82140770,0x10100,0x20100);
 // Ordinary soldiers, malformed pointers and repeated officer loads add no rows.
 check(sub_82140770,0x10200,0x20100);
 LogStatsUnit(base,0);LogStatsUnit(base,0xfffffff0);
 for(unsigned i=0;i<10000;++i)LogStatsUnit(base,0x10000,0x20000);
 auto output=rows();assert(output.size()==7);for(auto&r:output)assert(r.size()==34);
 assert(output[1][2]=="roster_profile" && output[1][5]=="221");
 assert(output[2][5]=="169" && output[2][3]=="1" && output[2][4]=="2");
 assert(output[3][2]=="unit_ready" && output[3][13]=="123" && output[3][17]=="-1");
 assert(output[5][2]=="actor_final" && output[5][17]=="500" && output[5][18]=="227");
 assert(output[5][26]=="3" && output[5][27]=="7" && output[5][28]=="19");
 assert(output[5][32]=="12000" && output[5][33]=="24000");
 sw2e::stats::EndBattle();unsigned stopped_queries=queries;
 for(unsigned i=0;i<10000;++i)LogStatsUnit(base,0x10000,0x20000);
 assert(queries==stopped_queries && rows().size()==7);
 c=ctx(0,0);sub_823175B8(c,base);check(sub_82140770,0x10100,0x20100);
 output=rows();assert(output.size()==10 && output.back()[1]=="2");
 sw2e::stats::EndBattle();check(sub_82140770,0x10100,0x20100);
 output=rows();assert(output.size()==13 && output.back()[1]=="3");
 VirtualFree(base,0,MEM_RELEASE);
 std::cout<<"PASS: production logger/wrappers record both armies, native post-init values, distinct profile/unit/actor fields, flags and scaling; once-per-officer dedup; resets each battle; no guest/register changes; disabled/stopped modes make zero memory queries; ordinary soldiers excluded.\n";
}
'''
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'battle-stats-regression.cpp').write_text(prefix+source+'\n'+main)
print(OUT/'battle-stats-regression.cpp')
