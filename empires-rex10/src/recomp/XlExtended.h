#pragma once
#include "generated/default/samurai_warriors_2_empires_pch.h"
namespace sw2e::xl {
bool Extended();
unsigned BodyCount();
unsigned MotionCount();
unsigned WeaponCount();
unsigned EquipmentCount();
unsigned EffectCount();
unsigned RecipeCount();
void PrepareActor(PPCContext& ctx, uint8_t* base);
void StartChest(PPCContext& ctx, uint8_t* base, uint32_t actor);
void StopChest(PPCContext& ctx, uint8_t* base, uint32_t actor);
void StartRageEffect(PPCContext& ctx, uint8_t* base, uint32_t actor);
void StopRageEffect(PPCContext& ctx, uint8_t* base, uint32_t actor);
void UpdateGraciaEffects(PPCContext& ctx, uint8_t* base, uint32_t actor);
void StartGraciaShield(PPCContext& ctx, uint8_t* base, uint32_t actor);
void StopGraciaEffects(PPCContext& ctx, uint8_t* base, uint32_t actor);
void ObserveVoiceActor(uint32_t actor, uint8_t* base);
void ProbeAssets(PPCContext& ctx, uint8_t* base);
void ProbeRage(PPCContext& ctx, uint8_t* base);
void ProbeEffects();
void ProbeWeapons(PPCContext& ctx, uint8_t* base);
void ProbeMoveList(PPCContext& ctx, uint8_t* base);
void TraceProjectileContext(PPCContext& ctx);
}
