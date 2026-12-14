#pragma once
#include <array>
#include <cstdint>

struct PPCContext;

namespace sw2e::edit {
// IDs verified against the executable's EdAct filename table at 0x8252BD28.
constexpr bool FemaleOnly(uint32_t style) {
  return style == 5 || style == 6 || style == 10 || style == 15 || style == 23;
}
constexpr std::array<const char*, 32> kNames{
    "Yukimura Sanada", "Keiji Maeda", "Nobunaga Oda", "Mitsuhide Akechi",
    "Kenshin Uesugi", "Oichi", "Okuni", "Magoichi Saika", "Shingen Takeda",
    "Masamune Date", "N|", "Hanz| Hattori", "Ranmaru Mori", "Hideyoshi Toyotomi",
    "Tadakatsu Honda", "Ina", "Ieyasu Tokugawa", "Mitsunari Ishida",
    "Nagamasa Azai", "Sakon Shima", "Yoshihiro Shimazu", "Ginchiyo Tachibana",
    "Kanetsugu Naoe", "Nene", "Kotar| F}ma", "Musashi Miyamoto",
    "Toshiie Maeda", "Motochika Chosokabe", "Gracia", "Yoshimoto Imagawa",
    "Kojiro Sasaki", "Katsuie Shibata"};

struct XlStyle {uint32_t motion, equipment, item_character;};
constexpr std::array<XlStyle,6> kXlStyles{{
    {112,141,0},{113,145,1},{114,149,4},{115,153,5},{104,133,2},{105,137,3}}};
constexpr const XlStyle* FindXl(uint32_t motion) {
  for(const auto& style:kXlStyles) if(style.motion==motion) return &style;
  return nullptr;
}
bool XlAvailable(uint32_t motion);
uint32_t CustomMotion(uint32_t unit,uint8_t* base);
bool PrepareCustomActor(PPCContext& ctx,uint8_t* base);

// Existing label-strip row, or a marker for a name newly exposed by the mod.
constexpr std::array<uint32_t, 26> kLabelRows{
    3, 257, 4, 259, 260, 261, 16, 5, 264, 6, 17, 7, 8, 9, 10, 18,
    272, 11, 12, 13, 276, 19, 14, 20, 280, 15};
struct Menu {
  std::array<uint32_t, 35> styles{};
  std::array<uint32_t, 35> labels{};
  uint32_t count = 0;
};
constexpr Menu MakeMenu(bool female,uint32_t xl_mask=0) {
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
  for(uint32_t i=0;i<kXlStyles.size();++i) if(xl_mask&(1u<<i)) {
    menu.styles[menu.count]=kXlStyles[i].motion;
    menu.labels[menu.count]=282+i;
    ++menu.count;
  }
  return menu;
}
static_assert(MakeMenu(false).count == 24);
static_assert(MakeMenu(true).count == 29);
static_assert(!FemaleOnly(21) && !FemaleOnly(24));
}  // namespace sw2e::edit
