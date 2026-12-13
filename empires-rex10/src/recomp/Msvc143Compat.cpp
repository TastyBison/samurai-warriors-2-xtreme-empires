#include <cstddef>
#include <cstring>

// ReXGlue's prebuilt spdlog archive uses the MSVC 14.44 byte-search helper.
extern "C" std::size_t __stdcall __std_find_first_of_trivial_pos_1(
    const void* haystack, std::size_t haystack_size,
    const void* needle, std::size_t needle_size) noexcept {
  if (needle_size == 0) {
    return static_cast<std::size_t>(-1);
  }

  const auto* bytes = static_cast<const unsigned char*>(haystack);
  for (std::size_t index = 0; index < haystack_size; ++index) {
    if (std::memchr(needle, bytes[index], needle_size) != nullptr) {
      return index;
    }
  }
  return static_cast<std::size_t>(-1);
}
