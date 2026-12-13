#pragma once
#include <array>
#include <cstdint>
#include <cstring>
#include <span>
#include <vector>

namespace sw2e::officers {
inline constexpr uint32_t kGracia = 416;
inline constexpr uint32_t kYoshimoto = 417;
inline constexpr uint32_t kInvalid = 415;
inline constexpr uint32_t kRecordBytes = 156;
// Native8217DB90:25*8 territory bytes,415*84 mutable officer bytes,
// followed by3000 clan bytes. Never extend this block in place.
inline constexpr uint32_t kNativeSnapshotBytes = 25*8 + 415*84 + 3000;
using Record = std::array<uint8_t,kRecordBytes>;
uint32_t ExtraRecord(uint32_t officer=kGracia);
bool YoshimotoEnabled();
bool GraciaEnabled();
uint32_t ExtraName(uint32_t officer);

inline bool ValidGraciaRecord(std::span<const uint8_t> record,uint32_t unitbase=595) {
  return record.size()==kRecordBytes && (uint32_t(record[0])*256+record[1])==unitbase && // unitbase595
         (record[80]&127)<=3 && record[82]<=25 && record[84]<=19 &&
         record[89]<=250 && record[90]<=250;
}

// Sidecars retain the complete native snapshot as an identity check. Even if
// two filename hashes collide, a different campaign is never silently loaded.
inline std::vector<uint8_t> PackSidecar(std::span<const uint8_t> native,
                                        const Record& record,uint32_t unitbase=595) {
  if(native.size()!=kNativeSnapshotBytes || !ValidGraciaRecord(record,unitbase)) return {};
  constexpr uint8_t header[]{'X','G','S','1',0,0,0,1};
  std::vector<uint8_t> result(std::begin(header),std::end(header));
  result.insert(result.end(),native.begin(),native.end());
  result.insert(result.end(),record.begin(),record.end());
  return result;
}
inline bool UnpackSidecar(std::span<const uint8_t> sidecar,
                           std::span<const uint8_t> native,Record& result,uint32_t unitbase=595) {
  constexpr uint8_t header[]{'X','G','S','1',0,0,0,1};
  if(native.size()!=kNativeSnapshotBytes ||
     sidecar.size()!=sizeof(header)+kNativeSnapshotBytes+kRecordBytes ||
     std::memcmp(sidecar.data(),header,sizeof(header)) ||
     std::memcmp(sidecar.data()+sizeof(header),native.data(),native.size())) return false;
  const auto record=sidecar.subspan(sizeof(header)+native.size());
  if(!ValidGraciaRecord(record,unitbase)) return false;
  std::memcpy(result.data(),record.data(),result.size());
  return true;
}
// File naming is an index only; UnpackSidecar's exact byte comparison is the
// authority. No std::hash implementation-dependent filenames across builds.
inline uint64_t SnapshotKey(std::span<const uint8_t> native) {
  uint64_t value=14695981039346656037ull;
  for(uint8_t byte:native) value=(value^byte)*1099511628211ull;
  return value;
}
}
