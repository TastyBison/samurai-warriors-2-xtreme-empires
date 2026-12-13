#pragma once
#include <cstdint>
namespace sw2e::dialogue {
bool IsPrivateVoice(uint32_t cue);
bool HasReplacement(uint32_t unit_id,uint8_t* base);
bool PrepareMessage(uint32_t record,uint8_t* base);
}
