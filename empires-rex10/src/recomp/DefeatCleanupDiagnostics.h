#pragma once
#include <array>
#include <atomic>
#include <cstdint>
#include <mutex>
#include <ostream>

namespace sw2e::diagnostics {
// Gameplay reads only an atomic flag. Expiration is checked once per frame,
// not on every allocation or audio packet.
class CleanupWindow {
 public:
  static constexpr uint64_t duration_ms = 60000;
  void Arm(uint64_t now_ms) { until_.store(now_ms + duration_ms, std::memory_order_relaxed); }
  void Disarm() { until_.store(0, std::memory_order_relaxed); }
  bool Active() const { return until_.load(std::memory_order_relaxed) != 0; }
  bool Expire(uint64_t now_ms) {
    auto until = until_.load(std::memory_order_relaxed);
    return until && now_ms >= until &&
        until_.compare_exchange_strong(until, 0, std::memory_order_relaxed);
  }
 private:
  std::atomic_uint64_t until_{};
};
inline CleanupWindow cleanup_window;
// Validate the actual two reads, including forward+4 wrapping the guest space.
template<class Readable>
unsigned InvalidLinks(uint32_t backward, uint32_t forward, Readable readable) {
  unsigned result = 0;
  if (!backward || (backward & 3) || !readable(backward, 4)) result |= 1;
  if (!forward || (forward & 3) || forward > UINT32_MAX - 7 ||
      !readable(forward + 4, 4)) result |= 2;
  return result;
}

struct CleanupEvent {
  uint64_t sequence{};
  uint32_t thread{}, site{}, phase{}, object{}, caller{}, stack{}, argument4{}, argument5{};
  uint32_t valid{};
  // Allocation header (-16..-4), followed by object fields (0..20).
  std::array<uint32_t, 10> words{};
};

class CleanupHistory {
 public:
  static constexpr unsigned capacity = 1024;
  void Clear() {
    std::lock_guard lock(mutex_);
    next_ = 0;
  }
  void Add(CleanupEvent event) {
    std::lock_guard lock(mutex_);
    event.sequence = next_++;
    events_[event.sequence % capacity] = event;
  }
  struct Snapshot {
    uint64_t next{};
    std::array<CleanupEvent, capacity> events{};
  };
  Snapshot Copy() {
    std::lock_guard lock(mutex_);
    return {next_, events_};
  }
  void Write(std::ostream& output) {
    const auto snapshot = Copy(); // No lock held while writing files.
    output << "sequence thread site phase object caller stack arg4 arg5 valid header[-16..-4] fields[0..20]\n";
    const auto start = snapshot.next > capacity ? snapshot.next - capacity : 0;
    for (auto index = start; index < snapshot.next; ++index) {
      const auto& e = snapshot.events[index % capacity];
      output << e.sequence << ' ' << e.thread << ' ' << e.site << ' ' << e.phase
             << ' ' << e.object << ' ' << e.caller << ' ' << e.stack
             << ' ' << e.argument4 << ' ' << e.argument5 << ' ' << e.valid;
      for (auto word : e.words) output << ' ' << word;
      output << '\n';
    }
  }
 private:
  std::mutex mutex_;
  uint64_t next_{};
  std::array<CleanupEvent, capacity> events_{};
};
inline CleanupHistory cleanup_history;
inline thread_local unsigned cleanup_depth = 0;
struct CleanupScope {
  explicit CleanupScope(bool enabled) : enabled_(enabled) { if (enabled_) ++cleanup_depth; }
  ~CleanupScope() { if (enabled_) --cleanup_depth; }
  bool enabled_;
};
} // namespace sw2e::diagnostics
