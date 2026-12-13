#pragma once
#include <array>
#include <cstdint>

namespace sw2e::edit {
// IDs verified against the executable's EdAct filename table at 0x8252BD28.
constexpr bool FemaleOnly(uint32_t style) {
  return style == 5 || style == 6 || style == 10 || style == 15 || style == 23;
}
constexpr std::array<const char*, 26> kNames{
    "Yukimura Sanada", "Keiji Maeda", "Nobunaga Oda", "Mitsuhide Akechi",
    "Kenshin Uesugi", "Oichi", "Okuni", "Magoichi Saika", "Shingen Takeda",
    "Masamune Date", "N|", "Hanz| Hattori", "Ranmaru Mori", "Hideyoshi Toyotomi",
    "Tadakatsu Honda", "Ina", "Ieyasu Tokugawa", "Mitsunari Ishida",
    "Nagamasa Azai", "Sakon Shima", "Yoshihiro Shimazu", "Ginchiyo Tachibana",
    "Kanetsugu Naoe", "Nene", "Kotar| F}ma", "Musashi Miyamoto"};

// Existing label-strip row, or a marker for a name newly exposed by the mod.
constexpr std::array<uint32_t, 26> kLabelRows{
    3, 257, 4, 259, 260, 261, 16, 5, 264, 6, 17, 7, 8, 9, 10, 18,
    272, 11, 12, 13, 276, 19, 14, 20, 280, 15};
struct Menu {
  std::array<uint32_t, 29> styles{};
  std::array<uint32_t, 29> labels{};
  uint32_t count = 0;
};
constexpr Menu MakeMenu(bool female) {
  Menu menu;
  menu.styles[0] = 62;
  menu.styles[1] = 73;
  menu.styles[2] = female ? 93 : 84;
  menu.labels[0] = 0;
  menu.labels[1] = 1;
  menu.labels[2] = 2;
  menu.count = 3;
  for (uint32_t style = 0; style < 26; ++style) {
    if (!female && FemaleOnly(style)) continue;
    menu.styles[menu.count] = style;
    menu.labels[menu.count] = kLabelRows[style];
    ++menu.count;
  }
  return menu;
}
static_assert(MakeMenu(false).count == 24);
static_assert(MakeMenu(true).count == 29);
static_assert(!FemaleOnly(21) && !FemaleOnly(24));
}  // namespace sw2e::edit
