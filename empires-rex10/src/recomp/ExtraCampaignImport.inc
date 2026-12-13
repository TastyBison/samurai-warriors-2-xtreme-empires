// New-campaign generation snapshots exactly415 stock records, reloads a base
// scenario, then copies selected generals back. Keep the two additional records
// in a separate temporary snapshot; never read beyond its64740-byte stock copy.
namespace {
thread_local bool extra_campaign_import{};
thread_local uint32_t extra_campaign_snapshots{};
uint32_t CampaignSnapshotStorage() {
  static const uint32_t address=REX_KERNEL_MEMORY()->SystemHeapAlloc(2*sw2e::officers::kRecordBytes);
  return address;
}
}
extern "C" REX_FUNC(sub_8222B8B8) {
  const bool previous=extra_campaign_import;
  const uint32_t previous_snapshots=extra_campaign_snapshots;
  extra_campaign_import=sw2e::officers::GraciaEnabled();extra_campaign_snapshots=0;
  __imp__sub_8222B8B8(ctx,base);
  extra_campaign_import=previous;extra_campaign_snapshots=previous_snapshots;
}
extern "C" REX_FUNC(sub_8222AC88) {
  __imp__sub_8222AC88(ctx,base);
  if(!extra_campaign_import) return;
  const uint32_t storage=CampaignSnapshotStorage();if(!storage) return;
  for(uint32_t id:{416u,417u}) if(const uint32_t record=sw2e::officers::ExtraRecord(id)) {
    std::memcpy(base+storage+(id-416)*156,base+record,156);
    extra_campaign_snapshots|=1u<<(id-416);
  }
}
void sw2e_extra_campaign_source(PPCRegister& source,PPCRegister& officer) {
  const uint32_t id=officer.u32;
  const uint32_t current=sw2e::officers::ExtraRecord(id);
  if(!current) return;
  // Even if allocation/capture failed, never leave an extra ID indexing the
  // end of the415-record source block. Its live private record is a safe fallback.
  source.u64=current;
  if(extra_campaign_import && (extra_campaign_snapshots&(1u<<(id-416))))
    source.u64=CampaignSnapshotStorage()+(id-416)*156;
}
void sw2e_extra_campaign_population(PPCRegister& count,PPCRegister& clan) {
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  for(uint32_t id:{416u,417u}) if(const uint32_t record=sw2e::officers::ExtraRecord(id)) {
    // Mirror the native loop's active flag and player-clan count, without
    // indexing either extra ID through the stock profile/progression arrays.
    REX_STORE_U16(record+72,1);
    if(REX_LOAD_U8(record+82)==clan.u32) count.u64=count.u32+1;
  }
}
// Native82169330 is an arithmetic validity test, not an array lookup. Feed
// its comparison a valid scalar only after recognizing an enabled extra ruler.
void sw2e_extra_clan_valid(PPCRegister& ruler) {
  if(sw2e::officers::ExtraRecord(ruler.u32)) ruler.u64=414;
}
// This utility accepts a record POINTER rather than an officer ID. Only admit
// our exact private records; a pointer past the stock pool remains invalid.
void sw2e_extra_fief_pointer_guard(PPCCRRegister& condition,PPCRegister& pointer) {
  for(uint32_t id:{416u,417u}) if(const uint32_t record=sw2e::officers::ExtraRecord(id))
    if(pointer.u32==record) {condition.lt=true;condition.eq=false;condition.gt=false;return;}
}

#include "recomp/ExtraCampaignMenuHooks.inc"
