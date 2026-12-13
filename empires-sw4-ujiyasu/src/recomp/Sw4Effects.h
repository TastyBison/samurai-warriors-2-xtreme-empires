#pragma once
#include <cstdint>
struct PPCContext;
namespace sw4 {
void UpdateSmoke(PPCContext&,uint8_t*,uint32_t,float);
void ResetSmoke(uint32_t);
}
