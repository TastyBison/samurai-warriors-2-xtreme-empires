#include "generated/default/samurai_warriors_2_empires_init.h"
#include "recomp/AdditionalOfficerSlots.h"
#include <rex/cvar.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>
#if REX_PLATFORM_WIN32
#include <windows.h>
#endif

REXCVAR_DEFINE_BOOL(sw2e_gracia_slot,false,"SM2/XL",
                    "Enable the experimental additional Gracia officer record");

REXCVAR_DEFINE_BOOL(sw2e_yoshimoto_slot,false,"SM2/XL",
                    "Enable additional XL Yoshimoto alongside Gracia");
REXCVAR_DECLARE(bool,sw2e_xl_test_all_six);

namespace sw2e::hooks {
bool GuestRangeIsCommitted(uint8_t* base,uint32_t address,size_t size,bool writable);
}

namespace sw2e::officers {
namespace {
struct ExtraStorage { uint32_t address{},name{}; Record defaults{}; };
ExtraStorage LoadStorage(uint32_t officer,const char* path,const char* name) {
  ExtraStorage out;
  std::array<uint8_t,8+kRecordBytes> data{};
  std::ifstream input(path,std::ios::binary|std::ios::ate);
  if(!input || input.tellg()!=std::streampos(data.size())) return out;
  input.seekg(0);input.read(reinterpret_cast<char*>(data.data()),data.size());
  const uint32_t unit=officer==kGracia?595:596;
  if(!input || std::memcmp(data.data(),"XGOD\0\0\0\1",8) ||
     !ValidGraciaRecord(std::span(data).subspan(8),unit)) return out;
  std::memcpy(out.defaults.data(),data.data()+8,kRecordBytes);
  auto* memory=REX_KERNEL_MEMORY();
  const uint32_t address=memory->SystemHeapAlloc(kRecordBytes+32);
  if(address<=officer*kRecordBytes) return ExtraStorage{};
  out.address=address;out.name=address+kRecordBytes;
  auto* base=memory->virtual_membase();
  std::memcpy(base+address,out.defaults.data(),kRecordBytes);
  std::memcpy(base+out.name,name,std::strlen(name)+1);
  REXLOG_WARN("SM2 XL extra officer{} allocated; native sentinel415 preserved",officer);
  return out;
}
ExtraStorage& Storage(uint32_t officer=kGracia) {
  if(officer==kYoshimoto) {
    static ExtraStorage yoshimoto=LoadStorage(kYoshimoto,"mods/yoshimoto/default-officer.bin","Yoshimoto Imagawa");
    return yoshimoto;
  }
  static ExtraStorage gracia=LoadStorage(kGracia,"mods/gracia/default-officer.bin","Gracia");
  return gracia;
}
std::filesystem::path SidecarPath(std::span<const uint8_t> native,uint32_t officer=kGracia) {
  std::ostringstream filename;filename<<std::hex<<std::setfill('0')<<std::setw(16)<<SnapshotKey(native)<<".bin";
  return std::filesystem::path(officer==kGracia?"mods/gracia/campaign-slots":"mods/yoshimoto/campaign-slots")/filename.str();
}
std::vector<uint8_t> ReadSidecar(const std::filesystem::path& path) {
  constexpr size_t size=8+kNativeSnapshotBytes+kRecordBytes;
  std::ifstream file(path,std::ios::binary|std::ios::ate);
  if(!file || file.tellg()!=std::streampos(size)) return {};
  std::vector<uint8_t> bytes(size);file.seekg(0);
  if(!file.read(reinterpret_cast<char*>(bytes.data()),bytes.size())) return {};
  return bytes;
}
void ResetExtra(uint8_t* base) {
  for(uint32_t officer:{kGracia,kYoshimoto}) if(const uint32_t record=ExtraRecord(officer))
    std::memcpy(base+record,Storage(officer).defaults.data(),kRecordBytes);
}
void SaveOneExtra(std::span<const uint8_t> native,uint8_t* base,uint32_t officer) {
  const uint32_t record=ExtraRecord(officer);if(!record || native.empty()) return;
  Record current{};std::memcpy(current.data(),base+record,kRecordBytes);
  const auto bytes=PackSidecar(native,current,officer==kGracia?595:596);if(bytes.empty()) return;
  const auto path=SidecarPath(native,officer);std::error_code error;
  std::filesystem::create_directories(path.parent_path(),error);
  if(error) {REXLOG_ERROR("SM2 Gracia: could not create private campaign directory");return;}
  if(std::filesystem::exists(path,error)) {
    const auto existing=ReadSidecar(path);Record ignored{};
    if(!UnpackSidecar(existing,native,ignored,officer==kGracia?595:596)) {
      REXLOG_ERROR("SM2 Gracia: refusing to overwrite mismatched or damaged campaign sidecar");return;
    }
  }
  auto temporary=path;temporary+=".tmp";
  {
    std::ofstream file(temporary,std::ios::binary|std::ios::trunc);
    if(!file.write(reinterpret_cast<const char*>(bytes.data()),bytes.size()) || !file.flush()) {
      REXLOG_ERROR("SM2 Gracia: could not write private officer save");return;
    }
  }
#if REX_PLATFORM_WIN32
  const bool replaced=MoveFileExW(temporary.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
#else
  std::filesystem::rename(temporary,path,error);const bool replaced=!error;
#endif
  if(!replaced) REXLOG_ERROR("SM2 Gracia: could not commit private officer save");
}
void RestoreOneExtra(std::span<const uint8_t> native,uint8_t* base,uint32_t officer) {
  const uint32_t address=ExtraRecord(officer);if(!address || native.empty()) return;
  std::memcpy(base+address,Storage(officer).defaults.data(),kRecordBytes);
  const auto bytes=ReadSidecar(SidecarPath(native,officer));
  if(bytes.empty()) return; // An existing stock save starts with Gracia's defaults.
  Record restored{};
  if(UnpackSidecar(bytes,native,restored,officer==kGracia?595:596)) std::memcpy(base+address,restored.data(),kRecordBytes);
  else REXLOG_ERROR("SM2 Gracia: private officer save rejected; defaults retained");
}
void SaveExtra(std::span<const uint8_t> native,uint8_t* base) {
  for(uint32_t officer:{kGracia,kYoshimoto}) SaveOneExtra(native,base,officer);
}
void RestoreExtra(std::span<const uint8_t> native,uint8_t* base) {
  for(uint32_t officer:{kGracia,kYoshimoto}) RestoreOneExtra(native,base,officer);
}
std::vector<uint8_t> Snapshot(uint8_t* base,uint32_t address) {
  if(!REXCVAR_GET(sw2e_gracia_slot) ||
     !sw2e::hooks::GuestRangeIsCommitted(base,address,kNativeSnapshotBytes,false)) return {};
  return std::vector<uint8_t>(base+address,base+address+kNativeSnapshotBytes);
}
}

uint32_t ExtraRecord(uint32_t officer) {
  if(officer==kGracia) return GraciaEnabled()?Storage(officer).address:0;
  if(officer==kYoshimoto) return YoshimotoEnabled()?Storage(officer).address:0;
  return 0;
}
bool YoshimotoEnabled() {return REXCVAR_GET(sw2e_yoshimoto_slot) && GraciaEnabled();}
bool GraciaEnabled() {return REXCVAR_GET(sw2e_gracia_slot);}
uint32_t ExtraName(uint32_t officer) {
  return ExtraRecord(officer)?Storage(officer).name:0;
}
uint32_t ExtraPoolBase(PPCContext& ctx) {
  // Native accessors still do record=pool+ID*156. Redirect ONLY an audited
  // accessor call for416 to a biased base; never relocate the stock pool.
  const uint32_t record=ExtraRecord();if(!record) return 0;
  uint32_t extra_id=kInvalid;
  switch(uint32_t(ctx.lr)) {
#include "recomp/GraciaPoolRoutes.inc"
  // The pointer-based fief setter is not matched by the ordinary scalar-accessor
  // generator. Use the same biased base to retain its native index validation.
  // Role sorting reads candidate IDs, not native record-array positions.
  case 0x821650B0: extra_id=ctx.r28.u32; break;
  case 0x821650DC: extra_id=ctx.r31.u32; break;
  case 0x82163938: extra_id=ctx.r31.u32==record?kGracia:(ctx.r31.u32==ExtraRecord(kYoshimoto)?kYoshimoto:kInvalid); break;
  default:break;
  }
  const uint32_t selected=ExtraRecord(extra_id);
  return selected?selected-extra_id*kRecordBytes:0;
}
}

extern "C" REX_FUNC(sub_8217D640) {
  if(const uint32_t pool=sw2e::officers::ExtraPoolBase(ctx)) {ctx.r3.u64=pool;return;}
  __imp__sub_8217D640(ctx,base);
}
extern "C" REX_FUNC(sub_8217D6E8) {
  __imp__sub_8217D6E8(ctx,base);
  sw2e::officers::ResetExtra(base);
}
extern "C" REX_FUNC(sub_8217DB90) {
  const uint32_t buffer=ctx.r3.u32;
  __imp__sub_8217DB90(ctx,base);
  const auto native=sw2e::officers::Snapshot(base,buffer);
  sw2e::officers::SaveExtra(native,base);
}
extern "C" REX_FUNC(sub_8217DA98) {
  const auto native=sw2e::officers::Snapshot(base,ctx.r3.u32);
  __imp__sub_8217DA98(ctx,base);
  sw2e::officers::RestoreExtra(native,base);
}
// All English display-name forms resolve416 explicitly. Source XL name-table
// indices are not interchangeable with Empires' name or custom-name indices.
extern "C" REX_FUNC(sub_821657A0) {
  if(const uint32_t name=sw2e::officers::ExtraName(ctx.r3.u32)) {ctx.r3.u64=name;return;}
  __imp__sub_821657A0(ctx,base);
}
extern "C" REX_FUNC(sub_82161920) {
  if(const uint32_t name=sw2e::officers::ExtraName(ctx.r3.u32)) {ctx.r3.u64=name;return;}
  __imp__sub_82161920(ctx,base);
}
extern "C" REX_FUNC(sub_82161998) {
  if(const uint32_t name=sw2e::officers::ExtraName(ctx.r3.u32)) {ctx.r3.u64=name;return;}
  __imp__sub_82161998(ctx,base);
}
extern "C" REX_FUNC(sub_821A00B0) {
  //821FF770 builds the selectable stock list only for officers whose profile
  //availability bit this accessor returns. Gracia requires no profile unlock.
  //Never address its native400-bit array with the additional officer ID.
  if(sw2e::officers::ExtraRecord(ctx.r3.u32) ||
     (REXCVAR_GET(sw2e_xl_test_all_six) && (ctx.r3.u32==92 || ctx.r3.u32==93))) {
    ctx.r3.u64=1;return;
  }
  __imp__sub_821A00B0(ctx,base);
}

#include "recomp/GraciaSlotHooks.inc"
