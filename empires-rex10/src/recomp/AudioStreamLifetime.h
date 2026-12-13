#pragma once

#include <mutex>
#include <utility>

namespace sw2e::audio {
// The streaming control and decode workers can run concurrently. The native
// object API locks each individual query/set/release, but not the owning slot
// across those calls. Keep a volume transaction and slot release/clear atomic.
// These two paths do not wait for a streaming worker or hold the slot's queue
// lock when entering this guard. Recursion permits same-thread audio callbacks.
inline std::recursive_mutex stream_lifetime_mutex;

template <class Function>
decltype(auto) WithStreamLifetimeLock(bool enabled, Function&& function) {
  if (!enabled) return std::forward<Function>(function)();
  const std::lock_guard lock(stream_lifetime_mutex);
  return std::forward<Function>(function)();
}
}  // namespace sw2e::audio
